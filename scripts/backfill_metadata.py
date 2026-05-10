"""One-shot script to backfill the new metadata schema onto the existing
Chroma collection.

For each of the 1001 existing chunks we add:
  - section          : A..H, picked by embedding similarity to module scopes
  - source_type      : extension_bulletin / textbook / standard / etc., picked
                       by hard-coded mapping from `filename`
  - evidence_level   : 1..3, derived from source_type
  - title            : human-readable title for the source PDF
  - authors, year, doi_or_url : best-effort, from a small lookup table

Run from the repo root:

    python scripts/backfill_metadata.py

The script is idempotent — re-running it just overwrites the same fields.
A `--dry-run` flag is supported so you can preview what would change.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

# Ensure the repo root is importable when this script is run directly
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings

from config import Config
from modules import MODULES


# ---------------------------------------------------------------------------
# Hard-coded source metadata for the three PDFs already in the Chroma DB.
# Backfill is best-effort — the user can extend this table when adding
# new PDFs, or replace it entirely with a CSV.
# ---------------------------------------------------------------------------
SOURCE_METADATA = {
    "Farmers-Handbook-fifth-Edition-2016-final.pdf": {
        "title": "Dairy Farmer's Handbook (Fifth Edition)",
        "authors": "Government of Kenya — Ministry of Agriculture, Livestock & Fisheries",
        "year": 2016,
        "doi_or_url": "https://www.kdb.go.ke/wp-content/uploads/2017/02/DairyFarmersHandbook.pdf",
        "source_type": "extension_bulletin",
        "evidence_level": 3,
    },
    "dairy-english.pdf": {
        "title": "Dairy Cattle Management — English Reference",
        "authors": "—",
        "year": None,
        "doi_or_url": None,
        "source_type": "textbook",
        "evidence_level": 3,
    },
    "kmdp_-_handbook_modular_cow_barn_design_for_smallholder_dairy_entrepreneurs_0_compressed.pdf": {
        "title": "Modular Cow Barn Design for Smallholder Dairy Entrepreneurs",
        "authors": "Kenya Market-Led Dairy Programme (KMDP) / SNV Netherlands",
        "year": 2017,
        "doi_or_url": "https://snv.org/cms/sites/default/files/explore/download/kmdp_-_handbook_modular_cow_barn_design_for_smallholder_dairy_entrepreneurs_0.pdf",
        "source_type": "extension_bulletin",
        "evidence_level": 3,
    },
}

DEFAULT_SOURCE = {
    "title": "Unknown source",
    "authors": "—",
    "year": None,
    "doi_or_url": None,
    "source_type": "other",
    "evidence_level": 3,
}


def cosine_classify(query_vec: np.ndarray, mod_vecs: np.ndarray) -> tuple[str, float]:
    sims = mod_vecs @ query_vec
    idx = int(np.argmax(sims))
    return MODULES[idx].id, float(sims[idx])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="don't write changes back")
    ap.add_argument("--limit", type=int, default=None, help="only process N chunks (debug)")
    ap.add_argument("--batch", type=int, default=64, help="embedding batch size")
    args = ap.parse_args()

    print(f"[backfill] Loading embeddings: {Config.EMBEDDING_MODEL}")
    embedder = HuggingFaceEmbeddings(model_name="BAAI/bge-large-en-v1.5")

    print("[backfill] Embedding module scopes…")
    mod_texts = [f"{m.title}. {m.scope}" for m in MODULES]
    mod_vecs = np.asarray(embedder.embed_documents(mod_texts), dtype=np.float32)
    mod_vecs /= np.linalg.norm(mod_vecs, axis=1, keepdims=True)

    print(f"[backfill] Opening Chroma at {Config.CHROMA_DIR}")
    vs = Chroma(
        collection_name="knowledge_base",
        embedding_function=embedder,
        persist_directory=str(Config.CHROMA_DIR),
    )

    raw = vs.get(include=["documents", "metadatas", "embeddings"])
    ids = raw["ids"]
    docs = raw["documents"]
    metas = raw["metadatas"]
    embs = raw.get("embeddings")

    if args.limit:
        ids = ids[: args.limit]
        docs = docs[: args.limit]
        metas = metas[: args.limit]
        embs = embs[: args.limit] if embs is not None else None

    n = len(ids)
    print(f"[backfill] {n} chunks to process")

    # We need vectors per chunk. If Chroma didn't return them (it sometimes
    # omits embeddings in `.get()`), we re-embed the page_content in batches.
    have_embs = embs is not None and len(embs) == n
    if have_embs:
        chunk_vecs = np.asarray(embs, dtype=np.float32)
    else:
        print("[backfill] Embeddings not returned by Chroma; re-embedding chunks (slow)…")
        chunk_vecs_list = []
        for i in range(0, n, args.batch):
            batch = docs[i : i + args.batch]
            chunk_vecs_list.append(np.asarray(embedder.embed_documents(batch), dtype=np.float32))
            print(f"  embedded {min(i+args.batch, n)}/{n}")
        chunk_vecs = np.concatenate(chunk_vecs_list, axis=0)

    # L2-normalise
    norms = np.linalg.norm(chunk_vecs, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    chunk_vecs = chunk_vecs / norms

    # Classify
    section_counts: dict[str, int] = {m.id: 0 for m in MODULES}
    new_metadatas = []
    for i in range(n):
        meta = dict(metas[i] or {})
        # Section
        section_id, sim = cosine_classify(chunk_vecs[i], mod_vecs)
        meta["section"] = section_id
        meta["section_confidence"] = round(sim, 4)
        section_counts[section_id] += 1

        # Source-type / title / authors / year
        fname = (meta.get("filename") or "").strip()
        src = SOURCE_METADATA.get(fname, DEFAULT_SOURCE)
        for k, v in src.items():
            # Don't overwrite if richer metadata was added later
            if not meta.get(k):
                meta[k] = v if v is not None else ""

        new_metadatas.append(meta)

    print("\n[backfill] Section distribution:")
    for sid, count in section_counts.items():
        title = next(m.title for m in MODULES if m.id == sid)
        print(f"  {sid} {title:42s} {count:4d}")

    if args.dry_run:
        print("\n[backfill] --dry-run: not persisting changes.")
        # Print one example so the user can sanity-check
        print("\nExample chunk #0 metadata:")
        print(json.dumps(new_metadatas[0], indent=2, default=str))
        return

    print("\n[backfill] Persisting metadata via vectorstore.update_documents…")
    # Chroma supports updating metadata via `_collection.update`
    vs._collection.update(ids=ids, metadatas=new_metadatas)
    print("[backfill] Done.")


if __name__ == "__main__":
    main()
