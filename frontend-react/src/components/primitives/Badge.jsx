/**
 * <Badge tone="brand|info|success|warning|danger|neutral" tint="#hex" icon="material-name">
 *
 * Small inline pill — for module pills, risk tier labels, tech-stack
 * chips, source-type tags, etc.
 */
const TONE_BG = {
  brand:   ['var(--color-brand-soft)',                                  'var(--color-brand-primary)'],
  info:    ['color-mix(in srgb, var(--color-info) 12%, transparent)',   'var(--color-info)'],
  success: ['color-mix(in srgb, var(--color-success) 12%, transparent)','var(--color-success)'],
  warning: ['color-mix(in srgb, var(--color-warning) 14%, transparent)','var(--color-warning)'],
  danger:  ['color-mix(in srgb, var(--color-danger) 12%, transparent)', 'var(--color-danger)'],
  neutral: ['var(--color-bg-tinted)',                                   'var(--color-ink-secondary)'],
};

export default function Badge({
  tone = 'neutral',
  tint,                       // optional override (used for specialist accent)
  icon,
  className = '',
  children,
}) {
  let bg, fg;
  if (tint) {
    bg = `color-mix(in srgb, ${tint} 14%, transparent)`;
    fg = tint;
  } else {
    [bg, fg] = TONE_BG[tone] || TONE_BG.neutral;
  }
  return (
    <span
      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider border ${className}`}
      style={{
        backgroundColor: bg,
        color: fg,
        borderColor: tint
          ? `color-mix(in srgb, ${tint} 30%, transparent)`
          : `color-mix(in srgb, ${fg} 22%, transparent)`,
      }}
    >
      {icon && <span className="material-symbols-outlined text-[12px]" aria-hidden>{icon}</span>}
      {children}
    </span>
  );
}
