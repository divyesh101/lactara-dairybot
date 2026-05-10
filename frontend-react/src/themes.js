/**
 * Single source of truth for the Lactara color system.
 *
 * Two layers:
 *   1. PALETTE        — the agriculture-inspired global palette (cream,
 *                       brown, gold, terracotta, sage). Used by the
 *                       landing page and the global chrome. Mirrored as
 *                       --ag-* CSS vars in `index.css`.
 *   2. FEATURE_THEMES — one theme object per module (A..I). Used by
 *                       `useSpecialistTheme` to dress the chatbot shell
 *                       when a specialist is active. Mirrored as
 *                       --feat-* CSS vars on `[data-feature-theme="X"]`.
 *
 * Changing a color HERE is the change. Both the JS hook and the CSS
 * tokens read these same values, so there's no drift.
 */

// -----------------------------------------------------------------------
// 1. AGRICULTURE PALETTE — global tokens.
// -----------------------------------------------------------------------
export const PALETTE = {
  cream:       '#F5EFE6',
  creamSoft:   '#FAF3E0',
  creamMuted:  '#FBF8F1',

  brown:       '#6B4F3A',
  brownDeep:   '#3A2E26',
  brownSoft:   '#8B5E3C',

  gold:        '#D4A24C',
  goldSoft:    '#E8B86D',

  barn:        '#A0522D',
  barnSoft:    '#B5651D',

  taupe:       '#C9B79C',
  taupeSoft:   '#E5DACB',

  // Used sparingly — never as the dominant green.
  sage:        '#8A9A5B',

  white:       '#FFFFFF',
  ink:         '#3A2E26',
  inkMuted:    '#7A6A5A',
};

// -----------------------------------------------------------------------
// 2. FEATURE THEMES — per-module palette (A..I).
//
// Shape:
//   primary       main color (borders, active state, primary buttons)
//   accent        soft companion (chips, secondary highlights)
//   bubbleBg      assistant message bubble background
//   sidebarTint   sidebar background (tinted, not pure white)
//   shellBg       chat-area background (very subtle tint)
//   inkOnPrimary  AA-contrast text color over `primary`
//
// Domain mapping (BTP color spec, 2026-05):
//   A Herd & Welfare           ↔ Animal Health & Vet  (terracotta)
//   B Nutrition & Fodder       ↔ Feed & Nutrition     (mustard gold)
//   C Milking & Hygiene        ↔ Milking & Lactation  (sky blue-grey)
//   D Cold Chain & Logistics   ↔ Frosted Indigo       (custom — cool)
//   E Dairy Processing         ↔ Steel Slate
//   F Quality & Food Safety    ↔ Aubergine            (custom — lab)
//   G Packaging & Distribution ↔ Marketing/Copper
//   H Sustainability           ↔ Sage
//   I Breeding & Reproduction  ↔ Plum
// -----------------------------------------------------------------------
export const FEATURE_THEMES = {
  A: {
    id: 'A',
    label: 'Animal Health & Welfare',
    primary:      '#B85C3D',
    accent:       '#E5B7A5',
    bubbleBg:     '#FBEDE6',
    sidebarTint:  '#F8E5DC',
    shellBg:      '#FDF5F1',
    inkOnPrimary: '#FFFFFF',
  },
  B: {
    id: 'B',
    label: 'Feed & Nutrition',
    primary:      '#C9A227',
    accent:       '#E8D9A5',
    bubbleBg:     '#FDF7E2',
    sidebarTint:  '#FAF1D6',
    shellBg:      '#FEFAEE',
    inkOnPrimary: '#3A2E26',
  },
  C: {
    id: 'C',
    label: 'Milking & Lactation',
    primary:      '#6B8CAE',
    accent:       '#CFDDE8',
    bubbleBg:     '#EEF4F9',
    sidebarTint:  '#E1ECF3',
    shellBg:      '#F4F8FB',
    inkOnPrimary: '#FFFFFF',
  },
  D: {
    id: 'D',
    label: 'Cold Chain & Logistics',
    primary:      '#3D5A80',
    accent:       '#BCCAE0',
    bubbleBg:     '#ECF0F6',
    sidebarTint:  '#DDE5F0',
    shellBg:      '#F2F5FA',
    inkOnPrimary: '#FFFFFF',
  },
  E: {
    id: 'E',
    label: 'Dairy Processing',
    primary:      '#5A6B7C',
    accent:       '#D0D6DC',
    bubbleBg:     '#F0F3F5',
    sidebarTint:  '#E2E7EC',
    shellBg:      '#F5F7F9',
    inkOnPrimary: '#FFFFFF',
  },
  F: {
    id: 'F',
    label: 'Quality & Food Safety',
    primary:      '#6B4C7A',
    accent:       '#D5C7DD',
    bubbleBg:     '#F1ECF4',
    sidebarTint:  '#E5DBEA',
    shellBg:      '#F6F1F8',
    inkOnPrimary: '#FFFFFF',
  },
  G: {
    id: 'G',
    label: 'Packaging & Distribution',
    primary:      '#A0623B',
    accent:       '#E8C9A8',
    bubbleBg:     '#FBF1E6',
    sidebarTint:  '#F4E2CE',
    shellBg:      '#FDF6EC',
    inkOnPrimary: '#FFFFFF',
  },
  H: {
    id: 'H',
    label: 'Sustainability',
    primary:      '#8A9A5B',
    accent:       '#C8D1A8',
    bubbleBg:     '#F2F4E8',
    sidebarTint:  '#E6EBD2',
    shellBg:      '#F6F8EE',
    inkOnPrimary: '#FFFFFF',
  },
  I: {
    id: 'I',
    label: 'Breeding & Reproduction',
    primary:      '#5D3A5A',
    accent:       '#C9B7D4',
    bubbleBg:     '#F3EDF5',
    sidebarTint:  '#E5D8E9',
    shellBg:      '#F7F1F8',
    inkOnPrimary: '#FFFFFF',
  },
};

// -----------------------------------------------------------------------
// Default theme used when no specialist is pinned. Reuses the cream/brown
// chrome so the UI feels consistent before a feature is selected.
// -----------------------------------------------------------------------
export const DEFAULT_FEATURE_THEME = {
  id: null,
  label: 'Auto-route',
  primary:      PALETTE.brown,
  accent:       PALETTE.taupeSoft,
  bubbleBg:     PALETTE.creamMuted,
  sidebarTint:  PALETTE.creamSoft,
  shellBg:      PALETTE.cream,
  inkOnPrimary: PALETTE.cream,
};

/**
 * Resolve a feature theme by module id. Returns DEFAULT_FEATURE_THEME if
 * `id` is null/undefined or not a known module.
 */
export function getFeatureTheme(id) {
  if (!id) return DEFAULT_FEATURE_THEME;
  return FEATURE_THEMES[id] || DEFAULT_FEATURE_THEME;
}
