/**
 * <Callout tone="info|warning|recommendation|danger" title?>{children}</Callout>
 *
 * Used inside answer markdown to highlight a piece of advice. The
 * MarkdownRenderer parses GFM-style alerts (`> [!info] body`) and renders
 * them through this component.
 */
const TONE = {
  info:           { c: 'var(--color-info)',    icon: 'info',                 label: 'Info' },
  warning:        { c: 'var(--color-warning)', icon: 'warning',              label: 'Caution' },
  recommendation: { c: 'var(--color-success)', icon: 'recommend',            label: 'Recommended' },
  danger:         { c: 'var(--color-danger)',  icon: 'priority_high',        label: 'Critical' },
};

export default function Callout({ tone = 'info', title, children, className = '' }) {
  const { c, icon, label } = TONE[tone] || TONE.info;
  return (
    <div
      className={`my-3 rounded-lg p-3 border-l-4 ${className}`}
      style={{
        backgroundColor: `color-mix(in srgb, ${c} 8%, var(--color-bg-elevated))`,
        borderLeftColor: c,
        border: `1px solid color-mix(in srgb, ${c} 25%, var(--color-border))`,
        borderLeftWidth: '4px',
      }}
    >
      <div className="flex items-start gap-2">
        <span
          className="material-symbols-outlined text-[18px] flex-shrink-0 mt-0.5"
          style={{ color: c }}
          aria-hidden
        >{icon}</span>
        <div className="flex-1 text-sm" style={{ color: 'var(--color-ink-primary)', lineHeight: 1.55 }}>
          <div className="font-semibold text-[12px] uppercase tracking-wider mb-1" style={{ color: c }}>
            {title || label}
          </div>
          <div>{children}</div>
        </div>
      </div>
    </div>
  );
}
