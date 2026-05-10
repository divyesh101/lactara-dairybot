# Assets Inventory

Every visual asset, font, icon system, and reusable React widget already in
the repo. Per the redesign brief: **reuse these. Do not delete or hide
anything without justifying it in a commit message.**

Inventoried 2026-05-02, just before the v2 landing-page redesign.

---

## 1. Raster images

All under `frontend-react/public/` unless noted. Most are 1024×1024 PNGs
generated as concept art (likely Midjourney / SDXL — characteristic
square aspect, glossy lighting). Sizes are large; consider WebP
conversion during the redesign.

| Path | Dim | Size | Currently used by | Notes |
|---|---|---|---|---|
| `public/assets/hero.png` | 1024×1024 | 1084 KB | `LandingPage.jsx` hero rotator + screenshot card | Cow + farm composition. Largest file in the repo. |
| `public/assets/analytics.png` | 1024×1024 | 723 KB | hero rotator, "AI-Powered Insights" feature row, screenshot card | Dashboard / chart imagery. |
| `public/assets/disease.png` | 1024×1024 | 799 KB | hero rotator, "Visual Health Diagnosis" feature row, screenshot card | Cow close-up. |
| `public/assets/growth.png` | 1024×1024 | 695 KB | hero rotator, "Efficiency Visualization" feature row, screenshot card | Growth-curve / barn imagery. |
| `public/hero.png` | 1024×1024 | 568 KB | **Unreferenced** | Duplicate of `assets/hero.png` at the bucket root. Candidate for deletion. |
| `public/images/landing/1.png` | 1024×1024 | 1016 KB | **Unreferenced in components** | Likely staged for a section that was never built. |
| `public/images/landing/2.png` | 1024×1024 | 568 KB | **Unreferenced** | Same — staged. |
| `public/images/landing/3.png` | 1024×1024 | 845 KB | **Unreferenced** | Same — staged. |
| `public/images/landing/farm2.jpg` | 2000×1328 | 270 KB | **Unreferenced** | Real photograph (3:2 aspect, smaller bytes for higher resolution). The only non-AI image — best candidate for the new hero. |
| `src/assets/hero.png` | 343×361 | 12 KB | **Unreferenced** | Tiny thumbnail; appears to be an early draft. Candidate for deletion. |
| `frontend/bg.png` | 1024×1024 | 845 KB | Vanilla-JS legacy frontend (`frontend/style.css` background) | Only used by the deprecated `frontend/` UI. |

**Total disk usage:** ~7.5 MB of imagery. About 4 MB of that is unused.

---

## 2. Vector / SVG

| Path | Size | Used | Notes |
|---|---|---|---|
| `public/favicon.svg` | 9.5 KB | Should be the site favicon, but `index.html` references `/vite.svg` instead | Custom DairyBot mark; **wire it up** during redesign. |
| `public/icons.svg` | 5.0 KB | **Unreferenced** | A sprite sheet — worth opening before the redesign in case there are pre-built icons we should reuse. |
| `src/assets/react.svg` | 4.1 KB | **Unreferenced** | Vite scaffolding leftover. Safe to delete. |
| `src/assets/vite.svg` | 8.7 KB | Referenced in `index.html` as the favicon | Vite scaffolding leftover; replace with `favicon.svg`. |

---

## 3. External (CDN) assets

Loaded from URLs at runtime — listed so the redesign respects them.

| Asset | Source | Used by |
|---|---|---|
| **Material Symbols Outlined** | `fonts.googleapis.com` | Every component — `<span class="material-symbols-outlined">…</span>` is used in 50+ places across LandingPage, Sidebar, MessageBubble, InputBar, SmartTools. Stays. |
| **Inter font** (300/400/500/600/700) | `fonts.googleapis.com` | Body text everywhere. Stays. |
| **IIT Kharagpur logo** | `upload.wikimedia.org/.../IIT_Kharagpur_Logo.svg` | Landing page header + footer | External dep — should be vendored locally during redesign for offline use. |

The redesign brief asks for **Fraunces** (headings) and **JetBrains Mono**
(code/data) on top of the existing **Inter**. Both are available on
Google Fonts; one extra `<link>` tag in `index.html` is enough.

---

## 4. React component inventory

All under `frontend-react/src/components/`. These are the **widgets we
reuse rather than rewrite**.

| File | Purpose | Reusable as-is? |
|---|---|---|
| `LandingPage.jsx` | Full landing page (current). 359 lines. Hero with rotating bg, team section, 3 feature rows, screenshot carousel, CTA, footer. | **Replaced** by the v2 redesign — but the **structure** (hero → features → screenshots → CTA → footer) is a usable scaffold; copy section-by-section. |
| `InteractiveFlowDiagram.jsx` | Pre-built "How it works" pipeline diagram with 6 stages (Input → Translation → RAG → Vision → LLM → Output). Exactly matches the spec's §1 "Under the hood" panel. | **Reuse directly.** Lift it into the new landing page under "Why this isn't a generic chatbot". |
| `Sidebar.jsx` | Left rail: modules (8 A–H buttons with icons + pin-to-current), saved-messages, chat history, dark/light toggle. ~165 lines. | **Reuse**, but recolor and rename "Module A" → "Herd & Welfare Advisor" labels. |
| `ChatWindow.jsx` | Middle column: scroll container + per-message rendering + suggestions on empty + bottom anchor. ~140 lines. | **Reuse.** Add specialist tag above each bot bubble (data already on `message.module_id`). |
| `MessageBubble.jsx` | Single message: markdown rendering, streaming type-on animation, TTS via `SpeechSynthesis`, save / copy / regenerate / "explain simpler" actions, follow-up chips, system-info pill, module + risk pills. ~300 lines. | **Reuse.** TTS is already done. Just add a 2 px specialist-tinted left border per the spec. |
| `InputBar.jsx` | Composer: textarea (auto-resize), 📎 image (file + drag-drop + paste), 🎤 voice (Web Speech `webkitSpeechRecognition`), Send. Image compressed to 1200 px max. ~310 lines. | **Reuse.** Already meets the §3.3 multimodal-composer spec. Bump the resize cap to 1600 px and strip EXIF (§3.1) — small change. |
| `SmartTools.jsx` | Right rail: Provenance + References + source-mix + Confidence + Risk pills + Calculators (auto-generated forms from `/calculators`). ~200 lines. | **Reuse.** Recolor only. |
| `ErrorBoundary.jsx` | React error wrapper. | **Reuse as-is.** |

Structurally the bot UI **already matches** the spec's three-column ask
(Sidebar + ChatWindow + SmartTools). The redesign is mostly:
recoloring + per-specialist branding + a new landing page + per-specialist
vision prompts + (optionally) streaming.

---

## 5. Styling system

Confirmed: **Tailwind CSS 4** via the `@tailwindcss/vite` plugin (see
[frontend-react/vite.config.js](frontend-react/vite.config.js)). No
PostCSS plugins — there's a deliberately empty `postcss.config.js` to
override a stray one in the user's home directory.

Component styles are 100 % Tailwind utility classes inline (no CSS
modules, no styled-components, no SCSS, no Emotion). A small amount of
custom CSS lives in `src/index.css` and `src/App.css` for animations
(`animate-fade-in`, `animate-fade-in-up`, `waveform-bar`, scrollbar
overrides, `markdown-body`).

Per the spec's §5 "What NOT to do" — staying in Tailwind. The redesign
will introduce CSS custom properties (`--brand-primary`, `--accent`,
etc.) in `src/index.css` and reference them from Tailwind via the
`tailwind.config.js` `theme.extend.colors` map plus `arbitrary
values`. This is the standard pattern for theming Tailwind 4 with
runtime-switchable tokens.

Existing palette to be replaced:
- `#0F1110` (page bg, dark) · `#1A1F1C` (cards, dark) · `#222826` (borders)
- `#7FB77E` (brand green, mid) · `#4b7a4a` (brand green, deep) · `#F4EAD5` (cream ink)
- `#9ab0a6` (muted text)
- White / gray-50/100/200/500/600/700/800 for light mode

Spec's new palette (§4.1):
- `#FAFAF7` / `#FFFFFF` / `#F2F4F0` page surfaces
- `#0F4C3A` deep forest green primary · `#E8B14A` honey accent
- `#0F1F1A` ink + `#4A5854` secondary + `#8A938F` muted
- Dark mode `#0F1410` / `#161C18` / `#4FA88A` / `#F0C36A`

---

## 6. Backend assets relevant to the UI

These aren't visual assets but the **redesign will consume them**:

- `GET /modules` — eight `{id, title, icon, one_liner, calculators}` objects. The `icon` field already maps to a Material Symbols name per module (`pets`, `grass`, `water_drop`, `ac_unit`, `precision_manufacturing`, `science`, `inventory_2`, `eco`).
- `GET /calculators` — six calculator schemas with auto-form-buildable input definitions.
- Section distribution (real numbers, for the §2.2 "X documents" footer): **A 322 · B 164 · C 133 · D 19 · E 38 · F 250 · G 7 · H 68** (total 1001).
- Source-type distribution after backfill: 100 % `extension_bulletin` (the corpus is the 3 grey-literature PDFs). The "Research & credibility" section's bar chart will reflect this honestly — **the §1 pillar copy needs to acknowledge that peer-reviewed coverage is currently 0** until you add new PDFs.

---

## 7. Recommended actions during redesign

**Keep:**
- Every component file in §4 — recolor, don't rewrite.
- `InteractiveFlowDiagram.jsx` — drop into the new "Under the hood" section.
- All four `public/assets/*.png` images — they appear in feature rows.
- `public/images/landing/farm2.jpg` — promote to the new hero.
- `public/favicon.svg` — wire into `index.html` properly.
- `public/icons.svg` — open and audit before deleting; possibly contains custom DairyBot marks.

**Migrate / rewrite:**
- `LandingPage.jsx` — full rewrite into the 12-section structure of §4.5.
- Color tokens — entire repo recolor via Tailwind theme + CSS variables.

**Candidates for deletion (each requires commit-message justification per §0):**
- `public/hero.png` (root duplicate of `public/assets/hero.png`).
- `public/images/landing/1.png`, `2.png`, `3.png` — **first read into the redesign drafts**; if they fit anywhere, keep, else cut.
- `src/assets/hero.png` (12 KB orphaned thumbnail).
- `src/assets/react.svg` and `src/assets/vite.svg` (Vite scaffolding leftovers).
- Optionally: the entire `frontend/` directory (vanilla-JS Swahili legacy UI) and `main.py` (Streamlit Swahili legacy UI). Neither is reachable from the canonical React entry point.
