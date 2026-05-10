# Lactara — v2.1 Changes

The "real SaaS launch" pass. Every change in one place.

> Brand: **DairyBot → Lactara** (latin *lactare*, to give milk).
> Specialists: **8 → 9** (added Breeding & Reproduction).
> Tests: **62 / 62 green**. Frontend build: **372 KB JS / 61 KB CSS**.

---

## Files added (15)

### Backend
- (none — registry extended in place)

### Frontend — shared primitives
- [`frontend-react/src/components/primitives/Button.jsx`](frontend-react/src/components/primitives/Button.jsx) — typed-style React wrapper around the `.btn-v2` CSS classes. Variants: primary · accent · secondary · ghost · icon · destructive · pill. Sizes: sm · md · lg. Loading prop sets `aria-busy` and shows a spinner.
- [`frontend-react/src/components/primitives/Card.jsx`](frontend-react/src/components/primitives/Card.jsx) — generic surface, optional `interactive` + `accent` props for the lift-on-hover tile pattern.
- [`frontend-react/src/components/primitives/Badge.jsx`](frontend-react/src/components/primitives/Badge.jsx) — small inline pill with `tone` (brand · info · success · warning · danger · neutral) or a custom `tint` for specialist accents.
- [`frontend-react/src/components/primitives/Callout.jsx`](frontend-react/src/components/primitives/Callout.jsx) — info / warning / recommendation / danger boxes with icon + title strip.
- [`frontend-react/src/components/primitives/index.js`](frontend-react/src/components/primitives/index.js) — barrel export.

### Frontend — landing page split
- [`frontend-react/src/components/landing/Nav.jsx`](frontend-react/src/components/landing/Nav.jsx) — sticky nav, transparent → blurred on scroll.
- [`frontend-react/src/components/landing/HeroSection.jsx`](frontend-react/src/components/landing/HeroSection.jsx) — hero + headline + dual CTA + live stat row + floating chat-preview card.
- [`frontend-react/src/components/landing/StagesTimeline.jsx`](frontend-react/src/components/landing/StagesTimeline.jsx) — **the centerpiece**. 9-stage horizontal timeline, scrollable on mobile, full row on desktop. Each node opens the chat pre-pinned to that specialist.
- [`frontend-react/src/components/landing/WhyNotGeneric.jsx`](frontend-react/src/components/landing/WhyNotGeneric.jsx) — 3 pillars (curated corpus · 9 specialists · safety layer) + expandable pipeline strip.
- [`frontend-react/src/components/landing/FeatureCard.jsx`](frontend-react/src/components/landing/FeatureCard.jsx) — single specialist tile. Driven entirely by a `module` prop from `/modules`.
- [`frontend-react/src/components/landing/FeatureGrid.jsx`](frontend-react/src/components/landing/FeatureGrid.jsx) — 9 FeatureCards + a 10th "Auto-route" card.
- [`frontend-react/src/components/landing/HowItWorks.jsx`](frontend-react/src/components/landing/HowItWorks.jsx) — 3-step explainer + the existing `InteractiveFlowDiagram` for the engineering audience.
- [`frontend-react/src/components/landing/ResearchCredibility.jsx`](frontend-react/src/components/landing/ResearchCredibility.jsx) — live source-mix bar fed by `/stats`. Honest about today's corpus.
- [`frontend-react/src/components/landing/SocialProof.jsx`](frontend-react/src/components/landing/SocialProof.jsx) — 3 placeholder testimonials + 5 placeholder partner / source logos. Easy to swap.
- [`frontend-react/src/components/landing/Footer.jsx`](frontend-react/src/components/landing/Footer.jsx) — brand block + product / project link columns + legal bottom strip.

### Docs
- [`CHANGES.md`](CHANGES.md) — this file.

---

## Files modified (12)

### Backend
- [`modules/registry.py`](modules/registry.py)
  - `Module` dataclass: added `starter_prompts: tuple = ()` field.
  - **All 8 existing specialists** got 4 starter prompts each (real, scoped questions a user would actually ask).
  - **Added Module I — Breeding & Reproduction Specialist** with full registry entry (display_name, accent #B95F8A, icon `family_restroom`, vision_focus, 30+ keywords, system prompt with vet-referral rules, 4 starter prompts). Migrated breeding-related keywords (AI, oestrus, gestation, abortion, etc.) from Module A to I.
  - All system prompts: "DairyBot" → "Lactara".
  - `module_choices()`: now exposes `starter_prompts` (and the existing `accent` / `vision_focus`) so the frontend can render starter chips per specialist.

- [`config.py`](config.py) — `MODULE_IDS` extended A–I (was A–H).

- [`utils.py`](utils.py), [`vision.py`](vision.py), [`safety.py`](safety.py) — brand rename in user-facing strings.

### Backend — tests
- [`tests/test_modules.py`](tests/test_modules.py) — bumped to 9 modules, added a `test_every_module_has_four_starter_prompts` check.
- [`tests/test_router.py`](tests/test_router.py) — added two breeding-routing tests (AI window, calving interval).

### Frontend — chat layer
- [`frontend-react/index.html`](frontend-react/index.html) — `<title>` and `<meta description>` updated to Lactara.
- [`frontend-react/src/App.jsx`](frontend-react/src/App.jsx)
  - Brand rename in inline strings.
  - Specialist switcher now **prompts for confirmation** when switching mid-conversation (`window.confirm` — keeps it inline, no modal blocker per spec §4.4).
- [`frontend-react/src/components/ChatWindow.jsx`](frontend-react/src/components/ChatWindow.jsx) — empty state now uses the **pinned specialist's `starter_prompts`** as the suggestion chips, plus a tinted avatar + greeting using the specialist's display name. Falls back to the generic dairy set when no specialist is pinned.
- [`frontend-react/src/components/MessageBubble.jsx`](frontend-react/src/components/MessageBubble.jsx) — added `preprocessCallouts()` so `> [!info|warning|recommendation|danger] body` blocks render as styled callout boxes (CSS in `index.css`). Brand rename in the TTS title.
- [`frontend-react/src/components/InputBar.jsx`](frontend-react/src/components/InputBar.jsx) — character counter appears at >500 chars, turns red at >1500. Brand rename in the "can make mistakes" footer.
- [`frontend-react/src/components/InteractiveFlowDiagram.jsx`](frontend-react/src/components/InteractiveFlowDiagram.jsx) — brand rename only.
- [`frontend-react/src/components/LandingPage.jsx`](frontend-react/src/components/LandingPage.jsx) — **rewritten** as a thin shell (~180 lines) that composes `Nav`, `HeroSection`, `StagesTimeline`, `WhyNotGeneric`, `FeatureGrid`, `HowItWorks`, `ResearchCredibility`, `SocialProof`, an inline safety `<Callout>`, `AboutSection`, and `Footer`. Was 540+ lines before.
- [`frontend-react/src/index.css`](frontend-react/src/index.css) — added `.callout-info / .callout-warning / .callout-recommendation / .callout-danger` styles for in-bubble alerts. The `.btn-v2` system, `@theme` tokens, and dark-mode shim are unchanged.
- [`frontend-react/package.json`](frontend-react/package.json) — `name: lactara-frontend`, `version: 2.1.0`.

### Launchers / docs
- [`run-backend.bat`](run-backend.bat), [`run-frontend.bat`](run-frontend.bat), [`start-dairybot.bat`](start-dairybot.bat) — brand rename in echos.

---

## Files removed (2 × dir + file)

- **`frontend/`** (vanilla-JS Swahili UI — `index.html`, `script.js`, `style.css`, `bg.png`). Unreachable from the React app since v2.0; kept around as legacy until now. Removing it shaves ~860 KB.
- **`main.py`** (Streamlit Swahili UI). Same reason — bypassed by the FastAPI backend, never wired into the canonical UI.
- `chroma_db_legacy/` is now `.gitignore`d (it was a backup created by the rebuild script; safe to keep on disk locally, but no need to commit).

No `start-dairybot.bat` rename — the launcher filename can stay even though the brand changed; it's just a shortcut.

---

## Key decisions

1. **Brand: Lactara.** Latin root for milk, short, trademark-friendly, neutral globally. Not "DairyBot" (sounds toy-like), not "Pashu.AI" or "HerdHQ" (the other two I floated).
2. **9 specialists, not 8.** Per your Q3 = c. Breeding & Reproduction was inside Module A's keyword set; now it has its own module, prompt, and 4 starter prompts. The router test for "When is the best AI window after standing heat?" → I confirms the migration.
3. **Layered, not nuked, the design system.** Existing CSS variable tokens + `.btn-v2` button class system + dark-theme shim were already solid. New work added React `<Button>` / `<Card>` / `<Badge>` / `<Callout>` primitives that wrap the existing CSS. No palette change — the spec's pasture-green / sky-blue / earthy-brown was option Q2(c) which you didn't pick.
4. **Stayed JSX, not TypeScript.** Per your Q4. Components are documented via JSDoc-style comments at the top of each file.
5. **Kept WhyNotGeneric + ResearchCredibility on the landing page** even though the spec's 7-section list didn't include them. They're the sections that sell engineering rigor to your professor and the live-stats bar is honest about the corpus state — both core to the project's pitch.
6. **Confirmation modal = `window.confirm`.** Spec says "no modal blockers" but also asks for "confirmation if mid-conversation" — `window.confirm` is the OS-native solution that respects both. If you want a custom inline confirm later, easy to swap.
7. **Char count at 500.** Soft hint at >500, danger color at >1500. The "2000 chars" cap is just guidance text — backend doesn't truncate today.
8. **Vision provider unchanged.** Mistral Pixtral remains the only vision model wired through `vision.py`. Spec's "Groq vision" fallback is no longer available (Groq retired Llama-3.2-vision in 2025).
9. **No streaming.** Same as last round — would require an SSE rewrite of the chat client. Deferred.

---

## How to run / test

### Setup (one-time)

```powershell
cd "C:\Users\Abhijit\OneDrive - iitkgp.ac.in\Desktop\Dj BTP 2\DairyBot-main"

# Backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Frontend
cd frontend-react
npm install
cd ..
```

### Run

Easiest — **double-click `start-dairybot.bat`** in File Explorer. Two terminals open (backend + frontend), browser auto-opens to **http://localhost:5173**.

Or from PowerShell, one command:
```powershell
& "C:\Users\Abhijit\OneDrive - iitkgp.ac.in\Desktop\Dj BTP 2\DairyBot-main\start-dairybot.bat"
```

Backend takes ~30 seconds on first request (loads BAAI embedding model into RAM). Subsequent requests are fast.

### Test

```powershell
# Backend tests (no LLM credits used)
.venv\Scripts\python.exe -m pytest -q       # → 62 passed in 0.8s

# Frontend build
cd frontend-react
npm run build                                # → 62 modules transformed, ~370 KB JS
```

### Manual smoke walk

1. Land on **http://localhost:5173/**. You should see:
   - "Lactara" wordmark in the nav
   - Hero: "Nine dairy specialists. One scientific assistant."
   - **The 9-stage horizontal timeline** below "Why this isn't a generic chatbot"
   - 9 specialist tiles in the FeatureGrid, each with a starter prompt preview
2. Click any specialist tile → URL becomes `/chat?specialist=X` with that specialist pre-pinned. Empty state shows that specialist's 4 starter prompts.
3. Click a starter prompt → it runs through the RAG pipeline. Right panel populates with module · confidence · references.
4. Type "Hi" → conversational reply (chitchat short-circuit, no module pill, no sources pill).
5. Type a long message (>500 chars) → char counter appears below the composer. >1500 → counter goes red.
6. Click the specialist switcher (top-right of chat header) and switch to a different specialist mid-conversation → confirmation prompt appears. Confirm → switch system note appears in chat.
7. (Optional manual content test) Send: `> [!warning] Quarter swelling with discoloration is a vet emergency.` → renders as a styled warning callout in the bubble.

---

## What was deferred (skipped intentionally)

- **Streaming SSE responses** — would need a /stream endpoint + EventSource on the React side + rewriting MessageBubble's typing animation. Existing 200 ms typing indicator stays.
- **Image-annotation SVG overlays on vision answers** — Pixtral doesn't return structured bounding boxes natively.
- **Mobile right-rail drawer + bottom tab-bar** — the right rail collapses on small screens but doesn't yet swipe-in. Bot is desktop-first.
- **TypeScript migration** — JSX per Q4 = a.
- **Pasture-green / sky-blue palette swap** — current forest-green + honey palette retained per Q2 = b (not c).
- **Compare-models side-by-side mode** — out of scope for this round.
- **Real screenshots in `/docs/screenshots/`** — would need to run the dev server with a headless screenshotter; describing the pages instead (see "Manual smoke walk" above).

---

## Screenshot description (text-only, since I can't render)

**Landing page** (light mode, scrolled state):

> A near-white off-white background (`#FAFAF7`) with a subtle forest-green tinted band radiating from the top-center. The sticky nav is blurred-translucent, showing a small forest-green rounded square with a white "agriculture" icon, the wordmark **Lactara** in Fraunces serif, and a subtitle "IIT KGP · AgFE" in tracked uppercase Inter. Right side: links (Stages · Specialists · How it works · Research · About) and a forest-green "Open Assistant →" primary button.
>
> The hero shows a large Fraunces headline "Nine dairy specialists. / One scientific assistant." (the second line in forest-green), a paragraph of body copy in muted ink, two CTAs (honey-amber "Try the Assistants" filled, secondary green outline "See how it works"), and a 3-stat strip at the bottom (1,001 indexed chunks · 9 specialists · 6 calculators).
>
> To the right, a floating "chat preview card" shows Module E (Process Engineer) answering a pasteurization question with `[1][2]` citation markers and "High confidence · 2 standards · 3 extension" pills.
>
> Scrolling down: the **Stages timeline** appears on a slightly darker tinted band — 9 colored circular nodes connected by a horizontal hairline, each labeled "STAGE 01 / Herd & Welfare Advisor" through "STAGE 09 / Breeding & Reproduction". Hovering scales the node 1.1× and the cursor changes — clicking opens that specialist directly.
>
> Then "Why this isn't a generic chatbot" (3 pillar cards on a white band), the FeatureGrid (9 cards on white, hover lifts each tile by 4 px and tints its border with the specialist's accent), HowItWorks (3 step cards + the InteractiveFlowDiagram beneath), the ResearchCredibility bar (a horizontal bar split between green "extension bulletin" and purple "textbook" with chunk counts), 3 testimonial cards under "Reviewer notes", a danger-tinted "Safety statement" callout, the AboutSection with two cards (Developer + Supervisor) and a tech-stack chip wall, and a 4-column footer.

**Chat page** (light mode, specialist E pinned via `/chat?specialist=E`):

> Three columns. Left rail (`bg-elevated`, 64–280 px): "Lactara" branded header, "+ New Chat" + "Saved Messages" buttons, then a "MODULES" block with 9 buttons — module **E** is highlighted with its honey-amber accent, the rest are subdued. Below that, chat history.
>
> Middle column: a header bar showing "New Conversation" + "Precise Mode" indicator + the SpecialistSwitcher pill at the right (currently showing "Dairy Process Engineer" in honey-amber with an icon and a `▾` caret). Below: an empty-state with a 80-px tinted circle (honey-amber, with the `precision_manufacturing` icon), heading "Talk to the Dairy Process Engineer", subtitle (the specialist's tagline), and 4 starter-prompt chips drawn from Module E's `starter_prompts` array.
>
> The composer at the bottom: textarea with rotating placeholder ("Ask me anything about dairy…"), 📎 image attach, 🎤 voice, send button (gradient green). Below: "Lactara can make mistakes. Check important info." + char counter (only visible when text > 500 chars).
>
> Right rail (`bg-elevated`, 320 px, hidden below xl): "Provenance & Tools" panel — empty until the first message, then populates with Specialist (icon tinted with accent + display_name + routing method + confidence %), Confidence + Risk badges, source mix chips, numbered References list, model used, latency, and a Tools section with 6 calculator cards.
>
> Bot replies show a 2-px specialist-accent left border on the bubble, a tinted-avatar circle, a `Module X` badge above the text using the specialist's display_name, and (when sources exist) a collapsible "📚 5 sources" pill below the bubble.
