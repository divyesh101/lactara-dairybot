# DairyBot — Architecture (v2.1)

A modular, citation-first dairy supply-chain assistant.

> This document describes the **current** state of the system after the
> v2 refactor. The previous v1 architecture (single-purpose Q&A wrapper)
> is preserved in git history.

> **v2.1 runtime status (post local-setup pass).** The shipped Chroma DB
> at `chroma_db/` was originally written by an old chromadb that left a
> mixed-version HNSW segment behind. We upgraded to **chromadb 0.5.23**,
> ran [`scripts/rebuild_chroma.py`](scripts/rebuild_chroma.py) to extract
> the 1001 embeddings straight from `chroma.sqlite3` and reseed a fresh
> collection (legacy data preserved at `chroma_db_legacy/`), then ran
> [`scripts/backfill_metadata.py`](scripts/backfill_metadata.py) — the
> module-section distribution is now A:322, B:164, C:133, D:19, E:38,
> F:250, G:7, H:68. We also added a Mistral 1.x import shim in
> [utils.py](utils.py) and [api.py](api.py). Tests: **59/59 passing** in
> the new venv. End-to-end smoke tests for `/health`, `/modules`,
> `/calculators`, `/chat` (text + red-flag + knowledge-gap), `/calculate`
> all green.

---

## 1. High-level system

```
                                     ┌── modules/registry.py (A..H scope, system prompt)
                                     │
 user query ──► api.py /chat         │
                  │                  │
                  ▼                  │
        safety.classify_risk ──► tier (informational | caution | veterinary_urgent)
                  │              + red-flag description (if matched)
                  ▼
        router.route ────────────► module_id (manual override > keyword > embedding > A)
                  │
                  ▼
        utils._retrieve(module-filtered Chroma similarity_search_with_score)
                  │
                  ▼
        citations.build_bundle ──► {docs, similarities, citations, confidence,
                                    source_mix, is_knowledge_gap}
                  │
                  ├──► is_knowledge_gap?  ──► return KNOWLEDGE_GAP_REPLY (no LLM)
                  │
                  ▼
        LLM call:
          * text  → Groq llama-3.3-70b-versatile
          * image → Mistral pixtral-12b-2409 → mistral-large-latest (refine)
                  │
                  ▼
        append References block (citations.references_markdown)
                  │
                  ▼
        safety.apply_disclaimer (banner ⊕ footer per tier)
                  │
                  ▼
        api.py packs answer + citations + provenance + images + followups
                  │
                  ▼
        React frontend renders chat bubble + ProvenancePanel
```

---

## 2. File-by-file responsibilities

### Pipeline core

| File | Role |
|---|---|
| [config.py](config.py) | All env-sourced API keys (`.env`). Knowledge-gap and confidence thresholds. Module-ID whitelist. |
| [safety.py](safety.py) | 27-pattern red-flag regex list (`_RED_FLAGS_RAW`), risk-tier classifier (`classify_risk`), disclaimer renderer (`apply_disclaimer`). |
| [router.py](router.py) | `route(query, embedder, manual_override)` → `RoutingDecision`. Cheap keyword pass first; falls back to embedding-similarity against each module's `scope` text (cached on disk at `chroma_db/router_module_embeddings.npy`). Manual override always wins. |
| [modules/registry.py](modules/registry.py) | Frozen dataclass `Module(id, title, icon, one_liner, scope, keywords, calculators, disclaimer_tier, system_prompt)` × 8. Helpers `get_module()` and `module_choices()` (the latter is the JSON shape served by `/modules`). |
| [citations.py](citations.py) | `Citation` dataclass + `RetrievalBundle`. `l2_to_cosine_sim()` converts Chroma's L2 distance to cosine similarity in [0, 1]. `build_bundle()` deduplicates citations by `(source_file, page)`, computes `is_knowledge_gap`, computes a confidence label from `0.6 × avg_sim + 0.4 × source-quality`. `KNOWLEDGE_GAP_REPLY` is the polite refusal template. |
| [utils.py](utils.py) | The runtime pipeline. `process_query_v2()` is the new entry point; `process_query()` is a legacy 2-tuple shim that wraps it. `_retrieve()` does module-filtered Chroma search with an unfiltered fallback when the filter matches < k. `_build_text_messages()` assembles the chat-completion call with the module's system prompt and the numbered context block. `_vision_pipeline()` handles image queries through Pixtral → Mistral-Large. |
| [api.py](api.py) | FastAPI surface. See §3. |

### Calculators

| File | Calculator |
|---|---|
| [calculators/registry.py](calculators/registry.py) | `CALCULATORS` dict (id → label, module, schema, runner). `calculator_choices()` exposes the JSON schema the React Tools menu auto-builds forms from. `run_calculator(id, payload)` is the dispatcher. |
| [calculators/feed_ration.py](calculators/feed_ration.py) | NRC-2001 simplified DM/CP/ME factorial method + a starting ration mix. |
| [calculators/pasteurization_eq.py](calculators/pasteurization_eq.py) | D-value / z-value math + log-reduction + LTLT/HTST/UHT comparison block. |
| [calculators/scc_severity.py](calculators/scc_severity.py) | SCC bands → severity → vet-referral flag. |
| [calculators/cold_chain_risk.py](calculators/cold_chain_risk.py) | Linearly-interpolated growth rate × hours → log increase → risk band. |
| [calculators/adulteration_test_selector.py](calculators/adulteration_test_selector.py) | Symptom keyword → confirmatory test (DMAB, lactometer, MBRT, …). |
| [calculators/cip_cycle.py](calculators/cip_cycle.py) | 5-step CIP plan scaled by soil load + line size. |

### Knowledge base

| Path | Contents |
|---|---|
| [chroma_db/](chroma_db/) | Chroma 0.4.24 collection `knowledge_base`, 1001 chunks from 3 extension PDFs, `BAAI/bge-large-en-v1.5` embeddings. |
| [data/](data/) | Empty (source PDFs were never committed). Drop PDFs here and re-run [setup.py](setup.py) to extend. |
| [scripts/backfill_metadata.py](scripts/backfill_metadata.py) | One-shot script to add `section`, `source_type`, `evidence_level`, `title`, `authors`, `year`, `doi_or_url` onto every existing chunk. Section is picked by embedding-similarity to module scopes; source-type is hard-coded per filename. Idempotent; supports `--dry-run`. |

### Frontend (React + Vite + Tailwind 4)

| File | Role |
|---|---|
| [frontend-react/src/App.jsx](frontend-react/src/App.jsx) | Top-level state. Fetches `/modules` and `/calculators` at mount. Tracks `pinnedModule` (manual override) and `lastResponse` (provenance). Sends `manual_module` to `/chat` and stores returned `module_id`, `citations`, `provenance` on each assistant message. |
| [frontend-react/src/components/Sidebar.jsx](frontend-react/src/components/Sidebar.jsx) | Adds an "A–H Modules" block above the chat-history list. Click a module to pin it; click again to unpin. |
| [frontend-react/src/components/MessageBubble.jsx](frontend-react/src/components/MessageBubble.jsx) | Renders a "Module X" pill above each assistant bubble, plus a risk-tier pill when tier ≠ informational. |
| [frontend-react/src/components/SmartTools.jsx](frontend-react/src/components/SmartTools.jsx) | Right-hand "Provenance & Tools" panel: module + routing method + confidence + risk + red-flag warning + source mix + numbered References + model + latency, plus a Tools section that auto-builds a form per calculator and POSTs to `/calculate`. |
| [frontend-react/src/components/ChatWindow.jsx](frontend-react/src/components/ChatWindow.jsx) | Unchanged from v1 (still works because all the module/citation rendering moved to MessageBubble + SmartTools). |
| [frontend-react/postcss.config.js](frontend-react/postcss.config.js) | Local empty PostCSS config to override a stray one in the user's home directory. |

### Tests

| File | Coverage |
|---|---|
| [tests/test_safety.py](tests/test_safety.py) | Red-flag patterns, tier classifier, disclaimer rendering. 11 tests. |
| [tests/test_router.py](tests/test_router.py) | Manual override, keyword routing for E/A/F/D/G, fallback for off-topic. 9 tests. |
| [tests/test_citations.py](tests/test_citations.py) | L2→cos conversion, dedup, knowledge-gap, references markdown, confidence scoring. 14 tests. |
| [tests/test_calculators.py](tests/test_calculators.py) | Each of the 6 calculators: happy path, edge cases, validation. 17 tests. |
| [tests/test_modules.py](tests/test_modules.py) | Module integrity (8 IDs, system prompts, keyword counts, calculator IDs valid). 6 tests. |

**Total: 59 unit tests, all passing in <1 s.** None require network or LLM credits.

---

## 3. API surface

| Method | Path | In | Out |
|---|---|---|---|
| GET | `/` | — | `{status, name, version}` |
| GET | `/health` | — | `{status, vectorstore, llm, groq}` |
| GET | `/modules` | — | `{modules: [{id, title, icon, one_liner, calculators}]}` |
| GET | `/calculators` | — | `{calculators: [{id, label, module, description, inputs}]}` |
| POST | `/calculate` | `{calculator_id, payload}` | `{status, result \| error}` |
| POST | `/chat` | `{query, language, image_data?, chat_history?, manual_module?}` | full provenance bundle (see below) |
| POST | `/explain_simpler` | `{text, language}` | `{status, text}` |
| POST | `/summarize_paper` | multipart PDF | `{status, module_id, module_confidence, summary, filename}` |
| POST | `/summarize` | `{text}` | `{status, title}` |
| POST | `/transcribe` | multipart audio | `{status, text}` |

The `/chat` response shape:

```json
{
  "status": "success",
  "answer": "<markdown with [n] markers + References + disclaimer>",
  "response": "<alias of answer for backward-compat with old frontend>",
  "module_id": "E",
  "risk_tier": "informational",
  "citations": [
    {
      "n": 1,
      "title": "BIS IS 1479 Part II — Methods of test for milk",
      "authors": "Bureau of Indian Standards",
      "year": 1961,
      "url": "https://bis.gov.in/...",
      "source_type": "standard",
      "evidence_level": 2,
      "page": 12,
      "snippet": "Methylene blue reduction test …"
    }
  ],
  "images": [{ "image_content": "...", "description": "...", "source": "..." }],
  "provenance": {
    "module_id": "E",
    "module_title": "Dairy Processing & Engineering",
    "routing_method": "keyword",
    "routing_confidence": 0.7,
    "runner_up_module": "F",
    "risk_tier": "informational",
    "red_flag": null,
    "red_flag_match": null,
    "retrieval_k": 5,
    "max_similarity": 0.83,
    "avg_similarity": 0.71,
    "confidence_label": "High",
    "confidence_score": 0.78,
    "source_mix": { "standard": 2, "extension_bulletin": 3 },
    "is_knowledge_gap": false,
    "model_used": "groq:llama-3.3-70b-versatile",
    "pipeline": "text",
    "latency_ms": 1234
  },
  "followups": [ "...", "...", "..." ]
}
```

---

## 4. Vector store contents (today)

- **Backend:** Chroma 0.4.24, 1001 chunks, `BAAI/bge-large-en-v1.5` (1024-dim).
- **Sources:** `dairy-english.pdf`, `Farmers-Handbook-fifth-Edition-2016-final.pdf`,
  `kmdp_-_handbook_modular_cow_barn_design_for_smallholder_dairy_entrepreneurs_0_compressed.pdf`.
- **Pre-existing metadata:** `type` (text / table / image), `page`, `source_file`,
  `filename`, `keywords`, `raw_content`, `structured_data`, `image_content`, `technical_details`.
- **Added by [scripts/backfill_metadata.py](scripts/backfill_metadata.py):**
  `section` (A–H), `section_confidence`, `source_type`, `evidence_level`,
  `title`, `authors`, `year`, `doi_or_url`.

The pipeline tolerates missing v2 metadata: `citations.build_bundle`
defaults to `source_type='other'`, `evidence_level=3`, and falls back to
the filename for `title`. Citations still render — just less richly.

The `_retrieve` function in [utils.py](utils.py) uses the Chroma metadata
filter `{"section": {"$eq": module_id}}`. If filtering returns fewer than
`k` results (which it will until backfill is run), it tops up with
unfiltered results so the pipeline never starves.

---

## 5. Prompts catalogue

Module-specific system prompts live in
[modules/registry.py](modules/registry.py); they share a `_BASE_RULES`
suffix that enforces the citation-marker convention and Markdown
formatting.

Other prompts:

| Prompt | Location |
|---|---|
| Vision prompt (Pixtral) | [utils.py:_vision_pipeline](utils.py) — short, non-templated |
| Vision-refinement prompt (Mistral-Large) | same |
| Text RAG context prompt | [utils.py:_build_text_messages](utils.py) |
| Follow-up generation | [utils.py:generate_followup_questions](utils.py) |
| Translation EN↔HI | [api.py:_translate](api.py) — preserves `[n]` markers |
| Title summarisation | [api.py:summarize](api.py) |
| Paper summarisation | [api.py:summarize_paper](api.py) — uses `response_format=json_object` |
| Plain-language rewrite | [api.py:explain_simpler](api.py) |

The "everything in one place" prompt vs "per-module" split is
intentional: module prompts encode *behaviour* (vet referral, regulatory
citations, calculator hand-offs), while inline prompts encode *plumbing*
(translation, JSON output, summarisation).

---

## 6. Open work / known limitations

1. **Knowledge-base is grey literature only.** The §8 acceptance
   criterion of "≥80% of responses cite peer-reviewed or standard
   sources" can't be cleared until you add at least 10 such PDFs to
   `data/` and rerun [setup.py](setup.py). Code is ready; corpus isn't.
2. **Backfill not yet executed.** [scripts/backfill_metadata.py](scripts/backfill_metadata.py)
   is correct and tested in dry-run (limit=10) but failed to run on the
   developer's machine due to numpy/chromadb dependency drift. Run it
   in a clean venv to populate `section`, `source_type`, `evidence_level`,
   `title`, `authors`, `year`, `doi_or_url`.
3. **Embedding-router latency.** First call after a fresh start has to
   embed all 8 module-scope strings (~1.5 s on CPU). Cached on disk at
   `chroma_db/router_module_embeddings.npy` thereafter.
4. **Translation cache is in-memory.** Wipes on server restart. Move to
   SQLite if cost/latency matters.
5. **No streaming.** All LLM calls are synchronous from the React side.
   The existing typing animation is purely cosmetic.
6. **Three frontends still coexist.** [main.py](main.py) (Streamlit) and
   [frontend/](frontend/) (vanilla JS) were left in the repo but not
   upgraded. They still call the legacy `process_query()` shim — answers
   appear without the new module/citation pills.
