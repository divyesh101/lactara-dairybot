"""Phase 4b — offline ingestion of external dairy literature.

Pulls structured metadata + abstracts from FREE academic APIs and writes
JSONL files under `data/scheduled/` for the next `rebuild_chroma.py` run
to embed into the corpus.

Goals:
    - Solve "freshness" without a per-query web hit.
    - Keep every external source citation-clean (DOI / PMID / URL).
    - No HTML scraping → no ToS risk.
    - Cheap (these APIs are free) and idempotent (skip already-ingested DOIs).

Sources used:
    1. Semantic Scholar Graph API   (https://api.semanticscholar.org)
    2. Europe PMC                   (https://europepmc.org/RestfulWebService)
    3. Wikipedia REST               (https://<lang>.wikipedia.org/api/rest_v1)

Each source emits records of shape:

    {
      "id": "doi:10.3168/jds.2024.123" | "pmid:..." | "wiki:Mastitis",
      "title": "...",
      "abstract": "...",          # used as the embedded chunk text
      "authors": "Smith, Jones",
      "year": 2024,
      "url": "https://doi.org/...",
      "source_type": "peer_reviewed" | "encyclopedia",
      "evidence_level": 1 | 2 | 3,
      "section": "B",              # module id (A..I); router-style mapping
      "origin": "external",
      "fetched_at": "2026-05-03",
    }

Run:
    python scripts/ingest_external.py            # all queries, all sources
    python scripts/ingest_external.py --limit 5  # quick test

After ingestion, run `python scripts/rebuild_chroma.py` to embed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Iterable, List, Optional

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "scheduled"
OUT_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="[ingest_external] %(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Module → seed query plan. Each module pulls from a curated, dairy-focused
# query list. Edit/extend here to refresh the corpus on a new topic.
# ---------------------------------------------------------------------------
MODULE_QUERIES = {
    "A": [  # Herd & Welfare
        "dairy cow welfare housing",
        "dairy calf rearing colostrum",
        "dairy cow lameness scoring",
        "biosecurity dairy farm",
    ],
    "B": [  # Nutrition & Fodder
        "dairy cow ration balancing CP TDN ME",
        "silage fermentation dairy",
        "dry matter intake lactating cow",
        "TMR formulation dairy",
    ],
    "C": [  # Milking & Hygiene
        "somatic cell count mastitis dairy",
        "teat dip milking parlor hygiene",
        "clean milk production protocol",
        "subclinical mastitis detection",
    ],
    "D": [  # Cold Chain
        "bulk milk cooler temperature contamination",
        "raw milk cold chain transit",
        "psychrotrophic bacteria raw milk",
    ],
    "E": [  # Dairy Processing
        "HTST pasteurization D value Z value",
        "UHT milk processing",
        "milk homogenization fat globule",
        "CIP cleaning in place dairy",
    ],
    "F": [  # Quality & Food Safety
        "FSSAI milk adulteration testing",
        "MBRT methylene blue reduction test",
        "Codex dairy standards",
        "HACCP dairy plant",
    ],
    "G": [  # Packaging
        "aseptic packaging UHT milk shelf life",
        "modified atmosphere packaging cheese",
        "dairy product labelling regulation",
    ],
    "H": [  # Sustainability
        "dairy whey recovery utilisation",
        "biogas digester dairy manure",
        "dairy effluent treatment plant",
        "dairy carbon footprint",
    ],
    "I": [  # Breeding & Reproduction
        "estrus heat detection dairy cow",
        "artificial insemination conception dairy",
        "calving interval dairy cow",
    ],
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _now() -> str:
    return dt.date.today().isoformat()


def _stable_id(prefix: str, payload: str) -> str:
    h = hashlib.sha1(payload.encode("utf-8", errors="ignore")).hexdigest()[:16]
    return f"{prefix}:{h}"


def _read_existing_ids(out_path: Path) -> set[str]:
    """Read any pre-existing JSONL so we don't re-ingest the same paper."""
    if not out_path.exists():
        return set()
    seen: set[str] = set()
    try:
        with out_path.open("r", encoding="utf-8") as f:
            for line in f:
                try:
                    rec = json.loads(line)
                    rid = rec.get("id")
                    if rid:
                        seen.add(rid)
                except Exception:
                    continue
    except Exception as e:
        logger.warning("could not read %s (%s)", out_path, e)
    return seen


def _write_records(out_path: Path, records: Iterable[dict]) -> int:
    """Append records to JSONL. Returns number written."""
    n = 0
    with out_path.open("a", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n += 1
    return n


# ---------------------------------------------------------------------------
# Source 1 — Semantic Scholar Graph API
# ---------------------------------------------------------------------------
def fetch_semantic_scholar(query: str, *, section: str, limit: int = 10) -> List[dict]:
    """Free, no-auth-required. Rate limit: 100 req/sec/IP. We add a small
    sleep between calls to be polite."""
    fields = "title,abstract,authors,year,url,externalIds,publicationTypes"
    url = (
        "https://api.semanticscholar.org/graph/v1/paper/search"
        f"?query={requests.utils.quote(query)}"
        f"&limit={limit}&fields={fields}"
    )
    try:
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        logger.warning("Semantic Scholar query %r failed: %s", query, e)
        return []

    out = []
    for paper in data.get("data") or []:
        abstract = (paper.get("abstract") or "").strip()
        title    = (paper.get("title") or "").strip()
        if not abstract or not title:
            # No abstract → not useful as a corpus chunk.
            continue
        ext = paper.get("externalIds") or {}
        doi = ext.get("DOI")
        ssid = paper.get("paperId") or ""
        rid = f"doi:{doi}" if doi else _stable_id("ss", title + abstract[:200])
        authors_raw = paper.get("authors") or []
        authors = ", ".join(a.get("name", "") for a in authors_raw[:6]) or "Unknown"
        out.append({
            "id": rid,
            "title": title,
            "abstract": abstract,
            "authors": authors,
            "year": paper.get("year"),
            "url": paper.get("url") or (f"https://doi.org/{doi}" if doi else ""),
            "source_type": "peer_reviewed",
            "evidence_level": 1,
            "section": section,
            "origin": "external:semanticscholar",
            "fetched_at": _now(),
        })
    return out


# ---------------------------------------------------------------------------
# Source 2 — Europe PMC
# ---------------------------------------------------------------------------
def fetch_europe_pmc(query: str, *, section: str, limit: int = 10) -> List[dict]:
    """Free, no-auth. Returns abstracts where available."""
    url = (
        "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
        f"?query={requests.utils.quote(query)}"
        f"&format=json&pageSize={limit}&resultType=core"
    )
    try:
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        logger.warning("Europe PMC query %r failed: %s", query, e)
        return []

    out = []
    for paper in (data.get("resultList") or {}).get("result") or []:
        abstract = (paper.get("abstractText") or "").strip()
        title    = (paper.get("title") or "").strip()
        if not abstract or not title:
            continue
        pmid = paper.get("pmid") or ""
        doi  = paper.get("doi")  or ""
        rid = (
            f"pmid:{pmid}" if pmid else
            f"doi:{doi}"   if doi  else
            _stable_id("epmc", title + abstract[:200])
        )
        url_for_paper = (
            f"https://europepmc.org/article/MED/{pmid}" if pmid else
            (f"https://doi.org/{doi}" if doi else "")
        )
        out.append({
            "id": rid,
            "title": title,
            "abstract": abstract,
            "authors": paper.get("authorString") or "Unknown",
            "year": int(paper["pubYear"]) if str(paper.get("pubYear", "")).isdigit() else None,
            "url": url_for_paper,
            "source_type": "peer_reviewed",
            "evidence_level": 1,
            "section": section,
            "origin": "external:europepmc",
            "fetched_at": _now(),
        })
    return out


# ---------------------------------------------------------------------------
# Source 3 — Wikipedia REST (encyclopedic background)
# ---------------------------------------------------------------------------
def fetch_wikipedia(query: str, *, section: str, limit: int = 3) -> List[dict]:
    """Best for encyclopedic context ("what is mastitis", "what is silage")."""
    # 1. Search for matching articles.
    search_url = (
        "https://en.wikipedia.org/w/api.php"
        f"?action=query&list=search&srsearch={requests.utils.quote(query)}"
        f"&srlimit={limit}&format=json"
    )
    try:
        r = requests.get(search_url, timeout=15, headers={"User-Agent": "Lactara/0.1"})
        r.raise_for_status()
        hits = ((r.json() or {}).get("query") or {}).get("search") or []
    except Exception as e:
        logger.warning("Wikipedia search %r failed: %s", query, e)
        return []

    out = []
    for hit in hits:
        title = hit.get("title") or ""
        if not title:
            continue
        # 2. Fetch the article summary (REST v1).
        summ_url = (
            f"https://en.wikipedia.org/api/rest_v1/page/summary/"
            f"{requests.utils.quote(title)}"
        )
        try:
            r2 = requests.get(summ_url, timeout=15, headers={"User-Agent": "Lactara/0.1"})
            r2.raise_for_status()
            summ = r2.json() or {}
        except Exception as e:
            logger.warning("Wikipedia summary %r failed: %s", title, e)
            continue
        extract = (summ.get("extract") or "").strip()
        if not extract:
            continue
        out.append({
            "id": f"wiki:{title}",
            "title": title,
            "abstract": extract,
            "authors": "Wikipedia contributors",
            "year": None,
            "url": (summ.get("content_urls") or {}).get("desktop", {}).get("page", ""),
            "source_type": "encyclopedia",
            "evidence_level": 3,
            "section": section,
            "origin": "external:wikipedia",
            "fetched_at": _now(),
        })
        # Rate-limit gently to stay well under WP's "100 req/sec" rule.
        time.sleep(0.1)
    return out


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------
def ingest_module(section: str, queries: List[str], *, limit: int) -> int:
    out_path = OUT_DIR / f"module_{section}.jsonl"
    seen = _read_existing_ids(out_path)
    fresh: List[dict] = []
    for q in queries:
        logger.info("[%s] querying: %r", section, q)
        for fn in (fetch_semantic_scholar, fetch_europe_pmc, fetch_wikipedia):
            try:
                recs = fn(q, section=section, limit=limit)
            except Exception as e:
                logger.warning("source %s failed for %r: %s", fn.__name__, q, e)
                continue
            for rec in recs:
                if rec["id"] in seen:
                    continue
                seen.add(rec["id"])
                fresh.append(rec)
            # Be polite between source calls.
            time.sleep(0.25)
    n = _write_records(out_path, fresh)
    logger.info("[%s] +%d new records -> %s", section, n, out_path.name)
    return n


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--module", "-m", default="all",
        help="A..I or 'all' (default).",
    )
    p.add_argument(
        "--limit", "-l", type=int, default=8,
        help="Max records per (query, source). Default 8.",
    )
    args = p.parse_args(argv)

    targets = (
        list(MODULE_QUERIES.keys())
        if args.module == "all"
        else [args.module.upper()]
    )

    total = 0
    for sec in targets:
        if sec not in MODULE_QUERIES:
            logger.error("unknown module %s; skipping.", sec)
            continue
        total += ingest_module(sec, MODULE_QUERIES[sec], limit=args.limit)

    logger.info("DONE — wrote %d new records to %s/", total, OUT_DIR)
    if total > 0:
        logger.info(
            "Next: run `python scripts/rebuild_chroma.py` to embed these "
            "records into the Chroma vector store."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
