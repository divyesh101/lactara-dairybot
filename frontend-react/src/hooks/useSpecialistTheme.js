/**
 * useSpecialistTheme(specialist)
 *
 * Returns the active specialist's brand fragment + a domain-themed SVG
 * background pattern, both as ready-to-use CSS strings.
 *
 * Color values come from `src/themes.js` (single source of truth) — the
 * `accent` field on the registry's `Module` is now ignored in favour of
 * the per-feature theme defined there. This way the JS hook and the
 * --feat-* CSS vars in `index.css` can never drift apart.
 *
 * Patterns are intentionally minimalist (12–24 px tiles, single colour at
 * low alpha). Each one nods to the specialist's domain without going
 * into cartoon territory:
 *   A — Herd & Welfare:    paw print tile
 *   B — Nutrition:         leaves / grass tile
 *   C — Milking:           water-drop tile
 *   D — Cold Chain:        snowflake tile
 *   E — Process Engineer:  gear tile
 *   F — Quality:           lab-flask tile
 *   G — Packaging:         carton tile
 *   H — Sustainability:    leaf-circle tile (recycle-y)
 *   I — Breeding:          heart tile
 *   (default)              dotted grid
 *
 * Returned shape (back-compat fields kept; new fields added for Phase 2):
 *   accent          — primary color (legacy field — many components read this)
 *   accentSoft      — primary at 14% alpha
 *   accentTint      — primary at 6% alpha
 *   patternImage    — domain-themed SVG, tinted with primary at 15% alpha
 *   headerGradient  — soft horizontal fade over primary (used by chat header)
 *   primary         — same as `accent`, semantically clearer name
 *   accentColor     — soft companion color (for chips, secondary highlights)
 *   bubbleBg        — assistant message bubble background
 *   sidebarTint     — sidebar bg
 *   shellBg         — chat-area bg
 *   inkOnPrimary    — AA-contrast text color over primary
 *   label           — human label of the theme (e.g. "Animal Health & Welfare")
 */
import { useMemo } from 'react';
import { getFeatureTheme } from '../themes';

const PATTERN_BUILDERS = {
  A: (color) => svg(28, `<path d="M12 9c1.1 0 2 .9 2 2s-.9 2-2 2-2-.9-2-2 .9-2 2-2zm6 0c1.1 0 2 .9 2 2s-.9 2-2 2-2-.9-2-2 .9-2 2-2zM9 14c1.1 0 2 .9 2 2s-.9 2-2 2-2-.9-2-2 .9-2 2-2zm12 0c1.1 0 2 .9 2 2s-.9 2-2 2-2-.9-2-2 .9-2 2-2zm-6 1.5c2.21 0 4 1.79 4 4 0 1.66-1.34 3-3 3h-2c-1.66 0-3-1.34-3-3 0-2.21 1.79-4 4-4z" fill="${color}"/>`),
  B: (color) => svg(28, `<path d="M14 4c-3 4-3 11 0 14M14 4c3 4 3 11 0 14M14 4v14" stroke="${color}" stroke-width="1.4" fill="none" stroke-linecap="round"/>`),
  C: (color) => svg(24, `<path d="M12 4c-2 4-5 7-5 11a5 5 0 0010 0c0-4-3-7-5-11z" fill="${color}"/>`),
  D: (color) => svg(28, `<path d="M14 3v22M14 3l-3 3M14 3l3 3M14 25l-3-3M14 25l3-3M3 14h22M3 14l3-3M3 14l3 3M25 14l-3-3M25 14l-3 3M6 6l16 16M6 22L22 6" stroke="${color}" stroke-width="1" stroke-linecap="round" fill="none"/>`),
  E: (color) => svg(32, `<path d="M16 11a5 5 0 100 10 5 5 0 000-10zm0 2a3 3 0 110 6 3 3 0 010-6zM15 4h2l.5 3 2.5.8 2-2 1.4 1.4-2 2 .8 2.5 3 .5v2l-3 .5-.8 2.5 2 2-1.4 1.4-2-2-2.5.8L17 28h-2l-.5-3-2.5-.8-2 2-1.4-1.4 2-2-.8-2.5L7 19v-2l3-.5.8-2.5-2-2 1.4-1.4 2 2 2.5-.8z" fill="${color}"/>`),
  F: (color) => svg(28, `<path d="M11 4h6v5l4 9c1 2-.5 4-2.5 4h-9c-2 0-3.5-2-2.5-4l4-9V4z M11 4h6 M10 14h8" stroke="${color}" stroke-width="1.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`),
  G: (color) => svg(28, `<rect x="6" y="8" width="16" height="14" rx="1.5" stroke="${color}" stroke-width="1.4" fill="none"/><path d="M6 12h16M14 8v14" stroke="${color}" stroke-width="1" fill="none"/>`),
  H: (color) => svg(28, `<circle cx="14" cy="14" r="9" stroke="${color}" stroke-width="1.2" fill="none"/><path d="M14 8c-2 3-5 4-5 7a5 5 0 0010 0c0-3-3-4-5-7z" fill="${color}"/>`),
  I: (color) => svg(28, `<path d="M14 22s-7-4.5-7-10a4 4 0 017-2.5A4 4 0 0121 12c0 5.5-7 10-7 10z" stroke="${color}" stroke-width="1.4" fill="none" stroke-linejoin="round"/>`),
};

const DEFAULT_PATTERN = (color) =>
  svg(20, `<circle cx="2" cy="2" r="1" fill="${color}"/>`);

function svg(size, body) {
  // Wrap in a fixed-size SVG and emit as a data URI.
  const inner = encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 ${size} ${size}">${body}</svg>`
  );
  return `url("data:image/svg+xml;utf8,${inner}")`;
}

export default function useSpecialistTheme(specialist) {
  return useMemo(() => {
    const theme = getFeatureTheme(specialist?.id);
    const id = specialist?.id;
    const primary = theme.primary;
    const builder = (id && PATTERN_BUILDERS[id]) || DEFAULT_PATTERN;
    // Pattern at ~15% alpha so the texture is felt, not seen.
    const patternColor = `${primary}26`;
    return {
      // ---- Back-compat fields (existing consumers) ----
      accent: primary,
      accentSoft: `color-mix(in srgb, ${primary} 14%, transparent)`,
      accentTint: `color-mix(in srgb, ${primary} 6%, transparent)`,
      patternImage: builder(patternColor),
      headerGradient: `linear-gradient(90deg, color-mix(in srgb, ${primary} 18%, transparent) 0%, color-mix(in srgb, ${primary} 4%, transparent) 60%, transparent 100%)`,

      // ---- New fields (Phase 2 chatbot theming) ----
      primary,
      accentColor:  theme.accent,
      bubbleBg:     theme.bubbleBg,
      sidebarTint:  theme.sidebarTint,
      shellBg:      theme.shellBg,
      inkOnPrimary: theme.inkOnPrimary,
      label:        theme.label,
    };
  }, [specialist]);
}
