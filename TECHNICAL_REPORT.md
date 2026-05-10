# Lactara — Dairy Supply Chain Assistant
## Technical Architecture Report

**Project:** Lactara (DairyBot v2.1)
**Stack:** FastAPI · LangChain · ChromaDB · Groq · Mistral · React 19 · Vite
**Author:** Divyesh V Jawkhede, IIT Kharagpur (Agricultural & Food Engineering)

---

## 1. System Overview

Lactara is a domain-specialised Retrieval-Augmented Generation (RAG) chatbot built for the dairy supply chain. It answers technical queries from farmers, veterinarians, dairy plant operators, and researchers across nine subject-matter domains — from herd welfare and milking hygiene to cold-chain logistics and packaging compliance.

Unlike a generic LLM wrapper, Lactara enforces strict domain boundaries. Every query is routed to one of nine specialist modules (A–I), each with its own system prompt, retrieval filter, and safety tier. The knowledge base consists of 1,001 pre-chunked corpus documents from extension publications and research papers, augmented at query time by live web search via the Tavily API.

### Key design goals
- **Accuracy over recall:** a knowledge-gap threshold refuses answers rather than hallucinating when corpus similarity is too low.
- **Provenance transparency:** every response carries a citation bundle, confidence label, routing metadata, and source mix — surfaced in the UI's References panel.
- **Safety-first:** a three-tier risk classifier (informational → advisory → vet-urgent) appends calibrated disclaimers and can override module routing when red-flag patterns are detected.
- **Offline-capable:** the pre-built ChromaDB vector store means the bot answers corpus questions without any internet access; web search is an optional enhancement.

---

## 2. Architecture Diagram (Text)

```
User (Browser at localhost:5173)
        │
        │  POST /chat  {query, module_pin, image, history, deep_research}
        ▼
┌─────────────────────────────────────────────────────────┐
│                    FastAPI  (api.py)                     │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐  │
│  │ /chat    │  │/calculate│  │/summarize│  │/health │  │
│  └────┬─────┘  └──────────┘  └──────────┘  └────────┘  │
│       │                                                  │
│       ▼                                                  │
│  process_query_v2()   ◄──────────────── utils.py        │
│       │                                                  │
│  ┌────┴──────────────────────────────────────────────┐  │
│  │                RAG Pipeline                        │  │
│  │  1. Chitchat detector   → instant reply           │  │
│  │  2. Safety classifier   → risk tier A/B/C         │  │
│  │  3. Router (embedding + BM25 keyword)             │  │
│  │  4. Followup rewriter   → self-contained query    │  │
│  │  5. Hybrid retrieval    → dense + BM25 + rerank   │  │
│  │  6. Web search (opt.)   → Tavily live results     │  │
│  │  7. Context builder     → numbered [n] blocks     │  │
│  │  8. LLM call (Groq)     → llama-3.3-70b           │  │
│  │  9. Post-process        → scrub, bracket, trim    │  │
│  │ 10. Safety disclaimer   → appended footer         │  │
│  └───────────────────────────────────────────────────┘  │
│       │                                                  │
│       ▼                                                  │
│  {answer, citations, provenance, risk_tier, images}      │
└─────────────────────────────────────────────────────────┘
        │
        ▼
React SPA  (App.jsx → ChatWindow → MessageBubble → ReferencesPanel)
```

---

## 3. Query-to-Response Pipeline — Step by Step

This section traces exactly what happens from the moment a user presses Enter to when the answer appears on screen.

### Step 1 — HTTP Request

The React frontend sends a `POST /chat` JSON payload containing:
- `query` — the user's text (and optionally a base64 image)
- `module` — null if auto-routing, or a letter A–I if the user pinned a specialist
- `history` — last N turns for follow-up context
- `experiment_mode` — "precise" or "creative"
- `force_web_search` — boolean from the Deep Research toggle

`api.py` validates the body with Pydantic, then calls `process_query_v2()` in `utils.py`.

### Step 2 — Chitchat Short-Circuit

Before any ML work, `is_chitchat()` checks the query against a compiled regex covering greetings, acknowledgements, and meta-questions ("what can you do?"). Matches take the fast path: a tiny Groq `llama-3.1-8b-instant` call returns a 1–3 sentence conversational reply with no citations, no disclaimer, and ~200ms latency. This avoids burning tokens or retrieval budget on "hi" or "thanks".

### Step 3 — Safety Classification (`safety.py`)

`classify_risk()` scans the query for red-flag patterns — terms like "blood in milk", "animal in distress", "abortion in cattle" — using compiled regex rules. It returns a `RiskAssessment` with one of three tiers:

| Tier | Meaning | Disclaimer appended |
|------|---------|---------------------|
| `informational` | Educational question | Standard educational footer |
| `advisory` | Actionable guidance (dosing, testing) | "Verify with an agronomist" |
| `vet_urgent` | Animal health emergency | Bold "Contact a veterinarian immediately" |

The tier is stored and used at the end of the pipeline to wrap the answer, but it can also override module routing (e.g. a herd-welfare emergency query that the router placed in Module C — Processing — gets upgraded).

### Step 4 — Module Routing (`router.py`)

The router maps the query to one of 9 specialist modules using a two-stage approach:

**Stage 1 — Embedding similarity:** the query is embedded with `BAAI/bge-large-en-v1.5` (1024-dim) and compared against 9 pre-computed module scope embeddings cached in `router_module_embeddings_v2.npy`. The module with highest cosine similarity becomes the primary candidate.

**Stage 2 — Keyword fallback:** if the top embedding score is below a confidence threshold (0.40), a keyword overlap check against each module's `keywords` list provides a deterministic override. This prevents a genuinely domain-specific query (e.g. one that uses the exact term "somatic cell count") from being mis-routed just because the embedding drifts toward a tangentially similar module.

The router returns a `RoutingDecision` carrying `module_id`, `confidence`, `method` (embedding / keyword / manual), and a `runner_up_module`. If the user manually pinned a specialist, `method` = "manual" and routing is skipped entirely.

### Step 5 — Follow-up Rewrite

Short follow-up queries ("explain more", "what about that", "in detail") are resolved against the chat history before retrieval. `_rewrite_followup_for_retrieval()` sends the last two conversation turns plus the new query to `llama-3.1-8b-instant` with a strict rewrite prompt: *"output only a self-contained search query under 25 words."* The rewritten query is used exclusively for retrieval — the original query is still passed to the LLM for answer generation, preserving the user's exact phrasing.

### Step 6 — Hybrid Retrieval (`retrieval.py`)

Retrieval runs three layers fused by Reciprocal Rank Fusion (RRF):

**Layer 1 — Dense (Chroma vector search):** similarity search over 1,001 ChromaDB chunks using bge-large embeddings, filtered by `section = module_id` metadata so only the specialist's knowledge subset is searched. A top-up pass removes the filter if fewer than `k` results are returned.

**Layer 2 — BM25 (lexical):** a lazy-built BM25 index over the same corpus allows exact-string retrieval (FSSAI clause numbers, breed names, D-values). BM25 excels where embeddings drift (rare terms, abbreviations, numbers).

**Layer 3 — Cross-encoder reranking:** the fused candidate set is reranked by a cross-encoder model that scores each (query, chunk) pair jointly for relevance. This corrects bi-encoder embedding drift where two documents score similarly in vector space but differ drastically in actual semantic fit.

**Citation top-up:** after the primary retrieval, the pipeline checks whether any result has a real URL. If all results are corpus-only (local PDFs), a secondary dense search retrieves URL-bearing chunks (Europe PMC, DOI, Wikipedia) so the References panel always has citable, publicly verifiable links.

### Step 7 — Web Search Augmentation (`web_search.py`)

If `should_search_web()` returns True — triggered when corpus `max_similarity < 0.55` OR the user activated Deep Research — a Tavily search is run against an allowlist of authoritative dairy domains (FSSAI, NDDB, ICAR, FAO, NCBI, PubMed). Results are formatted as `Citation` objects with `origin = "web"` and prepended to the bundle so they appear prominently in the References panel.

Deep Research mode uses Tavily's "advanced" depth (more results, better curated), increases `max_tokens` to 4096, and switches `experiment_mode` to `"deep_research"` — instructing the LLM to produce an 8–14 paragraph structured response with tables, sections, and a "Further reading" block.

### Step 8 — Context Assembly and LLM Prompt

`_build_text_messages()` assembles the final messages list for the LLM:

1. **Chunk filtering:** corpus chunks below similarity 0.55 are dropped. The remaining chunks are then term-overlap filtered — if the query's content words (4+ char, non-stopword) appear in zero chunks, all corpus context is suppressed and the LLM is instructed to answer from general dairy training.

2. **Context block:** numbered `[n]` references are assembled — corpus chunks first (extension publications), then web results (government/journal sources). The numbering is sequential and guaranteed consistent between what the LLM sees and what the UI renders.

3. **System prompt:** the selected module's `system_prompt` (defining its domain, tone, and citation rules) is prepended, followed by a mode suffix (precise / creative / deep_research). `bot_self.py` appends meta-knowledge addons when the user asks about the bot itself.

4. **Routing preamble:** when auto-routed (not manually pinned), the LLM is instructed to open with exactly one friendly sentence: `"> This looks like a [Module Title] question — routed to the [display_name]. Here's a detailed answer:"` This makes routing transparent to the user.

### Step 9 — LLM Generation (Groq)

The assembled messages are sent to `groq:llama-3.3-70b-versatile` via the Groq SDK. If this fails (rate limit, transient error), the pipeline falls back to `groq:llama-3.1-8b-instant`. If both fail, a clean apology string is returned — raw chunks are never dumped to the user.

### Step 10 — Post-Processing

The raw LLM output passes through three cleanup stages:

1. **`scrub_meta_citation_chatter()`** — strips phrases the LLM adds despite prompt rules: "according to [1]", "from the context [1]", "as shown in Figure 2 in [3]", standalone figure references.

2. **`strip_llm_disclaimer()`** — removes any self-written closing disclaimer the LLM appended so the system-added footer doesn't duplicate.

3. **`_force_bracket_citations()`** — wraps bare citation numbers (e.g. "in context 1, 2 and 3") in brackets so the frontend's citation-chip renderer can parse them.

Unused citations (numbers not referenced in the final answer text) are pruned from `bundle.citations` so the Sources panel only shows what the answer actually cited.

### Step 11 — Safety Disclaimer

`safety_mod.apply_disclaimer()` appends the appropriate footer to the cleaned answer based on the risk tier. For `vet_urgent` queries, a bold emergency block is prepended at the top.

### Step 12 — Response Payload

`api.py` returns:

```json
{
  "answer": "<markdown with inline [n] citations>",
  "module_id": "B",
  "risk_tier": "advisory",
  "citations": [{"n":1, "title":"...", "url":"...", "source_type":"journal", ...}],
  "images": [],
  "provenance": {
    "routing_method": "embedding",
    "routing_confidence": 0.847,
    "max_similarity": 0.712,
    "confidence_label": "High",
    "web_search_used": false,
    "latency_ms": 2340
  }
}
```

---

## 4. Vision Pipeline

When a base64 image is attached, `process_query_v2()` branches to `_vision_pipeline()` in `utils.py`, which delegates to `vision.py`:

**Step 1 — Visual Draft (Pixtral-12b):** the image and user query are sent to `mistral-pixtral-12b-2409`, a multimodal model that can describe veterinary symptoms, teat morphology, milk colour anomalies, equipment conditions, and packaging defects. The module's `vision_focus` field customises what the model pays attention to (e.g. Module A focuses on "coat condition, body score, eye clarity, lameness signs").

**Step 2 — Quality Check:** if the image is too dark, blurry, or too small (<50×50px), a `quality_warning` is set and Step 3 is skipped.

**Step 3 — RAG Refinement (Mistral-Large):** the visual draft is combined with 3 corpus chunks retrieved for the user query. Mistral-Large produces a refined, cited answer grounding the visual observations in published extension guidance.

The safety layer re-runs on the visual output — a photo of a cow with visible blood triggers `vet_urgent` even if the original text query was mild.

---

## 5. Calculator System

Six calculators are exposed at `POST /calculate`. Each is a pure Python function registered in `calculators/registry.py`:

| ID | Calculator | Key output |
|----|-----------|------------|
| `feed_ration` | NRC-2001 ration balancer | Daily DM, CP, NE-L requirements vs supply |
| `pasteurization_eq` | D-value log-reduction | Equivalent hold time at target temperature |
| `scc_severity` | Somatic cell count classifier | Mastitis severity band + recommended action |
| `cold_chain_risk` | Microbial growth model | Time-at-temperature risk score |
| `adulteration_test_selector` | Symptom → test lookup | Recommended adulterant detection tests |
| `cip_cycle` | CIP cleaning planner | 5-step CIP sequence with concentrations and times |

The React `CalculatorRunner.jsx` renders a dynamic form for each calculator's input schema, sends the payload to `/calculate`, and renders the structured result inline in the chat UI.

---

## 6. Frontend Architecture

The React 19 + Vite + Tailwind 4 SPA communicates with the backend exclusively via the REST API.

**State management (App.jsx):** chat sessions, pinned specialist, language (EN/हिं), theme (light/dark), references panel visibility, and calculator modal state are held in `useState`. Sessions are persisted to `localStorage` so conversations survive page refresh.

**ChatWindow + MessageBubble:** each assistant message renders inline `[n]` citation markers as interactive chips. Clicking a chip highlights the corresponding entry in the collapsible Sources panel and opens the References side-rail. A typewriter animation renders the answer token-by-token for perceived responsiveness.

**Sidebar:** lists the 9 specialist modules with icons, accent colours, and one-liner descriptions. The user can "pin" a specialist to lock all subsequent queries to that domain. The session history list allows switching between conversations.

**Language toggle:** Hindi mode sends `language: "hindi"` to `/chat`; follow-up suggestions and the chitchat system prompt switch to Hindi automatically. Full-answer translation is available via `/explain_simpler` (uses Groq for translation).

**Deep Research toggle:** sets `force_web_search: true` in the next `/chat` call, triggering Tavily advanced search + deep_research LLM mode with the longer, ChatGPT-style structured response.

---

## 7. Knowledge Base

The vector store is a ChromaDB SQLite collection (`chroma_db/chroma.sqlite3`) with 1,001 document chunks embedded with `BAAI/bge-large-en-v1.5` (1024-dimensional dense vectors).

**Metadata schema per chunk:**
- `section` — module letter A–I (used for filtered retrieval)
- `source_type` — "extension", "journal", "government", "wiki"
- `evidence_level` — "high", "medium", "low" (backfilled by `scripts/backfill_metadata.py`)
- `doi_or_url` — public link if available
- `source_file` — original PDF filename

**Ingestion pipeline:** `scripts/ingest_external.py` pulls from Semantic Scholar, PubMed Central, and Wikipedia for a given topic query. `scripts/merge_external.py` embeds and inserts the results into the live collection. `scripts/rebuild_chroma.py` is a full reset: wipes the collection and re-embeds from stored JSON.

---

## 8. Deployment

| Component | Command | Port |
|-----------|---------|------|
| Backend (FastAPI + Uvicorn) | `run-backend.bat` | 8000 |
| Frontend (Vite dev server) | `run-frontend.bat` | 5173 |
| One-click launch | `start-dairybot.bat` | both |

`start-dairybot.bat` polls `GET /health` every 1.5 seconds until the backend reports `{"status": "ready"}` (which requires the embedding model to load into RAM, ~30 seconds on first boot), then launches the frontend. This prevents the "Failed to fetch" race condition that occurred in v1.

**Health check (`GET /health`):** loads a test query through the full retrieval stack. Returns `{"status": "ready"}` only when the vector store and both LLM clients (Groq + Mistral) are confirmed reachable.

---

*End of Technical Report — Lactara v2.1*
