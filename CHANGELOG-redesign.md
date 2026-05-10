# DairyBot v2 Redesign — Changelog

A single pass of the v2 spec. Six commits' worth of work batched here.

## What's new (user-visible)

- **Eight named specialists.** Module A is now "Herd & Welfare Advisor",
  E is "Dairy Process Engineer", etc. Each has its own accent color,
  Material-Symbol icon, and a per-specialist `vision_focus` paragraph
  used by the image pipeline.
- **New landing page** with 12 sections, in this order:
  1. Sticky nav with brand mark + section anchors + "Open Assistant" CTA.
  2. Hero — *"Eight dairy specialists. One scientific assistant."* with
     a floating chat-preview card.
  3. **Why this isn't a generic chatbot** — three pillars (curated corpus
     · 8 specialist modes · engineered safety) plus an expandable
     "Under the hood" pipeline diagram.
  4. **Choose your specialist** — 8 + 1 tiles (8 specialists + an
     auto-route tile). Click → navigates to `/chat?specialist=X` with
     the specialist already pinned.
  5. Multimodal showcase (text · image · voice).
  6. **How it works** — `InteractiveFlowDiagram` lifted from v1.
  7. Six feature highlights.
  8. Live mini-chat preview card.
  9. Research & credibility — source-mix bar chart fed by `/stats`.
 10. Safety statement (red-flag-themed band).
 11. About — team + tech stack badges.
 12. Footer.
- **URL-driven routing** via `react-router-dom`. Deep-links like
  `/chat?specialist=E` work; the bot's specialist switcher reflects the
  URL both ways.
- **Specialist switcher in the chat header** — click to change current
  specialist, mid-conversation. Shows an inline system note: *"Switched
  to <name>. Previous context preserved; retrieval now scoped to <stage>."*
- **Per-specialist visual tinting** — each bot bubble gets a 2 px
  specialist-tinted left border + a tinted avatar. The Module pill
  above bot answers shows the warm display name (not "Module A").
- **Vision pipeline now per-specialist.** Pixtral receives the
  matching specialist's `vision_focus` paragraph instead of one
  generic prompt. Vision output is also re-classified by the safety
  layer — if the model describes blood / lameness / etc., the urgent
  banner fires even if the user query was innocent.
- **Honest "Research" section.** The bar chart pulls live counts from
  the vector DB. Today: 858 extension-bulletin chunks + 143 textbook
  chunks (all evidence-level 3). The copy explicitly invites adding
  peer-reviewed PDFs via the in-app `/summarize_paper` uploader.

## Backend

| File | Change |
|---|---|
| [modules/registry.py](modules/registry.py) | Added `display_name`, `accent`, `vision_focus` to every module. `module_choices()` exposes them. |
| [vision.py](vision.py) | **New.** Per-specialist vision prompt assembly + image normalisation (1600 px long-edge, EXIF strip, JPEG 88-quality with 2 MB cap) + quality-check fallback ("upload a bigger photo"). |
| [utils.py](utils.py) | `_vision_pipeline` now delegates to `vision.describe_image` + `vision.refine_with_context`. Vision output is re-fed to `safety.classify_risk` so vision-detected red-flags also escalate. |
| [api.py](api.py) | New `GET /stats` endpoint — total chunks, unique documents, by-section, by-source-type, by-evidence-level, modules-count, calculators-count. Used by the new landing page. |

## Frontend

| File | Change |
|---|---|
| [frontend-react/index.html](frontend-react/index.html) | Now loads Fraunces (variable, opsz 9–144) + JetBrains Mono in addition to Inter. Favicon wired to `/favicon.svg` (was `vite.svg`). `data-theme="light"` set by default; `main.jsx` flips to `dark` before paint based on saved preference / OS. |
| [frontend-react/src/index.css](frontend-react/src/index.css) | New `@theme {…}` block with CSS-variable design tokens (brand / accent / ink / surface / border / 8 specialist colors / typography / shadows). Dark theme overrides via `[data-theme="dark"]`. New `.btn-v2` system (primary / accent / secondary / ghost / icon / destructive / pill, 3 sizes, 200 ms transitions, focus ring, shimmer micro-interaction). New `.surface`, `.spec-A`–`.spec-H`, `.reveal` helpers. **Legacy `html.dark` shim preserved** so un-migrated components keep working. |
| [frontend-react/src/main.jsx](frontend-react/src/main.jsx) | Wraps `<App />` in `<BrowserRouter>`. Sets `data-theme` before paint to avoid flash. |
| [frontend-react/src/App.jsx](frontend-react/src/App.jsx) | `view` state replaced by `useLocation()` + `useSearchParams()`. `pinnedModule` syncs both ways with `?specialist=X`. Theme effect now sets both `data-theme` attr and the legacy `dark` class. New `<SpecialistSwitcher>` popover in the chat header. Fetches `/stats` alongside `/modules` and `/calculators`. |
| [frontend-react/src/components/LandingPage.jsx](frontend-react/src/components/LandingPage.jsx) | **Full rewrite** — 12 sections per spec §4.5, design tokens, `IntersectionObserver`-driven `.reveal` fade-up, dynamic counts from `/stats`. Reuses existing PNGs in the multimodal showcase, lifts `InteractiveFlowDiagram` for the "How it works" section. |
| [frontend-react/src/components/Sidebar.jsx](frontend-react/src/components/Sidebar.jsx) | Module list now shows `display_name` and tints with each specialist's `accent`. |
| [frontend-react/src/components/MessageBubble.jsx](frontend-react/src/components/MessageBubble.jsx) | Bot bubbles get a 2 px `specialist.accent` left border + tinted avatar. Module pill renders `display_name` ("Herd & Welfare Advisor") instead of "Module A". |
| [frontend-react/src/components/ChatWindow.jsx](frontend-react/src/components/ChatWindow.jsx) | Enriches each bot message with the matching specialist before passing to MessageBubble. |
| [frontend-react/src/components/SmartTools.jsx](frontend-react/src/components/SmartTools.jsx) | Provenance panel "Module" block renamed "Specialist", icon + label tinted with specialist accent. |
| [frontend-react/package.json](frontend-react/package.json) | Added `react-router-dom@6.28.0`. |

## Docs

- [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) — colors, typography, button system, motion, accessibility floor, with rationale for each choice.
- [ASSETS_INVENTORY.md](ASSETS_INVENTORY.md) — every image, SVG, font, external dep, and reusable React widget. Marks unreferenced files as candidates for cleanup.
- [ARCHITECTURE.md](ARCHITECTURE.md) — already at v2.1; v2 redesign reflected by the new modules/registry + vision.py entries.

## Tests + verification

- `pytest -q` — **59 / 59 passing** in the `.venv` (no test changes needed).
- `npm run build` — clean. Final bundle: **361 KB JS** (gzip 110 KB) + **55 KB CSS** (gzip 11 KB).
- End-to-end smoke test in dev:
  - `GET /health` → `{vectorstore: ready, llm: ready, groq: ready}`
  - `GET /stats` → 1001 chunks · 3 documents · 8 modules · 6 calculators · `by_section` populated A–H · `by_source_type` `{textbook: 143, extension_bulletin: 858}`
  - `GET /modules` → first entry shows `display_name: "Herd & Welfare Advisor"`, `accent: "#2C8E78"`, `vision_focus` populated
  - `POST /chat` with `manual_module=C` → routed to **Module C**, `routing_method=manual`, 5 citations, Medium confidence

## What was deferred (per user direction "do as u want")

These were called out in the §0 questions and explicitly punted to v1.1
to keep v1 shippable:

- **Streaming responses** (SSE on FastAPI + EventSource on React). Existing
  200 ms typing indicator stays.
- **SVG image-annotation overlays** on vision output (Pixtral doesn't
  return structured bounding boxes natively).
- **Mobile drawer** for the right rail. Desktop layout works on mobile
  but rail collapses; no swipe-in drawer yet.
- **Compare-models** mode (Groq vs Mistral side-by-side).
- **`/docs/screenshots/` pack** (would require running the dev server
  with a screenshotter — out of scope for a backend task).
- **Keyboard shortcuts** (`/`, `Ctrl+K`, `Ctrl+Enter`, `Esc`).

## Things you should do before the demo

1. **Start the backend at least once before opening the landing page** —
   the landing page reads `/stats` for the live counts. Without the
   backend, those numbers show as "—".
2. **Optional**: drop peer-reviewed PDFs into `data/`, re-run
   `python setup.py`, then `python scripts/backfill_metadata.py`. The
   "Research & credibility" bar chart will then show
   peer-reviewed / standard slices instead of just extension + textbook.
3. **Optional**: commit `chroma_db_legacy/` deletion when you're
   confident the rebuilt DB is good.
