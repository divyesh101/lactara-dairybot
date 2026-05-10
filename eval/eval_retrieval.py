"""Retrieval hit-rate evaluation.

For each of 27 labeled queries, checks whether the hybrid retrieval pipeline
surfaces at least one chunk containing the expected key terms within the
top-1, top-3, and top-5 results.

Run from DairyBot-main:
    python eval/eval_retrieval.py
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dataset import RETRIEVAL_QUERIES
from retrieval import hybrid_retrieve
from utils import get_embedder, load_retriever


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_dense_fn(vectorstore, query: str, section: str, k: int):
    """Closure that mimics utils._dense_retrieve for the eval context."""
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


def _hit(chunks, terms: list[str], k: int) -> bool:
    """True if any of the top-k chunks contains ALL expected terms (case-insensitive)."""
    for doc, _ in chunks[:k]:
        text = (doc.page_content or "").lower()
        if all(t.lower() in text for t in terms):
            return True
    return False


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run() -> float:
    print("Loading embedding model and vector store...")
    embedder    = get_embedder()
    vectorstore = load_retriever()

    total = len(RETRIEVAL_QUERIES)
    hits  = {1: 0, 3: 0, 5: 0}
    misses: list[dict] = []

    for item in RETRIEVAL_QUERIES:
        query  = item["query"]
        module = item["module"]
        terms  = item["terms"]

        dense_fn = _make_dense_fn(vectorstore, query, module, k=12)
        chunks, _ = hybrid_retrieve(
            vectorstore, query,
            section=module,
            k=5,
            dense_fn=dense_fn,
        )

        for k in (1, 3, 5):
            if _hit(chunks, terms, k):
                hits[k] += 1

        if not _hit(chunks, terms, 5):
            misses.append(item)

    sep = "=" * 55
    print(f"\n{sep}")
    print("  RETRIEVAL HIT-RATE EVALUATION")
    print(sep)
    print(f"  Queries evaluated : {total}  (3 per module × 9 modules)")
    print(f"  Hit @ 1           : {hits[1]}/{total}  ({100*hits[1]/total:.1f}%)")
    print(f"  Hit @ 3           : {hits[3]}/{total}  ({100*hits[3]/total:.1f}%)")
    print(f"  Hit @ 5           : {hits[5]}/{total}  ({100*hits[5]/total:.1f}%)")

    if misses:
        print(f"\n  Missed at top-5 ({len(misses)}):")
        for item in misses:
            print(f"    [Module {item['module']}] {item['query'][:65]}")
            print(f"      Expected terms: {item['terms']}")

    print(sep)
    return hits[5] / total


if __name__ == "__main__":
    run()
