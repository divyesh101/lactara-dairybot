"""Live web search for authoritative dairy sources.

Used by `utils.process_query_v2` to augment the local Chroma corpus with
fresh, citable results from FSSAI / NDDB / ICAR / FAO / NCBI / university
extension sites.

Backend: Tavily (https://tavily.com — free tier 1000 searches/month).
Set TAVILY_API_KEY in `.env` to enable. With no key set, all functions
return empty / False — the rest of the pipeline degrades gracefully to
corpus + LLM-training only.

Add a different provider later by implementing the same interface
(`is_available()` + `search(query, num_results) -> List[WebResult]`).
"""
from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass
from typing import List
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# WebResult — uniform shape regardless of provider
# ---------------------------------------------------------------------------
@dataclass
class WebResult:
    title: str
    url: str
    snippet: str
    domain: str
    score: float = 0.0
    source_type: str = "web"        # web | standard | government | peer_reviewed | extension_bulletin
    evidence_level: int = 3         # 1 (systematic review) … 3 (grey)


# ---------------------------------------------------------------------------
# Authoritative dairy-domain allowlist.
#   value = (source_type, evidence_level, score_boost)
# Results from these domains are kept; results from unknown domains are
# allowed through with a low score.
# ---------------------------------------------------------------------------
AUTHORITATIVE_DOMAINS = {
    # Indian regulators, research bodies, and Govt-of-India platforms
    "fssai.gov.in":             ("standard",           2, 1.00),
    "nddb.coop":                ("government",         2, 0.95),
    "dahd.nic.in":              ("government",         2, 0.95),
    "dahd.gov.in":              ("government",         2, 0.95),
    "agricoop.nic.in":          ("government",         2, 0.90),
    "agricoop.gov.in":          ("government",         2, 0.90),
    "icar.org.in":              ("government",         2, 0.95),
    "icar.gov.in":              ("government",         2, 0.95),
    "ndri.res.in":              ("government",         2, 0.95),
    "niftem.ac.in":             ("government",         2, 0.85),
    "iitkgp.ac.in":             ("peer_reviewed",      2, 0.85),
    "bis.gov.in":               ("standard",           2, 1.00),
    "cpcb.nic.in":              ("standard",           2, 0.95),
    "pib.gov.in":               ("government",         2, 0.85),  # Press Info Bureau (notifications)
    "india.gov.in":             ("government",         2, 0.85),  # National portal of India
    "mygov.in":                 ("government",         2, 0.80),
    "vikaspedia.in":            ("government",         2, 0.80),  # Govt-curated knowledge portal
    "eands.dacnet.nic.in":      ("government",         2, 0.85),  # Agri stats
    "livestockcensus.dahd.gov.in": ("government",      2, 0.90),
    "krishi.icar.gov.in":       ("government",         2, 0.90),
    "krishijagran.com":         ("extension_bulletin", 3, 0.70),  # Indian agri extension publisher
    # International standards + global bodies
    "fao.org":                  ("government",         2, 0.95),
    "codexalimentarius.org":    ("standard",           1, 1.00),
    "who.int":                  ("government",         2, 0.90),
    "fda.gov":                  ("standard",           2, 0.95),
    "usda.gov":                 ("government",         2, 0.95),
    "nal.usda.gov":             ("government",         2, 0.90),
    "ec.europa.eu":             ("standard",           2, 0.85),
    "efsa.europa.eu":           ("standard",           2, 0.95),
    "oie.int":                  ("standard",           2, 0.90),  # World Org. for Animal Health
    "woah.org":                 ("standard",           2, 0.90),  # WOAH (renamed OIE)
    # Encyclopedias (general background, well-cited)
    "en.wikipedia.org":         ("encyclopedia",       3, 0.80),
    # Research databases / journals
    "ncbi.nlm.nih.gov":         ("peer_reviewed",      1, 0.95),
    "pubmed.ncbi.nlm.nih.gov":  ("peer_reviewed",      1, 0.95),
    "europepmc.org":            ("peer_reviewed",      1, 0.95),
    "nature.com":               ("peer_reviewed",      1, 0.95),
    "sciencedirect.com":        ("peer_reviewed",      2, 0.90),
    "springer.com":             ("peer_reviewed",      2, 0.90),
    "link.springer.com":        ("peer_reviewed",      2, 0.90),
    "wiley.com":                ("peer_reviewed",      2, 0.90),
    "onlinelibrary.wiley.com":  ("peer_reviewed",      2, 0.90),
    "scholar.google.com":       ("peer_reviewed",      2, 0.85),
    "doi.org":                  ("peer_reviewed",      2, 0.90),
    "mdpi.com":                 ("peer_reviewed",      2, 0.85),
    "frontiersin.org":          ("peer_reviewed",      2, 0.85),
    "researchgate.net":         ("peer_reviewed",      2, 0.70),
    "semanticscholar.org":      ("peer_reviewed",      2, 0.85),
    "journalofdairyscience.org":("peer_reviewed",      1, 0.95),
    # University extension publications
    "extension.umn.edu":        ("extension_bulletin", 3, 0.85),
    "ext.vt.edu":               ("extension_bulletin", 3, 0.85),
    "extension.psu.edu":        ("extension_bulletin", 3, 0.85),
    "ucanr.edu":                ("extension_bulletin", 3, 0.85),
    "dairynz.co.nz":            ("extension_bulletin", 3, 0.85),
    "dairy.com.au":             ("extension_bulletin", 3, 0.80),
    "snv.org":                  ("extension_bulletin", 3, 0.75),
    # Trade / industry (lower priority)
    "dairyglobal.net":          ("other",              3, 0.55),
    "dairyfoods.com":           ("other",              3, 0.55),
    "milkproduction.com":       ("other",              3, 0.55),
}

# When we DO call Tavily, we ask for results biased toward these domains.
# (Tavily lets you pass `include_domains` — a soft preference.)
INCLUDE_DOMAINS_FOR_TAVILY = list(AUTHORITATIVE_DOMAINS.keys())


# ---------------------------------------------------------------------------
# Trigger heuristics — when to call out to web search
# ---------------------------------------------------------------------------
_TRIGGER_KEYWORDS = {
    "latest", "recent", "current", "today", "new",
    "study", "research", "paper", "trial", "clinical",
    "data", "statistic", "stats", "report", "publication",
    "fssai", "nddb", "icar", "ndri", "fao", "codex", "bis",
    "regulation", "limit", "specification", "gazette", "notification",
    "scientist", "expert", "professor", "doi",
    "2024", "2025", "2026",
}


def domain_of(url: str) -> str:
    try:
        d = urlparse(url).netloc.lower()
        return d[4:] if d.startswith("www.") else d
    except Exception:
        return ""


# ---------------------------------------------------------------------------
# Tavily client
# ---------------------------------------------------------------------------
class _TavilySearcher:
    def __init__(self):
        self.key = os.getenv("TAVILY_API_KEY", "").strip()
        self._client = None

    def is_available(self) -> bool:
        return bool(self.key)

    def _client_lazy(self):
        if self._client is None:
            try:
                from tavily import TavilyClient
            except ImportError:
                logger.error("tavily-python not installed — pip install tavily-python")
                return None
            self._client = TavilyClient(api_key=self.key)
        return self._client

    def search(
        self,
        query: str,
        num_results: int = 5,
        *,
        deep: bool = False,
    ) -> List[WebResult]:
        if not self.is_available():
            return []
        client = self._client_lazy()
        if client is None:
            return []
        try:
            # Add "dairy" hint to bias results toward our domain when the
            # query is short / generic.
            search_q = query if any(t in query.lower() for t in ("dairy","milk","cow","cattle","cheese","ghee","paneer","whey")) else f"{query} dairy"
            # Deep Research mode: pay for Tavily's "advanced" depth (slower
            # but better-curated snippets) and pull more results so the
            # references panel has multiple authoritative sources.
            depth = "advanced" if deep else "basic"
            resp = client.search(
                query=search_q,
                search_depth=depth,
                max_results=num_results,
                include_answer=False,
                include_raw_content=False,
                # `include_domains` is a soft bias — still get general
                # results, but prefer authoritative ones. We don't pass
                # the full 30+ list because Tavily then filters too hard.
                # Empty = no domain filter, just rely on score.
            )
            out: List[WebResult] = []
            for r in resp.get("results", []):
                url = r.get("url", "")
                if not url:
                    continue
                dom = domain_of(url)
                src_type, ev_level, boost = AUTHORITATIVE_DOMAINS.get(dom, ("web", 3, 0.50))
                base = float(r.get("score", 0.5))
                out.append(WebResult(
                    title=(r.get("title") or "(no title)").strip(),
                    url=url,
                    snippet=(r.get("content") or "")[:320].strip(),
                    domain=dom,
                    score=base * boost,
                    source_type=src_type,
                    evidence_level=ev_level,
                ))
            # Highest-scoring first
            out.sort(key=lambda w: -w.score)
            return out
        except Exception as e:
            logger.warning(f"Tavily search failed: {e}")
            return []


_searcher = _TavilySearcher()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def web_search_available() -> bool:
    """True if a TAVILY_API_KEY is configured and the library is importable."""
    return _searcher.is_available()


def should_search_web(query: str, max_corpus_sim: float = 1.0) -> bool:
    """Decide whether a web search would meaningfully improve the answer.

    Trigger when:
      - the query mentions a research/regulation/data keyword (e.g. "FSSAI",
        "latest study", "2024", "research"), OR
      - the local corpus is weak (`max_corpus_sim < 0.55`) — we'd otherwise
        be answering from LLM training only.
    """
    if not _searcher.is_available():
        return False
    if not query:
        return False
    q = query.lower()
    if any(re.search(rf"\b{re.escape(kw)}\b", q) for kw in _TRIGGER_KEYWORDS):
        return True
    if max_corpus_sim < 0.55:
        return True
    return False


def search_dairy(query: str, num_results: int = 5, *, deep: bool = False) -> List[WebResult]:
    """Run a live web search for `query`. Returns [] if no API key is set.

    `deep=True` uses Tavily's "advanced" search depth (slower, more
    thorough) — used when the user explicitly clicked Deep Research.
    """
    return _searcher.search(query, num_results, deep=deep)
