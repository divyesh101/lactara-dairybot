"""Citation pipeline: similarity normalisation, knowledge-gap detection,
provenance & confidence scoring, and reference list rendering.

Chroma's `similarity_search_with_score` returns L2 distance for the default
HNSW index (lower = better). We convert to a cosine-style similarity in
[0, 1] so thresholds in `Config` are interpretable.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Iterable, List, Optional

from langchain_core.documents import Document

from config import Config

# ---------------------------------------------------------------------------
# Source-type weights for confidence scoring
# ---------------------------------------------------------------------------
_SOURCE_TYPE_WEIGHTS = {
    "peer_reviewed": 1.0,
    "standard": 0.95,
    "government": 0.85,
    "extension_bulletin": 0.65,
    "textbook": 0.55,
    "other": 0.30,
}

CONFIDENCE_HIGH = "High"
CONFIDENCE_MEDIUM = "Medium"
CONFIDENCE_LOW = "Low"


@dataclass
class Citation:
    n: int                       # 1-based reference number
    title: str
    authors: str
    year: Optional[int]
    url: Optional[str]
    source_type: str
    evidence_level: int
    page: Optional[int]
    snippet: str                 # first ~200 chars of the chunk
    origin: str = "corpus"       # "corpus" | "web" — where this came from

    def to_dict(self) -> dict:
        return {
            "n": self.n,
            "title": self.title,
            "authors": self.authors,
            "year": self.year,
            "url": self.url,
            "source_type": self.source_type,
            "evidence_level": self.evidence_level,
            "page": self.page,
            "snippet": self.snippet,
            "origin": self.origin,
        }


@dataclass
class RetrievalBundle:
    """Everything the post-LLM step needs from retrieval.

    Two related lists:
      - `docs` / `similarities`  : every retrieved chunk, including
                                   duplicates. Used for max/avg similarity.
      - `citation_docs` / `citation_sims` : aligned with `citations`
                                   (after dedup + URL-preference re-rank).
                                   Use these when zipping with `citations`.
    """
    docs: List[Document] = field(default_factory=list)
    similarities: List[float] = field(default_factory=list)
    citations: List[Citation] = field(default_factory=list)
    citation_docs: List[Document] = field(default_factory=list)
    citation_sims: List[float] = field(default_factory=list)
    is_knowledge_gap: bool = False
    confidence_label: str = CONFIDENCE_LOW
    confidence_score: float = 0.0
    source_mix: dict = field(default_factory=dict)   # {"peer_reviewed": 3, "standard": 1, ...}
    max_similarity: float = 0.0
    avg_similarity: float = 0.0

    def references_markdown(self) -> str:
        """Render the numbered References block to append to the LLM answer."""
        if not self.citations:
            return ""
        lines = ["", "---", "### References"]
        for c in self.citations:
            year_part = f" ({c.year})" if c.year else ""
            page_part = f", p. {c.page}" if c.page else ""
            link_part = f" — [link]({c.url})" if c.url else ""
            tag = c.source_type.replace("_", " ")
            lines.append(
                f"[{c.n}] **{c.title}**{year_part}. {c.authors}{page_part}. "
                f"_{tag}, evidence level {c.evidence_level}_{link_part}"
            )
        return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Distance -> similarity
# ---------------------------------------------------------------------------
def l2_to_cosine_sim(distance: float) -> float:
    """Convert Chroma's L2 distance (on L2-normalised vectors) to cosine sim.

    For unit vectors, ||a - b||^2 = 2 - 2*cos(a, b), so:
        cos = 1 - d^2 / 2
    We clamp to [0, 1].
    """
    if distance is None:
        return 0.0
    cos = 1.0 - (float(distance) ** 2) / 2.0
    return max(0.0, min(1.0, cos))


# ---------------------------------------------------------------------------
# Build a RetrievalBundle from raw Chroma results
# ---------------------------------------------------------------------------
def build_bundle(
    docs_with_scores: Iterable[tuple[Document, float]],
    *,
    drop_image_chunks: bool = True,
) -> RetrievalBundle:
    """Convert Chroma's (doc, distance) tuples into a structured bundle.

    Citations are deduplicated by (best-available identifier, page). The
    legacy code keyed on (source_file, page), which collapsed every
    externally-ingested chunk to the same `(None, None)` bucket and
    silently dropped them. We now key on the FIRST non-empty value among
    {url, doi_or_url, source_file, filename, title}, with page as a
    tie-breaker — so each Europe PMC / Wikipedia / DOI source lands as a
    distinct citation.

    After collection we re-sort citations so URL-having (citable, link-
    showable) sources come first, while preserving relative order within
    each group. That way professors see proper, clickable references at
    the top of the list.
    """
    bundle = RetrievalBundle()
    seen: dict[tuple, int] = {}
    # Aligned-with-citations lists (built up while iterating, re-ordered
    # at the end to match the URL-preference sort).
    cit_docs: List[Document] = []
    cit_sims: List[float] = []
    n = 0

    for doc, distance in docs_with_scores:
        if drop_image_chunks and doc.metadata.get("type") == "image":
            # Image chunks are surfaced separately to the UI, not as text refs.
            continue
        sim = l2_to_cosine_sim(distance)
        # `docs`/`similarities` track every retrieved chunk (including
        # duplicates) — used for max/avg similarity stats.
        bundle.docs.append(doc)
        bundle.similarities.append(sim)

        meta = doc.metadata or {}
        ident = (
            meta.get("doi_or_url")
            or meta.get("url")
            or meta.get("source_file")
            or meta.get("filename")
            or meta.get("title")
            or id(doc)  # last-resort: per-instance unique
        )
        key = (ident, meta.get("page"))
        if key in seen:
            continue
        n += 1
        seen[key] = n
        title = meta.get("title") or meta.get("filename") or "Untitled source"
        bundle.citations.append(
            Citation(
                n=n,
                title=str(title).replace(".pdf", "").replace("_", " ").strip(),
                authors=str(meta.get("authors") or "—"),
                year=_safe_int(meta.get("year")),
                url=meta.get("doi_or_url") or meta.get("url"),
                source_type=str(meta.get("source_type") or "other"),
                evidence_level=int(meta.get("evidence_level") or 3),
                page=_safe_int(meta.get("page")),
                snippet=(doc.page_content or "")[:220].replace("\n", " ").strip(),
            )
        )
        cit_docs.append(doc)
        cit_sims.append(sim)

    # Re-rank citations: real-URL sources first, then by similarity, and
    # re-number sequentially. The aligned `citation_docs` / `citation_sims`
    # lists are sorted in lock-step so downstream code can zip the three
    # together safely.
    if bundle.citations:
        order = sorted(
            range(len(bundle.citations)),
            key=lambda i: (
                0 if bundle.citations[i].url else 1,   # url-having first
                -cit_sims[i],                            # then similarity desc
            ),
        )
        new_citations: List[Citation] = []
        new_cit_docs:  List[Document] = []
        new_cit_sims:  List[float] = []
        for new_n, idx in enumerate(order, start=1):
            c = bundle.citations[idx]
            c.n = new_n
            new_citations.append(c)
            new_cit_docs.append(cit_docs[idx])
            new_cit_sims.append(cit_sims[idx])
        bundle.citations = new_citations
        bundle.citation_docs = new_cit_docs
        bundle.citation_sims = new_cit_sims
    else:
        bundle.citation_docs = cit_docs
        bundle.citation_sims = cit_sims

    if bundle.similarities:
        bundle.max_similarity = max(bundle.similarities)
        bundle.avg_similarity = sum(bundle.similarities) / len(bundle.similarities)

    bundle.source_mix = dict(Counter(c.source_type for c in bundle.citations))
    bundle.is_knowledge_gap = bundle.max_similarity < Config.KNOWLEDGE_GAP_THRESHOLD
    bundle.confidence_label, bundle.confidence_score = _confidence(bundle)
    return bundle


def _confidence(bundle: RetrievalBundle) -> tuple[str, float]:
    """Combine retrieval similarity and source-type quality into one score."""
    if not bundle.citations:
        return CONFIDENCE_LOW, 0.0
    sim_term = bundle.avg_similarity
    quality_term = sum(
        _SOURCE_TYPE_WEIGHTS.get(c.source_type, 0.3) for c in bundle.citations
    ) / len(bundle.citations)
    score = 0.6 * sim_term + 0.4 * quality_term
    if score >= Config.CONFIDENCE_HIGH:
        label = CONFIDENCE_HIGH
    elif score >= Config.CONFIDENCE_MEDIUM:
        label = CONFIDENCE_MEDIUM
    else:
        label = CONFIDENCE_LOW
    return label, score


# ---------------------------------------------------------------------------
# Knowledge-gap response template
# ---------------------------------------------------------------------------
KNOWLEDGE_GAP_REPLY = (
    "I don't have reliable scientific sources on this in my knowledge base. "
    "Rather than guess, I'll point you elsewhere:\n\n"
    "- For animal-health questions, please consult a **registered "
    "veterinarian** or your nearest veterinary college extension service.\n"
    "- For processing / quality questions, refer to **FSSAI** "
    "(fssai.gov.in), the relevant **BIS standard** (e.g., IS 1479, "
    "IS 11765), or **Codex Alimentarius** (codexalimentarius.org).\n"
    "- For nutrition, the **NDDB** (nddb.coop) and **ICAR** (icar.org.in) "
    "publish ration tables and feeding standards.\n\n"
    "If you'd like, rephrase the question with more detail or upload a "
    "relevant scientific paper using the **Summarize Paper** tool — I can "
    "ingest it into the knowledge base."
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _safe_int(v) -> Optional[int]:
    if v is None or v == "":
        return None
    try:
        return int(v)
    except (TypeError, ValueError):
        try:
            return int(float(v))
        except (TypeError, ValueError):
            return None


_BARE_NUMBER_RE = re.compile(r"\[\s*(\d+)\s*\]")


def referenced_indices(answer: str) -> set[int]:
    """Find which [n] markers the LLM actually used. Useful for pruning."""
    return {int(m.group(1)) for m in _BARE_NUMBER_RE.finditer(answer or "")}


def web_result_to_citation(wr, n: int) -> Citation:
    """Convert a `web_search.WebResult` to a Citation. Origin tagged 'web'
    so the UI can render a different icon and the LLM context block can
    label it distinctly."""
    return Citation(
        n=n,
        title=wr.title,
        authors=wr.domain,                  # surface the domain as the "author"
        year=None,
        url=wr.url,
        source_type=wr.source_type,
        evidence_level=wr.evidence_level,
        page=None,
        snippet=wr.snippet,
        origin="web",
    )
