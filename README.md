# DairyBot — Eight dairy specialists, one scientific assistant

A retrieval-augmented chatbot for the **entire dairy supply chain**, built
around the eight functional modules of the IIT Kharagpur Agricultural & Food
Engineering curriculum. Every answer is **routed to a domain specialist**
(Herd & Welfare, Process Engineer, Quality & Food Safety, …),
**grounded in a curated corpus** with citations and a confidence badge,
and **gated by a hard-coded safety layer** that defers to a registered
veterinarian whenever an animal-health red flag is detected.

> **v2 redesign — see [CHANGELOG-redesign.md](CHANGELOG-redesign.md) and [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md).**

> ⚠️ DairyBot is a decision-support tool. It does **not** diagnose,
> prescribe, or replace clinical examination by a registered veterinarian.

---

## What's new (v2.1 — layered RAG redesign)

The original DairyBot was a single-purpose Q&A wrapper around a Chroma
vector DB. v2.1 turns it into a layered, modular pipeline:

| Layer | Module | Notes |
|---|---|---|
| Pre-processor | [safety.py](safety.py) | 27-pattern red-flag list + risk-tier classifier |
| Router | [router.py](router.py) | Keyword + embedding-similarity → module A–I |
| Modules | [modules/registry.py](modules/registry.py) | A–I, each with system prompt + keywords + calculators |
| **Hybrid retrieval** | [retrieval.py](retrieval.py) | **Dense (Chroma) + BM25 lexical, fused via RRF, then cross-encoder reranked** |
| Retrieval entry | [utils.py:_retrieve](utils.py) | Wraps `retrieval.hybrid_retrieve` with graceful fallback to dense-only |
| Citation layer | [citations.py](citations.py) | Knowledge-gap detection + confidence badge + numbered References |
| **External ingestion** | [scripts/ingest_external.py](scripts/ingest_external.py) | **Pulls Semantic Scholar / Europe PMC / Wikipedia abstracts into the corpus** |
| **External merge** | [scripts/merge_external.py](scripts/merge_external.py) | **Embeds ingested records into the existing Chroma collection** |
| **Live web agent (opt-in)** | [web_search.py](web_search.py) + Deep Research button | **Tavily-powered live search, allowlisted to authoritative dairy domains. Fires only when corpus is weak OR the user clicks the magnifier.** |
| Post-processor | [safety.py:apply_disclaimer](safety.py) | Injects vet banner / caution / informational footer |
| Tools | [calculators/](calculators/) | 6 callable calculators (see below) |
| API | [api.py](api.py) | `/chat` (with `deep_research` flag), `/modules`, `/calculators`, `/calculate`, `/explain_simpler`, `/summarize_paper`, … |
| UI | [frontend-react/](frontend-react/) | Animated landing, per-feature themed chat shell, references rail, Deep Research toggle |

### Retrieval architecture (v2.1)

```
USER QUERY
   │
   ▼
ROUTER ────► module A..I
   │
   ▼
HYBRID RETRIEVAL (parallel)
   ├── Dense  : Chroma vector similarity, module-filtered
   └── BM25   : lexical, exact-string recall (FSSAI clauses, D₇₂, …)
   │
   ▼
RRF FUSION ─► top 16 candidates
   │
   ▼
CROSS-ENCODER RERANKER (BAAI/bge-reranker-base) ─► top 6 chunks
   │
   ├── (optional) WEB AGENT
   │    forced ON when:
   │      • the user clicked the Deep Research button, OR
   │      • corpus max-similarity is too low to answer confidently
   │    allowlist: FSSAI / NDDB / NDRI / FAO / NCBI / journals.../*
   │
   ▼
LLM (Groq llama-3.3-70b OR Mistral pixtral+large)
   │
   ▼
CITATIONS + DISCLAIMER + PROVENANCE  ─►  UI
```

Tunables (all env-flag, no code change required):

- `LACTARA_BM25=0` — disable lexical retrieval
- `LACTARA_RERANK=0` — disable cross-encoder rerank
- `LACTARA_DENSE_K`, `LACTARA_BM25_K`, `LACTARA_RERANK_N` — fan-out sizes
- `TAVILY_API_KEY` — enables the live web agent (free tier: 1000 / mo)

For the full architecture see [ARCHITECTURE.md](ARCHITECTURE.md).

---

## The eight modules

| ID | Title | Scope |
|---|---|---|
| **A** | Farm & Animal Management | Breeds, housing, breeding, calf rearing, common diseases. Always defers to a vet. |
| **B** | Feed, Nutrition & Fodder | DMI, ration balancing (CP/TDN/ME), silage, minerals. |
| **C** | Milk Production & Hygiene | Parlour hygiene, teat care, SCC, clean-milk protocols. |
| **D** | Milk Collection, Cold Chain & Logistics | BMC, ≤4 °C, transit, contamination. |
| **E** | Dairy Processing & Engineering | Pasteurisation, homogenisation, separation, drying, CIP. |
| **F** | Quality Testing & Food Safety | Adulteration, MBRT, FSSAI/BIS/Codex, HACCP. |
| **G** | Packaging, Distribution & Retail | Aseptic vs flexible packs, shelf life, labelling. |
| **H** | Sustainability, Waste & By-products | Manure, biogas, whey, ETP, circular economy. |

Each module has its own system prompt and is filtered to its own slice of
the vector DB (via the `section` metadata field). The router picks one
automatically; the user can override via the sidebar.

---

## Calculators (Tools menu)

| ID | Module | What it does |
|---|---|---|
| `feed_ration` | B | NRC-2001 simplified DM/CP/ME targets + a starting ration. |
| `pasteurization_eq` | E | D-value / z-value math + log-reduction + LTLT/HTST/UHT comparison. |
| `scc_severity` | C | Maps SCC (cells/mL) to a mastitis severity band with vet referral. |
| `cold_chain_risk` | D | Microbial growth vs ambient temp × hours, with action band. |
| `adulteration_test_selector` | F | Symptom → confirmatory test (lactometer, MBRT, DMAB, etc.). |
| `cip_cycle` | E | 5-step CIP plan scaled by soil load + line size. |

---

## Quick start

### 1. Configure secrets

```bash
cp .env.example .env
# then edit .env and fill in your three keys
```

You need:
- `GOOGLE_API_KEY` — Gemini, used by the legacy ingestion script.
- `GROQ_API_KEY` — Llama-3.3-70b for text answers, Llama-3.1-8b for
  follow-ups + translation, Whisper for voice.
- `MISTRAL_API_KEY` — Pixtral for image analysis, Mistral-Large for
  vision-answer refinement.

> **The previous version had API keys hard-coded in `config.py`.** They
> have been moved to `.env` and `.gitignore`'d. **Rotate the keys now**
> if this repo was ever public.

### 2. Backend

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / macOS

pip install -r requirements.txt
uvicorn api:app --reload --port 8000
```

### 3. Frontend (React + Vite + Tailwind 4)

```bash
cd frontend-react
npm install
npm run dev   # opens http://localhost:5173
```

### 4. Tests

```bash
pip install pytest
pytest -q
```

All 59 unit tests should pass without any network calls or LLM credits.

### 5. Backfill knowledge-base metadata (optional but recommended)

The Chroma DB shipped in this repo predates the new metadata schema. Run
this once to add `section` (A–H), `source_type`, `evidence_level`, etc.:

```bash
python scripts/backfill_metadata.py --dry-run   # preview
python scripts/backfill_metadata.py             # commit
```

If `--dry-run` crashes with `np.float_ removed in NumPy 2.0` or similar,
you have a numpy/chromadb version mismatch — see "Troubleshooting" below.

---

## Architecture at a glance

```
                            ┌── safety.classify_risk ──┐
 user query ──► api/chat ──►├── router.route          │
                            ├── retrieve (Chroma,     │
                            │    filtered by module)  │
                            ├── citations.build_bundle │  knowledge-gap?
                            │   (sim, refs, conf)      │  ───► refuse
                            ├── LLM (Groq llama-3.3 OR │
                            │   Mistral pixtral+large) │
                            ├── append References      │
                            └── apply_disclaimer ──► answer + provenance
```

Provenance the API returns on every chat call:

```json
{
  "module_id": "E",
  "risk_tier": "informational",
  "citations": [{ "n": 1, "title": "...", "source_type": "standard", ... }],
  "provenance": {
    "routing_method": "keyword",
    "routing_confidence": 0.7,
    "model_used": "groq:llama-3.3-70b-versatile",
    "max_similarity": 0.83,
    "confidence_label": "High",
    "source_mix": {"standard": 2, "extension_bulletin": 1},
    "latency_ms": 1234
  }
}
```

The React app renders all of this in the right-hand "Provenance & Tools"
panel.

---

## API surface

| Method | Path | Purpose |
|---|---|---|
| GET  | `/`               | Liveness |
| GET  | `/health`         | Vectorstore + LLM readiness |
| GET  | `/modules`        | A–H definitions for the sidebar |
| GET  | `/calculators`    | Calculator definitions (auto-built forms) |
| POST | `/calculate`      | Run a calculator (`{calculator_id, payload}`) |
| POST | `/chat`           | Main RAG endpoint (returns provenance bundle) |
| POST | `/explain_simpler`| Plain-language rewrite (optional Hindi) |
| POST | `/summarize_paper`| Upload a PDF, get a JSON summary + assigned module |
| POST | `/summarize`      | Short conversation title |
| POST | `/transcribe`     | Voice → text (Groq Whisper) |

---

## Acceptance criteria checklist

- [x] `ARCHITECTURE.md` describes the new system.
- [x] All 8 modules reachable, each with its own system prompt and
      retrieval filter.
- [x] Modules A and C default to `caution` tier — animal-health answers
      always carry the vet disclaimer.
- [x] Red-flag queries trigger the urgent banner before any educational
      content (see [safety.py](safety.py)).
- [ ] ≥80% of responses to a 20-question test set include ≥1 valid
      citation from `peer_reviewed` or `standard` sources.
      *(Pending — current corpus is grey literature only. Run the backfill
      and add at least 10 peer-reviewed PDFs to clear this bar.)*
- [x] Knowledge-gap detection fires on out-of-scope questions
      (see [citations.py](citations.py)).
- [x] At least 5 unique features beyond plain Q&A:
  1. Citation-first responses with numbered References block.
  2. Confidence indicator (High / Medium / Low) from sim × source quality.
  3. Six calculator tools.
  4. "Explain like I'm a farmer" rewrite (`/explain_simpler`).
  5. Scientific paper summariser (`/summarize_paper`).
  6. Provenance panel (module, model, sim score, source mix, latency).
- [x] `tests/` — 59 tests across router, red-flag detector, citation
      renderer, calculators, modules.
- [x] README updated.

---

## Troubleshooting

**`np.float_ was removed in NumPy 2.0`** — Chroma 0.4.24 is incompatible
with NumPy 2. Use a fresh venv:

```bash
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
```

If you can't use a venv, force-pin: `pip install "numpy==1.26.4"`.

**`ImportError: cannot import name '_create_exp_backoff_generator'`** —
your installed `opentelemetry-exporter-otlp-proto-grpc` and
`-common` versions don't match. Pin both to the same version:

```bash
pip install "opentelemetry-exporter-otlp-proto-common==1.28.2"
```

**`PostCSS plugin tailwindcss not found`** — a stray
`postcss.config.js` in your home directory is being picked up. The
project ships its own `frontend-react/postcss.config.js` to override
this. Delete the home-directory one if Vite still complains.

**Empty `data/` directory** — the source PDFs were not committed. The
Chroma DB at `chroma_db/` is prebuilt with 1001 chunks from three
extension publications and is fully usable. Drop new PDFs into `data/`
and re-run [setup.py](setup.py) to extend the knowledge base.

---

## Contributing

- The pipeline's single chokepoint is
  [`utils.process_query_v2`](utils.py) — add new behaviour there.
- New calculators go in [calculators/](calculators/) plus an entry in
  [calculators/registry.py](calculators/registry.py).
- New modules go in [modules/registry.py](modules/registry.py); be sure
  to add at least 5 keywords for the cheap router fallback.
- Tests are in [tests/](tests/). Please add a test for any change in
  [safety.py](safety.py), [router.py](router.py), or
  [citations.py](citations.py).

---

## Credits

Built for the IIT Kharagpur Agricultural & Food Engineering department
B.Tech project. Powered by Groq, Mistral, and the open Chroma vector DB.
