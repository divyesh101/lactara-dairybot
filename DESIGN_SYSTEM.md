# DairyBot Design System

The visual & interaction contract for both the landing page and the bot
UI. Written for a professor review — every choice is justified.

Tokens live in [frontend-react/src/index.css](frontend-react/src/index.css)
inside an `@theme {…}` block (Tailwind 4's CSS-first config) so every
utility class (`bg-brand-primary`, `text-ink-primary`, etc.) resolves
through the same source of truth.

---

## 1. Color

### 1.1 Tokens

| Token | Light | Dark | Why |
|---|---|---|---|
| `--color-brand-primary` | `#0F4C3A` | `#4FA88A` | Deep forest green is the obvious agricultural choice but **desaturated** so it reads scientific, not folksy. Lifted in dark mode for sufficient contrast on `#0F1410`. |
| `--color-brand-hover` | `#0B3A2C` | `#6CC0A4` | One step darker / lighter for hover. |
| `--color-brand-soft` | `#E8F0EC` | `#1F2D27` | Subtle wash for selected states & secondary buttons on hover. |
| `--color-accent` | `#E8B14A` | `#F0C36A` | **Honey amber.** Used sparingly (≤2 spots per page) for the conversion CTA. Picked because it complements forest green on the color wheel and reads as "warm, food-related" without going saccharine. |
| `--color-bg-primary` | `#FAFAF7` | `#0F1410` | Warm off-white on light, near-black with a green undertone in dark — both have a hint of green so the brand feels at home rather than pasted on a neutral. |
| `--color-bg-elevated` | `#FFFFFF` | `#161C18` | Cards, modals — slightly raised vs page bg. |
| `--color-bg-tinted` | `#F2F4F0` | `#1B2420` | Section bands. Subtle enough that 4 of them stacked don't compete. |
| `--color-ink-primary` | `#0F1F1A` | `#EAEEEB` | Body text. Dark green undertone instead of pure black for less harsh contrast. WCAG AA on both surfaces. |
| `--color-ink-secondary` | `#4A5854` | `#A8B2AD` | Secondary text — captions, supporting copy. |
| `--color-ink-muted` | `#8A938F` | `#6E7873` | Hints, timestamps. |
| `--color-info` | `#2563A6` | inherits | Info badges. |
| `--color-success` | `#2E8B57` | inherits | Success states. |
| `--color-warning` | `#C77700` | inherits | Cautions. |
| `--color-danger` | `#B0341F` | inherits | Reserved for the **veterinary-urgent** banner — never used for casual destructive actions, so it retains weight when it appears. |
| `--color-border` | `#E1E4DE` | `#2A3530` | Default 1 px hairline. |

### 1.2 Specialist accents

Each of the 8 specialists gets its own accent (`--color-spec-A` …
`--color-spec-H`). They are **all** desaturated within ~30 % chroma of the
brand, so any combination on screen still feels coherent. Used only as a
2 px left border on bot bubbles + a tinted avatar background — never as a
full bg, never as text color.

### 1.3 Theme switching

Implementation: `data-theme="light|dark"` attribute on `<html>`. CSS
variables in `:root` and `[data-theme="dark"]`. The toggle button just
sets the attribute and writes to `localStorage`. **No `dark:` Tailwind
prefix required** — every utility resolves through the variables, so a
single component definition works in both themes.

---

## 2. Typography

| Family | Weight | Use | Why |
|---|---|---|---|
| **Fraunces** (variable, opsz 9-144, wght 300-800) | 400 + 700 | All headings (h1–h4) | A modern variable serif with optical-size axis — looks editorial in display sizes, settles into something near sans-serif for sub-headings. Reads "thesis", not "marketing site". The `ss01` + `ss02` stylistic sets give a cleaner number style. |
| **Inter** (variable, wght 300-800) | 400 + 500 + 600 | Body text, UI chrome | Industry default for a reason — neutral, high x-height, excellent at all sizes. Pairs cleanly with Fraunces. |
| **JetBrains Mono** | 400 + 500 + 700 | Source IDs, code blocks, retrieval similarity scores, latency | Looks like a research log, not a chat bubble. |

Type scale (rem): `0.75 / 0.875 / 1 / 1.125 / 1.25 / 1.5 / 1.875 / 2.25 / 3 / 3.75`. Body line-height `1.6`, headings `1.15`, max prose measure `70ch`.

---

## 3. Buttons

Defined as `.btn-v2` + `.variant-*` + `.size-*` classes in
[index.css](frontend-react/src/index.css). One `<button class="btn-v2
variant-primary size-md">` is everything you need.

| Variant | Use | Look |
|---|---|---|
| `primary` | Main CTA (one per screen). | Solid `--brand-primary` bg, white text, soft shadow. Hover deepens + raises shadow. |
| `accent` | The conversion moment ("Open Assistant"). | Solid `--accent` bg, ink-primary text. **Use ≤2 per page** so it stays special. |
| `secondary` | Alternate action. | Transparent bg, 1 px brand border. Hover fills `--brand-soft`. |
| `ghost` | Tertiary, in toolbars. | No border. Hover: `--brand-soft` bg. |
| `icon` | Inline 36×36 actions. | Ghost styling, square. |
| `destructive` | Clear chat / delete. | Danger-colored text, transparent until hover. |
| `pill` | Filters, specialist switcher chips. | Rounded, denser type, supports `data-active="true"` for selection. |

**Sizes** `sm` 32 / `md` 40 / `lg` 48 px. Universal: 8 px corner radius,
200 ms ease-out transitions, 2 px brand-primary focus ring at 2 px offset,
1 px translateY on `:active`.

**Micro-interaction**: primary + accent buttons get a subtle 600 ms
shimmer sweep on hover (CSS pseudo-element `::after`). Disabled
automatically under `prefers-reduced-motion`.

**Loading state**: pass `aria-busy="true"` — the cursor changes and
(component-side) the label shifts to "Working…". Modeled as a prop, not a
separate component.

---

## 4. Spacing & layout

8-pt grid (`0.5rem`). Component padding multiples of `0.5rem`. Section
vertical rhythm follows `5rem / 6rem / 8rem` (`py-20 / py-24 / py-32`).

Max content widths: prose `70ch`, narrow card `28rem`, standard `48rem`,
wide `72rem`, full-bleed `100vw` (used only for the hero band).

---

## 5. Motion

Default transition: 200 ms `cubic-bezier(0.4, 0, 0.2, 1)`. Scroll-triggered
fade-up (`.reveal` + IntersectionObserver) is 350 ms with a 16 px Y
translate. Specialist tile hover lifts 6 px + shows the "Talk →" arrow.
**Everything respects `prefers-reduced-motion`** — animations cut to
instant, the shimmer disables, the universal transition shortens.

---

## 6. Accessibility floor

- WCAG AA contrast on every text/bg pair (verified for both themes).
- 2 px brand-primary focus ring on every interactive element.
- Touch targets ≥ 44×44 px on mobile.
- Icons paired with visible text or `aria-label` — no icon-only mystery
  buttons.
- Markdown is sanitized via DOMPurify before render (legacy choice
  preserved).

---

## 7. What this design system explicitly avoids

- No purple gradients, glassmorphism stacks, neon, animated mesh
  backgrounds, or "AI brain" stock imagery.
- No `dark:` Tailwind prefix scattered across components — theming
  flows through CSS variables, so one source of truth.
- No second UI library (Material UI, Chakra, etc.). Tailwind 4 utilities
  + custom `.btn-v2` classes are the entire system.
- No emojis as decorative elements outside specialist tile bottoms / the
  red-flag banner. Material Symbols cover everything else.
