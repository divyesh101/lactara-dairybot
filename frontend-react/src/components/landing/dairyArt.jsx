/**
 * Reusable inline-SVG illustrations for the landing page. Each component
 * is a self-contained scene rendered with viewBox + percent coordinates
 * so it scales fluidly. Colour stops come from props with sensible
 * agriculture-palette defaults — pass the feature primary to recolour.
 *
 * Why inline SVG instead of <img>?
 *  - No network round-trip; ships in the JS bundle (~0 byte impact).
 *  - Inherits CSS variables (so it adapts to dark mode automatically).
 *  - Can be animated with framer-motion or CSS without rasterising.
 *
 * Each scene is intentionally simple: a sky gradient, rolling hills,
 * near-pasture, and one or two foreground silhouettes. We're going for
 * "feels like a dairy farm at a glance" — not a photographic illustration.
 */

// ---------------------------------------------------------------------------
// PastureScene — distant rolling hills + near pasture + grazing cow + sun.
// Used as the default hero scene and reused inside other components.
// ---------------------------------------------------------------------------
export function PastureScene({
  sky = '#F5EFE6',
  skyAccent = '#E8B86D',
  hillFar = '#8A9A5B',
  hillMid = '#6E8447',
  pasture = '#5E7A3A',
  cow = '#3A2E26',
  cowSpot = '#FBF8F1',
  sun = '#FFFDF7',
  className = '',
}) {
  return (
    <svg
      viewBox="0 0 800 500"
      preserveAspectRatio="xMidYMid slice"
      className={`w-full h-full ${className}`}
      aria-hidden
    >
      <defs>
        <linearGradient id="ds-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%"  stopColor={sky} />
          <stop offset="100%" stopColor={skyAccent} />
        </linearGradient>
        <radialGradient id="ds-sun" cx="0.78" cy="0.30" r="0.18">
          <stop offset="0%"  stopColor={sun}    stopOpacity="0.95" />
          <stop offset="60%" stopColor={skyAccent} stopOpacity="0.40" />
          <stop offset="100%" stopColor={sun}   stopOpacity="0" />
        </radialGradient>
      </defs>

      {/* Sky */}
      <rect width="800" height="500" fill="url(#ds-sky)" />
      {/* Sun glow */}
      <rect width="800" height="500" fill="url(#ds-sun)" />
      {/* Sun disc */}
      <circle cx="624" cy="150" r="42" fill={sun} opacity="0.9" />

      {/* Far rolling hills */}
      <path
        d="M0 320 Q120 270 240 295 T 480 280 T 800 305 L 800 500 L 0 500 Z"
        fill={hillFar}
        opacity="0.85"
      />
      {/* Middle hills */}
      <path
        d="M0 360 Q160 310 320 340 T 640 335 T 800 360 L 800 500 L 0 500 Z"
        fill={hillMid}
        opacity="0.95"
      />
      {/* Near pasture */}
      <path
        d="M0 410 Q200 380 400 400 T 800 405 L 800 500 L 0 500 Z"
        fill={pasture}
      />
      {/* Subtle grass texture: short vertical strokes */}
      {Array.from({ length: 60 }).map((_, i) => {
        const x = (i * 800) / 60 + (i % 3) * 4;
        const y = 430 + (i % 4) * 5;
        return (
          <line
            key={i}
            x1={x} y1={y} x2={x} y2={y - 8}
            stroke={cow} strokeWidth="0.6" opacity="0.18"
          />
        );
      })}

      {/* Foreground cow silhouette (Holstein-ish) */}
      <g transform="translate(110, 380)">
        {/* Body */}
        <ellipse cx="65" cy="35" rx="55" ry="25" fill={cow} />
        {/* Head */}
        <ellipse cx="115" cy="25" rx="20" ry="14" fill={cow} />
        {/* Snout */}
        <ellipse cx="132" cy="29" rx="9" ry="6" fill={cow} opacity="0.9" />
        {/* Ear */}
        <ellipse cx="106" cy="14" rx="6" ry="9" fill={cow} transform="rotate(-30 106 14)" />
        {/* Horn */}
        <path d="M111 8 Q113 2 117 4" stroke={cow} strokeWidth="2" fill="none" />
        {/* Legs */}
        <rect x="25"  y="55" width="6" height="20" fill={cow} />
        <rect x="50"  y="55" width="6" height="20" fill={cow} />
        <rect x="80"  y="55" width="6" height="20" fill={cow} />
        <rect x="100" y="55" width="6" height="20" fill={cow} />
        {/* Holstein patches */}
        <ellipse cx="50"  cy="28" rx="14" ry="9" fill={cowSpot} opacity="0.85" />
        <ellipse cx="80"  cy="40" rx="11" ry="7" fill={cowSpot} opacity="0.85" />
        <ellipse cx="35"  cy="42" rx="9"  ry="5" fill={cowSpot} opacity="0.85" />
        {/* Tail */}
        <path d="M10 35 Q 0 38 -2 50" stroke={cow} strokeWidth="3" fill="none" strokeLinecap="round" />
      </g>

      {/* A second, smaller calf in the distance */}
      <g transform="translate(540, 365)" opacity="0.9">
        <ellipse cx="35" cy="22" rx="32" ry="14" fill={cow} />
        <ellipse cx="62" cy="17" rx="11" ry="8"  fill={cow} />
        <rect x="14" y="32" width="3.5" height="12" fill={cow} />
        <rect x="28" y="32" width="3.5" height="12" fill={cow} />
        <rect x="42" y="32" width="3.5" height="12" fill={cow} />
        <rect x="55" y="32" width="3.5" height="12" fill={cow} />
        <ellipse cx="28" cy="18" rx="7" ry="4" fill={cowSpot} opacity="0.85" />
      </g>
    </svg>
  );
}

// ---------------------------------------------------------------------------
// BarnScene — wooden barn at sunset with silo and fence line.
// ---------------------------------------------------------------------------
export function BarnScene({
  sky = '#FBE9D2',
  skyAccent = '#E8B86D',
  field = '#8A9A5B',
  barn = '#A0522D',
  barnDark = '#7A3D1F',
  roof = '#3A2E26',
  trim = '#FBF8F1',
  silo = '#C9B79C',
  className = '',
}) {
  return (
    <svg
      viewBox="0 0 800 500"
      preserveAspectRatio="xMidYMid slice"
      className={`w-full h-full ${className}`}
      aria-hidden
    >
      <defs>
        <linearGradient id="bs-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%"  stopColor={sky} />
          <stop offset="100%" stopColor={skyAccent} />
        </linearGradient>
      </defs>
      <rect width="800" height="500" fill="url(#bs-sky)" />

      {/* Distant tree line */}
      <path
        d="M0 360 L 40 340 L 80 350 L 130 320 L 200 340 L 270 320 L 340 350 L 410 330 L 480 350 L 560 325 L 640 350 L 720 335 L 800 350 L 800 500 L 0 500 Z"
        fill={field} opacity="0.55"
      />
      {/* Field */}
      <rect x="0" y="380" width="800" height="120" fill={field} />

      {/* Silo */}
      <g transform="translate(540, 220)">
        <rect x="0" y="0" width="48" height="160" fill={silo} />
        <ellipse cx="24" cy="0" rx="24" ry="8" fill={silo} />
        <ellipse cx="24" cy="0" rx="24" ry="8" fill={roof} opacity="0.9" />
        <path d="M0 0 Q 24 -22 48 0" fill={roof} />
      </g>

      {/* Barn body */}
      <g transform="translate(180, 230)">
        {/* Wall */}
        <rect x="0" y="60" width="320" height="150" fill={barn} />
        {/* Vertical plank lines */}
        {Array.from({ length: 8 }).map((_, i) => (
          <line key={i} x1={i * 40} y1={60} x2={i * 40} y2={210}
                stroke={barnDark} strokeWidth="1.5" opacity="0.6" />
        ))}
        {/* Roof */}
        <path d="M-12 60 L 160 -10 L 332 60 Z" fill={roof} />
        {/* Roof trim shadow */}
        <path d="M-12 60 L 160 -10 L 332 60 L 320 70 L 160 5 L 0 70 Z" fill={roof} opacity="0.7" />
        {/* Big barn doors */}
        <rect x="118" y="120" width="84" height="90" fill={barnDark} />
        <line x1="160" y1="120" x2="160" y2="210" stroke={trim} strokeWidth="2" />
        <path d="M118 120 L 202 120 L 160 105 Z" fill={barnDark} />
        {/* Windows */}
        <rect x="40"  y="90"  width="22" height="22" fill={trim} opacity="0.85" />
        <rect x="258" y="90"  width="22" height="22" fill={trim} opacity="0.85" />
        <line x1="51"  y1="90"  x2="51"  y2="112" stroke={barnDark} strokeWidth="1.5" />
        <line x1="40"  y1="101" x2="62"  y2="101" stroke={barnDark} strokeWidth="1.5" />
        <line x1="269" y1="90"  x2="269" y2="112" stroke={barnDark} strokeWidth="1.5" />
        <line x1="258" y1="101" x2="280" y2="101" stroke={barnDark} strokeWidth="1.5" />
        {/* Hay-loft window */}
        <path d="M150 30 L 170 30 L 165 55 L 155 55 Z" fill={trim} opacity="0.85" />
      </g>

      {/* Fence line */}
      <g stroke={roof} strokeWidth="2" opacity="0.85">
        <line x1="0"   y1="400" x2="800" y2="400" />
        <line x1="0"   y1="420" x2="800" y2="420" />
        {Array.from({ length: 18 }).map((_, i) => (
          <line key={i} x1={20 + i * 45} y1={390} x2={20 + i * 45} y2={430} />
        ))}
      </g>
    </svg>
  );
}

// ---------------------------------------------------------------------------
// MilkParlorScene — interior milking parlour silhouette with stainless tanks.
// ---------------------------------------------------------------------------
export function MilkParlorScene({
  ambient = '#CFDDE8',
  ambientDark = '#6B8CAE',
  floor = '#3D5A80',
  steel = '#E2E7EC',
  steelDark = '#94A3B0',
  drop = '#FBF8F1',
  className = '',
}) {
  return (
    <svg
      viewBox="0 0 800 500"
      preserveAspectRatio="xMidYMid slice"
      className={`w-full h-full ${className}`}
      aria-hidden
    >
      <defs>
        <linearGradient id="mp-bg" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%"  stopColor={ambient} />
          <stop offset="100%" stopColor={ambientDark} />
        </linearGradient>
      </defs>
      <rect width="800" height="500" fill="url(#mp-bg)" />

      {/* Floor */}
      <rect x="0" y="380" width="800" height="120" fill={floor} />
      {/* Floor tiles */}
      {Array.from({ length: 9 }).map((_, i) => (
        <line key={i} x1={i * 100} y1={380} x2={i * 100} y2={500}
              stroke={drop} strokeOpacity="0.12" strokeWidth="1" />
      ))}

      {/* Stainless milk tank — large cylinder */}
      <g transform="translate(140, 200)">
        <ellipse cx="120" cy="0"   rx="120" ry="22" fill={steelDark} />
        <rect x="0"   y="0"   width="240" height="170" fill={steel} />
        <ellipse cx="120" cy="170" rx="120" ry="22" fill={steelDark} />
        <ellipse cx="120" cy="0"   rx="120" ry="22" fill={steel} />
        {/* Highlight band */}
        <rect x="20" y="40"  width="200" height="6" fill={drop} opacity="0.4" />
        <rect x="20" y="120" width="200" height="6" fill={drop} opacity="0.25" />
        {/* Maker plate */}
        <rect x="100" y="80" width="40" height="22" rx="3"
              fill={steelDark} opacity="0.7" />
      </g>

      {/* Pipework */}
      <g stroke={steel} strokeWidth="6" fill="none" opacity="0.9">
        <path d="M380 200 L 380 130 L 600 130 L 600 80" />
        <path d="M380 280 L 580 280" />
      </g>
      <circle cx="380" cy="130" r="6" fill={steelDark} />
      <circle cx="600" cy="130" r="6" fill={steelDark} />

      {/* Smaller secondary tank */}
      <g transform="translate(560, 240)">
        <ellipse cx="60" cy="0"  rx="60" ry="12" fill={steelDark} />
        <rect x="0" y="0" width="120" height="130" fill={steel} />
        <ellipse cx="60" cy="130" rx="60" ry="12" fill={steelDark} />
        <ellipse cx="60" cy="0"   rx="60" ry="12" fill={steel} />
      </g>

      {/* Stylised milk drop falling */}
      <g transform="translate(390, 360)" fill={drop}>
        <path d="M0 0 Q -8 -12 0 -22 Q 8 -12 0 0 Z" />
      </g>
    </svg>
  );
}

// ---------------------------------------------------------------------------
// PastureWave — section divider. A subtle rolling-hills SVG that sits at
// the top or bottom of a section to give the page a continuous landscape
// feel. Defaults to 96 px tall; pass `height` to adjust.
// ---------------------------------------------------------------------------
export function PastureWave({
  fill = 'var(--color-bg-elevated)',
  flip = false,
  height = 80,
  className = '',
}) {
  return (
    <svg
      viewBox="0 0 1200 80"
      preserveAspectRatio="none"
      width="100%"
      height={height}
      className={className}
      style={{ display: 'block', transform: flip ? 'scaleY(-1)' : undefined }}
      aria-hidden
    >
      <path
        d="M0 0 Q 200 70 400 35 T 800 30 T 1200 50 L 1200 80 L 0 80 Z"
        fill={fill}
      />
    </svg>
  );
}

// ---------------------------------------------------------------------------
// BarnSkyline — slim silhouette strip (barn + silo + trees + fence) used
// just above the footer to give the page a clear "you are leaving the
// dairy farm" landing-edge.
// ---------------------------------------------------------------------------
export function BarnSkyline({
  fill = '#3A2E26',
  height = 110,
  className = '',
}) {
  return (
    <svg
      viewBox="0 0 1200 110"
      preserveAspectRatio="none"
      width="100%"
      height={height}
      className={className}
      style={{ display: 'block' }}
      aria-hidden
    >
      {/* Distant tree line */}
      <path
        d="M0 92 L 30 80 L 60 88 L 100 70 L 140 86 L 180 75 L 220 88 L 260 78 L 300 90 L 340 80 L 380 92 L 420 82 L 460 90 L 500 78 L 540 88 L 580 80 L 620 92 L 660 84 L 700 90 L 740 82 L 780 92 L 820 80 L 860 92 L 900 84 L 940 90 L 980 80 L 1020 90 L 1060 84 L 1100 92 L 1140 82 L 1200 92 L 1200 110 L 0 110 Z"
        fill={fill} opacity="0.45"
      />
      {/* Silo */}
      <g transform="translate(810, 50)">
        <rect x="0" y="0" width="22" height="50" fill={fill} />
        <ellipse cx="11" cy="0" rx="11" ry="4" fill={fill} />
        <path d="M0 0 Q 11 -10 22 0" fill={fill} />
      </g>
      {/* Barn */}
      <g transform="translate(840, 35)">
        <rect x="0" y="22" width="120" height="68" fill={fill} />
        <path d="M-6 22 L 60 -4 L 126 22 Z" fill={fill} />
        <rect x="50" y="50" width="20" height="40" fill={fill} opacity="0" stroke="none" />
      </g>
      {/* Smaller barn left */}
      <g transform="translate(180, 60)">
        <rect x="0" y="14" width="80" height="40" fill={fill} opacity="0.9" />
        <path d="M-4 14 L 40 -4 L 84 14 Z" fill={fill} opacity="0.9" />
      </g>
      {/* Fence */}
      <g stroke={fill} strokeWidth="1.6" opacity="0.55">
        <line x1="0" y1="98" x2="1200" y2="98" />
        {Array.from({ length: 60 }).map((_, i) => (
          <line key={i} x1={i * 20} y1={92} x2={i * 20} y2={104} />
        ))}
      </g>
    </svg>
  );
}

// ---------------------------------------------------------------------------
// Tiny milk-drop pattern, returned as a CSS background-image data URL.
// Use for subtle section backgrounds: `style={{ backgroundImage: milkDropPattern() }}`.
// ---------------------------------------------------------------------------
export function milkDropPattern(color = '#6B4F3A', alpha = 0.06) {
  const colorWithAlpha = color + Math.round(alpha * 255).toString(16).padStart(2, '0');
  const svg =
    `<svg xmlns="http://www.w3.org/2000/svg" width="36" height="36" viewBox="0 0 36 36">` +
      `<path d="M18 6 Q 11 16 11 22 a 7 7 0 0 0 14 0 Q 25 16 18 6 Z" fill="${colorWithAlpha}"/>` +
    `</svg>`;
  return `url("data:image/svg+xml;utf8,${encodeURIComponent(svg)}")`;
}
