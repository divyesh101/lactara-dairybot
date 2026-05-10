"""RAGAS evaluation — Faithfulness and Answer Relevancy.

Runs 18 queries (2 per module) through the full retrieval + LLM pipeline,
then evaluates with the industry-standard RAGAS framework.

Prerequisites:
    pip install ragas langchain-openai
    (or: pip install -r eval/requirements-eval.txt)

Run from DairyBot-main:
    python eval/eval_ragas.py
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from dataset import RAGAS_QUERIES
from retrieval import hybrid_retrieve
from utils import get_embedder, load_retriever


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_dense_fn(vectorstore, query: str, section: str, k: int):
    def dense_fn():
        filt = {"section": section} if section else None
        try:
            results = vectorstore.similarity_search_with_relevance_scores(
                query, k=k, filter=filt
            )
        except Exception:
            results = vectorstore.similarity_search_with_relevance_scores(query, k=k)
        return [(doc, score) for doc, score in results], []
    return dense_fn


def _generate_answer(groq_client, query: str, chunks: list) -> str:
    """Call Groq to generate a grounded answer from retrieved chunks."""
    ctx = "\n\n".join(
        f"[{i+1}] {doc.page_content[:500]}"
        for i, (doc, _) in enumerate(chunks[:5])
        if doc.page_content
    )
    if not ctx.strip():
        return "Insufficient context available to answer this question."

    resp = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a dairy supply chain expert. "
                    "Answer the question using ONLY the provided context. "
                    "Be factual and concise (3–5 sentences). "
                    "Do not add information not present in the context."
                ),
            },
            {"role": "user", "content": f"Context:\n{ctx}\n\nQuestion: {query}"},
        ],
        max_tokens=512,
        temperature=0.0,
    )
    return resp.choices[0].message.content.strip()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run() -> dict | None:
    # --- Check dependencies ---
    try:
        from ragas import EvaluationDataset, SingleTurnSample, evaluate
        from ragas.metrics import Faithfulness, AnswerRelevancy
        from ragas.llms import LangchainLLMWrapper
        from ragas.embeddings import LangchainEmbeddingsWrapper
        from langchain_openai import ChatOpenAI
    except ImportError as exc:
        print(f"\n[RAGAS] Missing dependency: {exc}")
        print("Install with:  pip install ragas langchain-openai")
        return None

    from groq import Groq

    print("Loading embedding model and vector store...")
    embedder    = get_embedder()
    vectorstore = load_retriever()
    groq_client = Groq(api_key=Config.GROQ_API_KEY)

    # Use Groq's OpenAI-compatible API as the RAGAS evaluator LLM
    # n=1 required: Groq does not support n>1 (RAGAS default is 3)
    ragas_llm = LangchainLLMWrapper(ChatOpenAI(
        base_url="https://api.groq.com/openai/v1",
        api_key=Config.GROQ_API_KEY,
        model="llama-3.3-70b-versatile",
        temperature=0,
        n=1,
    ))
    ragas_embeddings = LangchainEmbeddingsWrapper(embedder)

    metrics = [
        Faithfulness(llm=ragas_llm),
        AnswerRelevancy(llm=ragas_llm, embeddings=ragas_embeddings),
    ]

    print(f"Generating answers for {len(RAGAS_QUERIES)} queries...")
    samples = []

    for i, item in enumerate(RAGAS_QUERIES):
        query  = item["query"]
        module = item["module"]
        print(f"  [{i+1:2d}/{len(RAGAS_QUERIES)}] [{module}] {query[:65]}...")

        dense_fn = _make_dense_fn(vectorstore, query, module, k=12)
        chunks, _ = hybrid_retrieve(
            vectorstore, query,
            section=module, k=5, dense_fn=dense_fn,
        )
        contexts = [doc.page_content for doc, _ in chunks if doc.page_content]
        answer   = _generate_answer(groq_client, query, chunks)

        samples.append(SingleTurnSample(
            user_input=query,
            retrieved_contexts=contexts,
            response=answer,
        ))

    print("\nRunning RAGAS metrics (makes LLM evaluation calls)...")
    dataset = EvaluationDataset(samples=samples)
    results = evaluate(dataset=dataset, metrics=metrics)

    df = results.to_pandas()
    faith = float(df["faithfulness"].mean())
    relev = float(df["answer_relevancy"].mean())

    sep = "=" * 55
    print(f"\n{sep}")
    print("  RAGAS EVALUATION RESULTS")
    print(sep)
    print(f"  Queries evaluated   : {len(RAGAS_QUERIES)}  (2 per module × 9 modules)")
    print(f"  Faithfulness        : {faith:.3f}  (answer uses only retrieved context)")
    print(f"  Answer Relevancy    : {relev:.3f}  (answer addresses the question asked)")
    print(f"\n  Score guide: 0.0 = poor  |  0.7 = good  |  1.0 = perfect")
    print(sep)

    return {"faithfulness": faith, "answer_relevancy": relev}


if __name__ == "__main__":
    run()
