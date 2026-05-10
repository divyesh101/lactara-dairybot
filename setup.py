# setup.py
import os
import io
import re
import uuid
import json
import logging
import time
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import concurrent.futures
from tqdm import tqdm
import fitz  # PyMuPDF
import tabula
import pandas as pd
import base64
from PIL import Image
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain.storage import InMemoryStore
from langchain_chroma import Chroma
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.embeddings import HuggingFaceEmbeddings
from langchain_core.prompts import PromptTemplate
from config import Config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('setup.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class ProcessedDocument:
    """Class to hold processed document elements"""
    texts: List[dict]  # Regular text chunks
    tables: List[dict]  # Tables with their structured data and descriptions
    images: List[dict]  # Images with their descriptions
    metadata: Dict
    source_file: str

class DocumentProcessor:
    def __init__(self, config: Config):
        """Initialize the document processor with necessary components"""
        self.config = config
        self.llm = self._initialize_llm()
        self.embeddings = self._initialize_embeddings()
        self.text_splitter = self._initialize_text_splitter()
        
        # Initialize prompts for different content types
        self.table_analysis_prompt = PromptTemplate(
            template="""Analyze this table and provide a structured summary.
            
            Table Content:
            {table_content}
            
            Provide:
            1. A brief description of what this table represents
            2. Convert the table data into a structured key-value format
            3. List important numerical values and relationships
            4. Add relevant keywords for searching this table
            
            Format your response exactly as follows:
            Description: [Clear description of table content]
            Data: {
                "key1": "value1",
                "key2": "value2",
                ...
            }
            Relationships: [List key relationships or patterns]
            Keywords: [comma-separated list of relevant search terms]
            """
        )
        
        self.image_analysis_prompt = PromptTemplate(
            template="""Analyze this image in the context of dairy farming.
            
            Provide:
            1. A detailed description of what the image shows
            2. The specific context in which this image would be useful
            3. Any visible measurements, numbers, or technical details
            4. Keywords that would help find this image when relevant
            
            Format your response exactly as follows:
            Description: [Detailed visual description]
            Technical_Details: [Any measurements, numbers, or specific details shown]
            Context: [When/why this image would be relevant]
            Keywords: [comma-separated list of relevant search terms]
            """
        )

    def _initialize_llm(self) -> ChatGoogleGenerativeAI:
        """Initialize the language model"""
        try:
            return ChatGoogleGenerativeAI(
                model=self.config.LLM_MODEL,
                google_api_key=self.config.GOOGLE_API_KEY,
                temperature=0.1,
                max_output_tokens=8192,
            )
        except Exception as e:
            logger.error(f"Failed to initialize LLM: {str(e)}")
            raise

    def _initialize_embeddings(self) -> HuggingFaceEmbeddings:
        """Initialize the embedding model"""
        try:
            return HuggingFaceEmbeddings(
                model_name=self.config.EMBEDDING_MODEL,
                model_kwargs={'device': 'cuda' if self.config.USE_GPU else 'cpu'}
            )
        except Exception as e:
            logger.error(f"Failed to initialize embeddings: {str(e)}")
            raise

    def _initialize_text_splitter(self) -> RecursiveCharacterTextSplitter:
        """Initialize the text splitter with optimal parameters"""
        return RecursiveCharacterTextSplitter(
            chunk_size=self.config.CHUNK_SIZE,
            chunk_overlap=self.config.CHUNK_OVERLAP,
            length_function=len,
            separators=["\n\n", "\n", ".", " ", ""]
        )

    def _process_image(self, image_bytes: bytes) -> Optional[str]:
        """Process and optimize an image for storage"""
        try:
            image = Image.open(io.BytesIO(image_bytes))
            
            # Convert to RGB if necessary
            if image.mode not in ('RGB', 'L'):
                image = image.convert('RGB')
            
            # Resize if too large while maintaining aspect ratio
            max_size = (800, 800)
            if image.size[0] > max_size[0] or image.size[1] > max_size[1]:
                image.thumbnail(max_size, Image.Resampling.LANCZOS)
            
            # Optimize and convert to JPEG
            buffered = io.BytesIO()
            image.save(buffered, format="JPEG", optimize=True, quality=85)
            return base64.b64encode(buffered.getvalue()).decode()
        except Exception as e:
            logger.error(f"Error processing image: {str(e)}")
            return None

    def analyze_table(self, table_content: str, page_num: int) -> Optional[Dict]:
        """Analyze and structure table content using LLM"""
        try:
            # Format the prompt for table analysis
            prompt = [{
                "role": "user",
                "content": f"""Analyze this table and provide a structured summary.
                
                Table Content:
                {table_content}
                
                Provide a structured analysis with the following elements:
                1. A brief description of what this table shows
                2. The key data points in a simple format
                3. Any important relationships or patterns
                4. Relevant search terms
                
                Format your response EXACTLY as follows:
                DESCRIPTION: Brief explanation of the table
                DATA: Key-value pairs, one per line
                RELATIONSHIPS: Key patterns or relationships
                KEYWORDS: term1, term2, term3
                """
            }]

            # Get LLM analysis
            response = self.llm.invoke(prompt)
            
            # Initialize result structure
            result = {
                'raw_content': table_content,
                'page': page_num,
                'description': '',
                'data': {},
                'relationships': [],
                'keywords': []
            }

            # Parse response
            current_section = None
            data_buffer = []
            
            for line in response.content.split('\n'):
                line = line.strip()
                if not line:
                    continue
                    
                # Detect sections
                if line.startswith('DESCRIPTION:'):
                    current_section = 'description'
                    result['description'] = line.replace('DESCRIPTION:', '').strip()
                elif line.startswith('DATA:'):
                    current_section = 'data'
                elif line.startswith('RELATIONSHIPS:'):
                    current_section = 'relationships'
                    result['relationships'] = [
                        r.strip() 
                        for r in line.replace('RELATIONSHIPS:', '').strip().split(',')
                        if r.strip()
                    ]
                elif line.startswith('KEYWORDS:'):
                    current_section = 'keywords'
                    result['keywords'] = [
                        k.strip() 
                        for k in line.replace('KEYWORDS:', '').strip().split(',')
                        if k.strip()
                    ]
                # Handle data lines
                elif current_section == 'data' and ':' in line:
                    key, value = line.split(':', 1)
                    key = key.strip()
                    value = value.strip()
                    if key and value:
                        result['data'][key] = value

            # Validate result
            if not result['description'] or not result['data']:
                logger.warning(f"Table analysis may be incomplete: {result}")

            return result

        except Exception as e:
            logger.error(f"Error analyzing table: {str(e)}")
            logger.debug(f"Problem table content: {table_content[:200]}...")  # Log first 200 chars
            return {
                'raw_content': table_content,
                'page': page_num,
                'description': 'Error analyzing table',
                'data': {},
                'relationships': [],
                'keywords': []
            }

    def analyze_image(self, image_base64: str, page_num: int) -> Optional[Dict]:
        """Analyze image content using LLM"""
        try:
            # Create the prompt as a single message with both text and image
            prompt = {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": """Analyze this image in the context of dairy farming.
                        
                        Provide:
                        1. A comprehensive yet brief description of what the image shows
                        2. The specific context in which this image would be useful
                        3. Any visible measurements, numbers, or technical details
                        4. Keywords that would help find this image when relevant
                        
                        Format your response exactly as follows:
                        Description: [Detailed visual description]
                        Technical_Details: [Any measurements, numbers, or specific details shown]
                        Context: [When/why this image would be relevant]
                        Keywords: [comma-separated list of relevant search terms]"""
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{image_base64}"
                        }
                    }
                ]
            }
            
            # Get LLM analysis
            response = self.llm.invoke([prompt])
            
            # Parse response
            result = {
                'image_content': image_base64,
                'page': page_num,
                'description': '',
                'technical_details': '',
                'context': '',
                'keywords': []
            }
            
            lines = response.content.split('\n')
            current_section = ''
            
            for line in lines:
                line = line.strip()
                if line.startswith('Description:'):
                    result['description'] = line.replace('Description:', '').strip()
                elif line.startswith('Technical_Details:'):
                    result['technical_details'] = line.replace('Technical_Details:', '').strip()
                elif line.startswith('Context:'):
                    result['context'] = line.replace('Context:', '').strip()
                elif line.startswith('Keywords:'):
                    result['keywords'] = [
                        k.strip() 
                        for k in line.replace('Keywords:', '').strip().strip('[]').split(',')
                    ]
            
            return result
        except Exception as e:
            logger.error(f"Error analyzing image: {str(e)}")
            return None

    def extract_tables_from_pdf(self, pdf_path: str) -> List[Dict]:
        """Extract tables from PDF using tabula"""
        try:
            # Extract tables
            tables = tabula.read_pdf(
                pdf_path,
                pages='all',
                multiple_tables=True,
                lattice=True,
                guess=True,
                pandas_options={'header': None}  # Don't assume first row is header
            )
            
            processed_tables = []
            for idx, table in enumerate(tables):
                try:
                    if not table.empty:
                        # Convert table to string representation
                        table_str = table.to_string(index=False)
                        if table_str.strip():
                            # Clean up the table string
                            table_str = re.sub(r'\s+', ' ', table_str)
                            table_str = re.sub(r'\n\s+', '\n', table_str)
                            
                            # Get page number (if available)
                            page_num = idx + 1  # Simplified page numbering
                            
                            # Analyze table
                            processed = self.analyze_table(table_str, page_num)
                            if processed:
                                processed_tables.append(processed)
                except Exception as e:
                    logger.error(f"Error processing table {idx}: {str(e)}")
                    continue
            
            return processed_tables
        except Exception as e:
            logger.error(f"Error extracting tables: {str(e)}")
            return []

    def extract_pdf_content(self, pdf_path: Path) -> ProcessedDocument:
        """Extract and process all content from PDF"""
        logger.info(f"Processing PDF: {pdf_path}")
        try:
            # Extract tables
            processed_tables = self.extract_tables_from_pdf(str(pdf_path))
            
            # Process text and images using PyMuPDF
            pdf_document = fitz.open(pdf_path)
            text_content = []
            images = []
            
            for page_num in range(pdf_document.page_count):
                page = pdf_document[page_num]
                
                # Extract text
                text = page.get_text()
                if text.strip():
                    text_content.append({
                        'text': text,
                        'page': page_num + 1
                    })
                
                # Extract images
                for img_idx, img in enumerate(page.get_images()):
                    try:
                        xref = img[0]
                        base_image = pdf_document.extract_image(xref)
                        image_bytes = base_image["image"]
                        
                        # Process and encode image
                        img_base64 = self._process_image(image_bytes)
                        if img_base64:
                            # Analyze image
                            img_info = self.analyze_image(img_base64, page_num + 1)
                            if img_info:
                                images.append(img_info)
                    except Exception as e:
                        logger.error(f"Error processing image: {str(e)}")
                        continue

            # Create metadata
            metadata = {
                'filename': pdf_path.name,
                'processed_date': time.strftime('%Y-%m-%d %H:%M:%S'),
                'file_size': os.path.getsize(pdf_path),
                'num_pages': pdf_document.page_count,
                'num_tables': len(processed_tables),
                'num_images': len(images)
            }

            # Split text into chunks
            all_chunks = []
            for content in text_content:
                chunks = self.text_splitter.split_text(content['text'])
                for chunk in chunks:
                    all_chunks.append({
                        'text': chunk,
                        'page': content['page']
                    })

            return ProcessedDocument(
                texts=all_chunks,
                tables=processed_tables,
                images=images,
                metadata=metadata,
                source_file=str(pdf_path)
            )

        except Exception as e:
            logger.error(f"Error processing {pdf_path}: {str(e)}")
            raise

    def create_vectorstore(self, processed_docs: List[ProcessedDocument]) -> Chroma:
        """Create and save the vectorstore"""
        logger.info("Creating vectorstore...")
        documents = []

        def serialize_dict(d: Dict) -> str:
            """Convert dictionary to string representation"""
            try:
                return json.dumps(d, ensure_ascii=False)
            except:
                return str(d)

        def prepare_metadata(metadata: Dict) -> Dict:
            """Prepare metadata by converting all values to acceptable types"""
            cleaned_metadata = {}
            for key, value in metadata.items():
                if isinstance(value, (str, int, float, bool)):
                    cleaned_metadata[key] = value
                elif isinstance(value, dict):
                    cleaned_metadata[key] = serialize_dict(value)
                elif isinstance(value, list):
                    cleaned_metadata[key] = json.dumps(value)
                else:
                    cleaned_metadata[key] = str(value)
            return cleaned_metadata
        
        for doc in processed_docs:
            # Add text documents
            for text_chunk in doc.texts:
                doc_id = str(uuid.uuid4())
                metadata = {
                    "doc_id": doc_id,
                    "type": "text",
                    "page": text_chunk['page'],
                    "source_file": doc.source_file
                }
                metadata.update(prepare_metadata(doc.metadata))
                
                documents.append(Document(
                    page_content=text_chunk['text'],
                    metadata=metadata
                ))
            
            # Add table documents
            for table in doc.tables:
                doc_id = str(uuid.uuid4())
                # Create searchable content combining description and data
                table_content = (
                    f"{table['description']}\n"
                    f"Relationships: {', '.join(table['relationships'])}\n"
                    f"Data: {serialize_dict(table['data'])}"
                )
                
                metadata = {
                    "doc_id": doc_id,
                    "type": "table",
                    "page": table['page'],
                    "raw_content": table['raw_content'],
                    "structured_data": serialize_dict(table['data']),
                    "relationships": json.dumps(table['relationships']),
                    "keywords": json.dumps(table['keywords']),
                    "source_file": doc.source_file
                }
                metadata.update(prepare_metadata(doc.metadata))
                
                documents.append(Document(
                    page_content=table_content,
                    metadata=metadata
                ))
            
            # Add image documents
            for img in doc.images:
                doc_id = str(uuid.uuid4())
                # Create searchable content combining description and context
                image_content = (
                    f"{img['description']}\n"
                    f"Technical Details: {img['technical_details']}\n"
                    f"Context: {img['context']}"
                )
                
                metadata = {
                    "doc_id": doc_id,
                    "type": "image",
                    "page": img['page'],
                    "image_content": img['image_content'],
                    "technical_details": img['technical_details'],
                    "keywords": json.dumps(img['keywords']),
                    "source_file": doc.source_file
                }
                metadata.update(prepare_metadata(doc.metadata))
                
                documents.append(Document(
                    page_content=image_content,
                    metadata=metadata
                ))

        # Create vectorstore
        vectorstore = Chroma(
            collection_name="knowledge_base",
            embedding_function=self.embeddings,
            persist_directory=str(self.config.CHROMA_DIR)
        )
        
        # Add documents in batches with progress bar
        batch_size = 100
        for i in tqdm(range(0, len(documents), batch_size), desc="Adding documents to vectorstore"):
            batch = documents[i:i + batch_size]
            vectorstore.add_documents(batch)
        
        logger.info(f"Vectorstore saved to {self.config.CHROMA_DIR}")
        return vectorstore

def main():
    """Main execution function"""
    try:
        # Initialize processor
        processor = DocumentProcessor(Config)
        
        # Get list of PDFs
        pdf_files = list(Config.DATA_DIR.glob("*.pdf"))
        if not pdf_files:
            raise ValueError(f"No PDF files found in {Config.DATA_DIR}")
        
        logger.info(f"Found {len(pdf_files)} PDF files to process")
        
        # Process each PDF
        processed_docs = []
        for pdf_file in pdf_files:
            try:
                processed_doc = processor.extract_pdf_content(pdf_file)
                processed_docs.append(processed_doc)
                logger.info(f"Successfully processed {pdf_file}")
            except Exception as e:
                logger.error(f"Failed to process {pdf_file}: {str(e)}")
                continue
        
        # Create vectorstore
        if processed_docs:
            vectorstore = processor.create_vectorstore(processed_docs)
            logger.info("Setup completed successfully!")
        else:
            raise ValueError("No documents were successfully processed")
            
    except Exception as e:
        logger.error(f"Setup failed: {str(e)}")
        raise

if __name__ == "__main__":
    main()