"""Intent router: query -> module id A..H (with confidence + reason).

Two strategies, in order:

1. Keyword match (cheap, deterministic). If the query strongly matches a
   single module's keyword list, we return early — saves an embedding call
   per request.

2. Embedding similarity. We embed each module's `scope` description once
   at import time (cached on disk under `chroma_db/router_cache.npy`) and
   compute cosine similarity to the user's query embedding. The top module
   wins.

The router is decoupled from the actual embedding model — at runtime it is
fed the same `HuggingFaceEmbeddings` instance the rest of the app uses, so
there is no second model load.

If the user passes `manual_override`, we trust them and skip routing.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np

from config import Config
from modules import MODULES, get_module

logger = logging.getLogger(__name__)

# NB: bump the filename whenever you change what we embed (keywords,
# scope text, etc.) so an old cached `npy` doesn't keep returning the
# previous router behaviour on next startup.
_CACHE_PATH = Config.BASE_DIR / "chroma_db" / "router_module_embeddings_v2.npy"
_TOKENIZER = re.compile(r"[a-zA-Z][a-zA-Z\-']+")


@dataclass
class RoutingDecision:
    module_id: str
    confidence: float          # 0..1
    method: str                # "manual" | "keyword" | "embedding" | "fallback"
    runner_up: Optional[str] = None  # module_id of second-best match


# ---------------------------------------------------------------------------
# Keyword scoring
# ---------------------------------------------------------------------------
def _keyword_score(query: str) -> dict[str, int]:
    """Return {module_id: hit_count} for keyword matches in `query`."""
    q = (query or "").lower()
    tokens = set(_TOKENIZER.findall(q))
    scores: dict[str, int] = {}
    for m in MODULES:
        # Multi-word phrases need substring match; single words use token match.
        hits = 0
        for kw in m.keywords:
            if " " in kw:
                if kw in q:
                    hits += 2  # multi-word matches are stronger signals
            elif kw in tokens:
                hits += 1
        if hits:
            scores[m.id] = hits
    return scores


# ---------------------------------------------------------------------------
# Embedding scoring
# ---------------------------------------------------------------------------
_module_embeddings: Optional[np.ndarray] = None  # shape (n_modules, dim), L2-normalised
_module_order: list[str] = [m.id for m in MODULES]


def _build_or_load_module_embeddings(embedder) -> np.ndarray:
    """Embed each module's scope once and cache to disk."""
    global _module_embeddings
    if _module_embeddings is not None:
        return _module_embeddings

    if _CACHE_PATH.exists():
        try:
            arr = np.load(_CACHE_PATH)
            if arr.shape[0] == len(MODULES):
                _module_embeddings = arr
                return arr
            logger.info("Router cache shape mismatch (%d vs %d modules); rebuilding", arr.shape[0], len(MODULES))
        except Exception as e:
            logger.warning("Router cache load failed (%s); rebuilding", e)

    # Embed each module's title + scope + keyword list. The keywords
    # capture vocabulary the prose scope sometimes misses (e.g. "cooling
    # system", "chiller plant", "BMC", "MBRT") and pull the embedding
    # similarity in the right direction for queries that use those
    # exact terms.
    texts = [
        f"{m.title}. {m.scope}\nKeywords: {', '.join(m.keywords)}"
        for m in MODULES
    ]
    vecs = np.asarray(embedder.embed_documents(texts), dtype=np.float32)
    # L2 normalise so dot product == cosine similarity
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    vecs = vecs / norms

    _CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    np.save(_CACHE_PATH, vecs)
    _module_embeddings = vecs
    return vecs


def _embedding_score(query: str, embedder) -> tuple[str, float, str, float]:
    """Return (top_module_id, top_sim, runner_up_id, runner_up_sim)."""
    mod_vecs = _build_or_load_module_embeddings(embedder)
    qv = np.asarray(embedder.embed_query(query), dtype=np.float32)
    n = np.linalg.norm(qv) or 1.0
    qv = qv / n
    sims = mod_vecs @ qv  # (n_modules,)
    order = np.argsort(-sims)
    top, second = order[0], order[1]
    return _module_order[top], float(sims[top]), _module_order[second], float(sims[second])


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def route(query: str, embedder=None, manual_override: Optional[str] = None) -> RoutingDecision:
    """Choose a module for `query`.

    Args:
        query: user's natural-language question.
        embedder: optional HuggingFaceEmbeddings instance. If None, embedding
            scoring is skipped — we fall back to keyword-only.
        manual_override: optional module ID from the UI dropdown. If present
            and valid, it is returned verbatim with confidence=1.0.
    """
    if manual_override and manual_override.upper() in Config.MODULE_IDS:
        return RoutingDecision(
            module_id=manual_override.upper(), confidence=1.0, method="manual"
        )

    # Strategy 1 — keyword
    kw = _keyword_score(query)
    if kw:
        ranked = sorted(kw.items(), key=lambda x: -x[1])
        leader_id, leader_score = ranked[0]
        runner_id = ranked[1][0] if len(ranked) > 1 else None
        runner_score = ranked[1][1] if len(ranked) > 1 else 0
        # Trust the keyword router when:
        #   - the leader stands alone (no runner-up at all), OR
        #   - the leader has a clear margin over the runner-up.
        confident = (
            (runner_score == 0 and leader_score >= 1)
            or (leader_score >= 2 and leader_score >= 2 * runner_score)
        )
        if confident:
            # Normalise hit count to a 0..1 confidence
            conf = min(1.0, 0.5 + 0.1 * leader_score)
            return RoutingDecision(
                module_id=leader_id, confidence=conf, method="keyword",
                runner_up=runner_id,
            )

    # Strategy 2 — embedding similarity
    if embedder is not None:
        try:
            top_id, top_sim, runner_id, runner_sim = _embedding_score(query, embedder)
            # Margin of victory matters. If the top two are within 0.03,
            # fall back to module A (Farm & Animal) to avoid ping-ponging.
            margin = top_sim - runner_sim
            if margin < 0.03 and top_sim < 0.5:
                return RoutingDecision(
                    module_id="A", confidence=0.3, method="fallback",
                    runner_up=top_id,
                )
            return RoutingDecision(
                module_id=top_id, confidence=float(top_sim), method="embedding",
                runner_up=runner_id,
            )
        except Exception as e:
            logger.warning("Embedding router failed (%s); falling back to A", e)

    # Final fallback: send to A
    return RoutingDecision(module_id="A", confidence=0.2, method="fallback")
