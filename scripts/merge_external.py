"""Merge external dairy literature (Phase 4b output) into Chroma.

Reads every JSONL file under `data/scheduled/` (written by
`scripts/ingest_external.py`) and adds the records to the existing
`chroma_db/` vector store. Idempotent: records whose `id` is already
in the collection are skipped, so re-running this script is safe and
fast on subsequent runs.

Embedding is done with the same `BAAI/bge-large-en-v1.5` model the rest
of the corpus uses, so the new chunks live in the same vector space.

Run:
    python scripts/merge_external.py            # ingest everything
    python scripts/merge_external.py --dry-run  # just count
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path
from typing import Iterable, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

from langchain_chroma import Chroma                           # noqa: E402
from langchain_community.embeddings import HuggingFaceEmbeddings  # noqa: E402

from config import Config                                     # noqa: E402

DATA_DIR = ROOT / "data" / "scheduled"

logging.basicConfig(
    level=logging.INFO,
    format="[merge_external] %(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)


def _iter_records() -> Iterable[dict]:
    if not DATA_DIR.exists():
        logger.error("No %s directory; run scripts/ingest_external.py first.", DATA_DIR)
        return
    for path in sorted(DATA_DIR.glob("*.jsonl")):
        with path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    yield json.loads(line)
                except Exception as e:
                    logger.warning("bad JSON in %s: %s", path.name, e)


def _to_chroma_id(rec_id: str) -> str:
    """Chroma needs string ids; the records already use strings, but
    sanitise just in case."""
    return rec_id.strip()


def _record_to_chunk(rec: dict) -> tuple[str, str, dict]:
    """Return (id, document_text, metadata) for a record."""
    cid = _to_chroma_id(rec["id"])
    text = (rec.get("title", "").strip() + "\n\n" + rec.get("abstract", "").strip()).strip()
    meta = {
        "title":          rec.get("title", "")[:500],
        "authors":        rec.get("authors", "Unknown")[:500],
        "year":           rec.get("year") or "",
        "url":            rec.get("url", ""),
        "section":        rec.get("section", "X"),
        "source_type":    rec.get("source_type", "external"),
        "evidence_level": rec.get("evidence_level", 3),
        "origin":         rec.get("origin", "external"),
        "fetched_at":     rec.get("fetched_at", ""),
        # Keep `type` consistent with the existing corpus convention so
        # the retriever's text/image split still works.
        "type":           "text",
    }
    # Chroma 0.5 rejects None values — coerce to empty strings.
    meta = {k: ("" if v is None else v) for k, v in meta.items()}
    return cid, text, meta


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dry-run", action="store_true", help="Don't write to Chroma; just report.")
    p.add_argument("--batch", type=int, default=64)
    args = p.parse_args(argv)

    records = list(_iter_records())
    if not records:
        logger.info("Nothing to merge.")
        return 0
    logger.info("Found %d records across %s/", len(records), DATA_DIR.name)

    # Connect to Chroma WITHOUT embedding everything yet — we want to
    # peek at existing IDs first to skip duplicates.
    embedder = HuggingFaceEmbeddings(model_name="BAAI/bge-large-en-v1.5")
    vs = Chroma(
        collection_name="knowledge_base",
        embedding_function=embedder,
        persist_directory=str(Config.CHROMA_DIR),
    )

    existing_ids: set[str] = set()
    try:
        # `get()` returns up to 1M ids; our corpus is small enough that
        # one call is fine.
        existing_ids = set(vs._collection.get(include=[]).get("ids") or [])
    except Exception as e:
        logger.warning("could not read existing ids (%s); will rely on add() conflict.", e)

    fresh_chunks: List[tuple[str, str, dict]] = []
    skipped = 0
    seen_in_batch: set[str] = set()  # protects against intra-batch duplicates
    for rec in records:
        try:
            cid, text, meta = _record_to_chunk(rec)
        except Exception as e:
            logger.warning("bad record %r: %s", rec.get("id"), e)
            continue
        if not text or len(text) < 80:
            skipped += 1
            continue
        if cid in existing_ids or cid in seen_in_batch:
            skipped += 1
            continue
        seen_in_batch.add(cid)
        fresh_chunks.append((cid, text, meta))

    logger.info("Will ingest %d new chunks, skip %d existing/short.", len(fresh_chunks), skipped)
    if args.dry_run or not fresh_chunks:
        return 0

    BATCH = max(1, args.batch)
    for i in range(0, len(fresh_chunks), BATCH):
        batch = fresh_chunks[i:i + BATCH]
        ids   = [c[0] for c in batch]
        docs  = [c[1] for c in batch]
        metas = [c[2] for c in batch]
        # Pass texts through the embedder; Chroma stores them.
        vectors = embedder.embed_documents(docs)
        vs._collection.add(
            ids=ids, embeddings=vectors, documents=docs, metadatas=metas,
        )
        logger.info("ingested %d/%d", min(i + BATCH, len(fresh_chunks)), len(fresh_chunks))

    final = vs._collection.count()
    logger.info("Collection now has %d documents.", final)
    return 0


if __name__ == "__main__":
    sys.exit(main())
