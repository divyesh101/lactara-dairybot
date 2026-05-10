import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


class Config:
    # API Keys — sourced from .env. See .env.example for the schema.
    GOOGLE_API_KEY  = os.getenv("GOOGLE_API_KEY", "")
    GROQ_API_KEY    = os.getenv("GROQ_API_KEY", "")
    MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY", "")

    # Application metadata
    APP_NAME    = "Dairy Supply Chain Assistant"
    APP_VERSION = "2.0.0"

    # Knowledge-gap detection — if max retrieval similarity is below this,
    # refuse rather than hallucinate. Tuned for bge-large cosine space.
    KNOWLEDGE_GAP_THRESHOLD = 0.45

    # Confidence-badge thresholds (avg similarity of top-k retrieved chunks)
    CONFIDENCE_HIGH   = 0.70
    CONFIDENCE_MEDIUM = 0.55

    # How many chunks to retrieve per module call
    RETRIEVAL_K = 5

    # Module IDs the router can return. Source of truth: modules/registry.py.
    MODULE_IDS = ["A", "B", "C", "D", "E", "F", "G", "H", "I"]

    # Directory paths
    BASE_DIR  = Path(__file__).parent
    DATA_DIR  = BASE_DIR / "data"
    CHROMA_DIR = BASE_DIR / "chroma_db"

    # Embedding model
    EMBEDDING_MODEL = "BAAI/bge-large-en-v1.5"
    USE_GPU = False

    # Chunking parameters (used by ingestion scripts)
    CHUNK_SIZE    = 1000
    CHUNK_OVERLAP = 100

    # LLM settings
    TEMPERATURE     = 0.3
    MAX_TOKENS      = 8192
    REQUEST_TIMEOUT = 120

    @classmethod
    def setup_directories(cls):
        cls.DATA_DIR.mkdir(exist_ok=True)
        cls.CHROMA_DIR.mkdir(exist_ok=True)

    @classmethod
    def validate_environment(cls):
        required = ["GOOGLE_API_KEY", "GROQ_API_KEY", "MISTRAL_API_KEY"]
        missing  = [v for v in required if not getattr(cls, v)]
        if missing:
            raise EnvironmentError(
                f"Missing required environment variables: {', '.join(missing)}\n"
                "Copy .env.example to .env and fill in your keys."
            )


# Bootstrap on import
if __name__ != "__main__":
    Config.setup_directories()
    Config.validate_environment()
