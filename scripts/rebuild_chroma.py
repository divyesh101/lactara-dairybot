"""Rebuild the Chroma collection from the existing chroma.sqlite3.

The shipped `chroma_db/` was written by a chromadb version whose HNSW
segment format is not readable by chromadb 0.5.x. The text + embeddings
themselves are intact in `embeddings_queue.vector`; only the HNSW index
on disk is unreadable.

This script:
  1. Reads every (id, vector, document, metadata) row from the broken
     `chroma_db/chroma.sqlite3`.
  2. Renames the old folder to `chroma_db_legacy/` (preserved as backup).
  3. Creates a fresh Chroma collection at `chroma_db/` and populates it
     with the extracted data (no re-embedding needed — vectors are
     reused 1:1).

Run once after upgrading chromadb. Idempotent if `chroma_db_legacy/`
already exists (it just exits, leaving the rebuilt DB intact).
"""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings

from config import Config


CHROMA_DIR = Config.CHROMA_DIR
LEGACY_DIR = CHROMA_DIR.parent / "chroma_db_legacy"
SQLITE_PATH = CHROMA_DIR / "chroma.sqlite3"


def extract_rows():
    """Yield (id, vector_floats, document_text, metadata_dict)."""
    if not SQLITE_PATH.exists():
        sys.exit(f"[rebuild] {SQLITE_PATH} not found. Nothing to rebuild.")

    conn = sqlite3.connect(str(SQLITE_PATH))
    cur = conn.cursor()
    # operation==2 is the ADD op in chroma 0.4-0.5; that's the row-creation event.
    cur.execute(
        "SELECT id, vector, encoding, metadata FROM embeddings_queue "
        "WHERE operation = 2 AND vector IS NOT NULL"
    )
    seen_ids: set[str] = set()
    for ext_id, vec_blob, encoding, meta_json in cur.fetchall():
        if ext_id in seen_ids:
            continue
        seen_ids.add(ext_id)
        if encoding != "FLOAT32":
            print(f"[rebuild] WARN: id={ext_id} unexpected encoding {encoding!r}; skipping")
            continue

        n_floats = len(vec_blob) // 4
        vec = list(struct.unpack(f"{n_floats}f", vec_blob))

        meta = json.loads(meta_json) if meta_json else {}
        doc_text = meta.pop("chroma:document", "") or ""

        # Strip None values (Chroma 0.5 rejects nulls)
        meta = {k: ("" if v is None else v) for k, v in meta.items()}

        yield ext_id, vec, doc_text, meta
    conn.close()


def main():
    if LEGACY_DIR.exists():
        print(f"[rebuild] {LEGACY_DIR} already exists — assuming rebuild has been done. Exiting.")
        return

    print("[rebuild] Extracting embeddings from legacy DB…")
    rows = list(extract_rows())
    print(f"[rebuild] Extracted {len(rows)} embeddings.")
    if not rows:
        sys.exit("[rebuild] No rows extracted. Aborting.")

    print(f"[rebuild] Renaming {CHROMA_DIR.name} -> {LEGACY_DIR.name}")
    shutil.move(str(CHROMA_DIR), str(LEGACY_DIR))

    print(f"[rebuild] Creating fresh collection at {CHROMA_DIR}")
    embedder = HuggingFaceEmbeddings(model_name="BAAI/bge-large-en-v1.5")
    vs = Chroma(
        collection_name="knowledge_base",
        embedding_function=embedder,
        persist_directory=str(CHROMA_DIR),
    )

    # Add in batches — Chroma's add_embeddings accepts pre-computed vectors,
    # so we bypass the embedder entirely and reuse the originals 1:1.
    BATCH = 200
    ids   = [r[0] for r in rows]
    embs  = [r[1] for r in rows]
    docs  = [r[2] for r in rows]
    metas = [r[3] for r in rows]

    for i in range(0, len(ids), BATCH):
        end = min(i + BATCH, len(ids))
        vs._collection.add(
            ids=ids[i:end],
            embeddings=embs[i:end],
            documents=docs[i:end],
            metadatas=metas[i:end],
        )
        print(f"[rebuild] Added {end}/{len(ids)}")

    final = vs._collection.count()
    print(f"[rebuild] Done. New collection has {final} documents.")
    print(f"[rebuild] Legacy DB preserved at {LEGACY_DIR}. Safe to delete after sanity-check.")


if __name__ == "__main__":
    main()
