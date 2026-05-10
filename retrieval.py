"""Hybrid retrieval pipeline (Phase 4a).

Replaces naive dense-only Chroma retrieval with three layers, each
independently swappable / disable-able via env vars:

    1. Dense    — existing Chroma vector similarity (semantic)
    2. Lexical  — BM25 over the same corpus (catches exact strings:
                  "FSSAI 2.1.7", "D₇₂", "HF cross", "MBRT", etc.)
    3. Rerank   — BAAI/bge-reranker-base cross-encoder rescores the
                  fused top-N against the actual query

Fusion: reciprocal rank fusion (RRF, k=60). Dense and BM25 each return
their own top-K; we fuse rank lists, then optionally rerank the top-M.

All three layers degrade gracefully:
    - BM25 can be disabled with `LACTARA_BM25=0` (env)
    - Reranker can be disabled with `LACTARA_RERANK=0`
    - On any unexpected error each layer logs and falls back, so the
      caller always gets at least the dense path's output.

The BM25 index is built lazily on first use from the Chroma collection
and cached in-process. Rebuild by reloading the API.
"""
from __future__ import annotations

import logging
import os
import re
import threading
from typing import Iterable, List, Optional, Tuple

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Tunables — read from env so they can be flipped without a code change.
# ---------------------------------------------------------------------------
_BM25_ENABLED   = os.getenv("LACTARA_BM25",   "1") != "0"
_RERANK_ENABLED = os.getenv("LACTARA_RERANK", "1") != "0"

# How many candidates each retriever surfaces before fusion.
_DENSE_K  = int(os.getenv("LACTARA_DENSE_K",  "12"))
_BM25_K   = int(os.getenv("LACTARA_BM25_K",   "12"))
# How many of the fused top-N to send to the reranker.
_RERANK_N = int(os.getenv("LACTARA_RERANK_N", "16"))
# RRF tuning constant.
_RRF_K    = 60

# Reranker model — small, CPU-friendly. ~280 MB on first load.
_RERANK_MODEL = os.getenv(
    "LACTARA_RERANK_MODEL", "BAAI/bge-reranker-base"
)


# ---------------------------------------------------------------------------
# Tokeniser used by BM25. Keeps alphanumerics + a few domain-meaningful
# joiners; lowercase; no stemming (rank_bm25 doesn't need it).
# ---------------------------------------------------------------------------
_TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9'/-]+")

def _tokenize(text: str) -> List[str]:
    if not text:
        return []
    return [t.lower() for t in _TOKEN_RE.findall(text)]


# ---------------------------------------------------------------------------
# BM25 index — built once at startup from the Chroma collection.
# ---------------------------------------------------------------------------
class _BM25Index:
    """Singleton-ish BM25 index over the corpus. Lazy: built on first call,
    rebuilt only on process restart. Thread-safe construction."""

    _lock = threading.Lock()
    _instance: Optional["_BM25Index"] = None

    @classmethod
    def get(cls, vectorstore) -> Optional["_BM25Index"]:
        if cls._instance is not None:
            return cls._instance
        with cls._lock:
            if cls._instance is not None:
                return cls._instance
            try:
                inst = cls._build(vectorstore)
            except Exception as e:
                logger.warning(
                    "BM25 index build failed (%s); lexical retrieval "
                    "will be skipped this run.", e
                )
                return None
            cls._instance = inst
            return inst

    @classmethod
    def _build(cls, vectorstore) -> "_BM25Index":
        from rank_bm25 import BM25Okapi

        # Pull every chunk text + metadata out of Chroma. The
        # langchain_chroma wrapper exposes the raw collection at `_collection`.
        coll = vectorstore._collection
        # `include` defaults exclude embeddings (which we don't need here).
        data = coll.get(include=["documents", "metadatas"])
        docs = data.get("documents") or []
        metas = data.get("metadatas") or []
        ids   = data.get("ids") or [str(i) for i in range(len(docs))]
        if not docs:
            raise RuntimeError("Chroma collection is empty; nothing to index for BM25")

        tokenised = [_tokenize(d) for d in docs]
        bm25 = BM25Okapi(tokenised)
        logger.info("BM25 index built over %d chunks.", len(docs))
        return cls(bm25=bm25, docs=docs, metas=metas, ids=ids)

    def __init__(self, bm25, docs, metas, ids):
        self.bm25 = bm25
        self.docs = docs
        self.metas = metas
        self.ids = ids

    def search(
        self,
        query: str,
        k: int = _BM25_K,
        section: Optional[str] = None,
    ) -> List[Tuple[int, float]]:
        """Return [(corpus_index, score), ...] best-first, length ≤ k."""
        toks = _tokenize(query)
        if not toks:
            return []
        scores = self.bm25.get_scores(toks)

        # Filter by section if requested. Indices we keep correspond to
        # rows in self.docs / self.metas / self.ids.
        candidates: Iterable[int]
        if section:
            candidates = [
                i for i, m in enumerate(self.metas)
                if (m or {}).get("section") == section
            ]
            # If filter would return nothing, fall back to unfiltered.
            if not candidates:
                candidates = range(len(self.docs))
        else:
            candidates = range(len(self.docs))

        scored = [(i, float(scores[i])) for i in candidates if scores[i] > 0]
        scored.sort(key=lambda t: t[1], reverse=True)
        return scored[:k]


# ---------------------------------------------------------------------------
# Reranker — lazy-loaded cross-encoder. None on import failure.
# ---------------------------------------------------------------------------
_reranker_lock = threading.Lock()
_reranker_model = None
_reranker_load_attempted = False

def _get_reranker():
    """Load the cross-encoder once. Returns None if reranking is disabled
    or the model fails to load (e.g. offline first run)."""
    global _reranker_model, _reranker_load_attempted
    if not _RERANK_ENABLED:
        return None
    if _reranker_model is not None:
        return _reranker_model
    if _reranker_load_attempted:
        return None  # Already failed once; don't retry every query.
    with _reranker_lock:
        if _reranker_model is not None:
            return _reranker_model
        if _reranker_load_attempted:
            return None
        _reranker_load_attempted = True
        try:
            from sentence_transformers import CrossEncoder
            _reranker_model = CrossEncoder(_RERANK_MODEL, max_length=512)
            logger.info("Cross-encoder reranker loaded: %s", _RERANK_MODEL)
            return _reranker_model
        except Exception as e:
            logger.warning(
                "Reranker load failed (%s); falling back to dense+BM25 RRF "
                "ranking only.", e
            )
            return None


# ---------------------------------------------------------------------------
# RRF fusion — combine dense + lexical rank lists.
# ---------------------------------------------------------------------------
def _rrf_fuse(
    rank_lists: List[List[Tuple[str, object, float]]],
    k: int = _RRF_K,
) -> List[Tuple[str, object, float]]:
    """Reciprocal rank fusion.

    Each input list is `[(doc_key, payload, original_score), ...]` ordered
    best-first. Output is `[(doc_key, payload, rrf_score), ...]` sorted
    descending by fused score.

    `doc_key` is whatever opaque string uniquely identifies a chunk across
    the lists (we use the chunk text hash). `payload` carries the actual
    Document object so the caller doesn't need to look it up again.
    """
    fused: dict[str, dict] = {}
    for ranks in rank_lists:
        for rank, (key, payload, _orig) in enumerate(ranks):
            entry = fused.setdefault(key, {"payload": payload, "score": 0.0})
            entry["score"] += 1.0 / (k + rank + 1)
    out = [
        (key, e["payload"], e["score"])
        for key, e in fused.items()
    ]
    out.sort(key=lambda t: t[2], reverse=True)
    return out


# ---------------------------------------------------------------------------
# Public entrypoint — called from utils._retrieve.
# ---------------------------------------------------------------------------
def hybrid_retrieve(
    vectorstore,
    query: str,
    *,
    section: Optional[str],
    k: int,
    dense_fn,
):
    """Run the hybrid pipeline and return text chunks like the dense-only
    path used to.

    Args
    ----
    vectorstore : Chroma vector store (langchain_chroma)
    query       : user query string
    section     : module id ("A".."I") or None for unfiltered search
    k           : final number of text chunks to return
    dense_fn    : zero-arg callable that runs the existing dense retrieval
                  and returns `(text_chunks_with_scores, image_chunks)` —
                  see utils._dense_retrieve. We keep the dense path
                  pluggable so the legacy tests still drive the same code.

    Returns the same shape as the legacy `_retrieve` helper:
        (List[Tuple[Document, float]], List[Document])
    """
    text_chunks, image_chunks = dense_fn()

    if not _BM25_ENABLED and not _RERANK_ENABLED:
        return text_chunks, image_chunks

    # ---------------- BM25 candidates ----------------
    bm25_chunks: List[Tuple[object, float]] = []
    if _BM25_ENABLED:
        idx = _BM25Index.get(vectorstore)
        if idx is not None:
            try:
                hits = idx.search(query, k=_BM25_K, section=section)
                # Build pseudo-Document objects from BM25 metadata so the
                # rest of the pipeline (Document.page_content / .metadata)
                # works without special-casing. Reuse Chroma's Document
                # class so type checks pass.
                from langchain_core.documents import Document
                for corpus_i, score in hits:
                    bm25_chunks.append((
                        Document(
                            page_content=idx.docs[corpus_i],
                            metadata=dict(idx.metas[corpus_i] or {}),
                        ),
                        score,
                    ))
            except Exception as e:
                logger.warning("BM25 search failed (%s); skipping lexical pass.", e)

    # ---------------- Build rank lists for RRF ----------------
    def _key(doc) -> str:
        # Use first 200 chars of page_content as the dedup key — chunks
        # are large enough that collisions are negligible, and we avoid
        # forcing an `id` to exist in metadata.
        txt = (doc.page_content or "")[:200]
        return f"{(doc.metadata or {}).get('section', '_')}:{hash(txt)}"

    dense_ranks = [(_key(d), d, s) for (d, s) in text_chunks]
    bm25_ranks  = [(_key(d), d, s) for (d, s) in bm25_chunks]

    fused = _rrf_fuse(
        [dense_ranks, bm25_ranks] if bm25_ranks else [dense_ranks]
    )

    # ---------------- Rerank top-N ----------------
    reranker = _get_reranker() if _RERANK_ENABLED else None
    if reranker is not None and fused:
        try:
            head = fused[:_RERANK_N]
            pairs = [[query, doc.page_content or ""] for _k, doc, _s in head]
            scores = reranker.predict(pairs).tolist()
            rescored = [
                (key, doc, float(score))
                for (key, doc, _rrf), score in zip(head, scores)
            ]
            rescored.sort(key=lambda t: t[2], reverse=True)
            # Tail keeps RRF order so we don't drop anything entirely.
            fused = rescored + fused[_RERANK_N:]
        except Exception as e:
            logger.warning(
                "Cross-encoder rerank failed (%s); falling back to RRF order.",
                e,
            )

    # Convert back to (Document, score) and trim to k.
    out_text = [(doc, score) for _key, doc, score in fused[:k]]
    return out_text, image_chunks
