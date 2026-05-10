/**
 * <Card padding="md" tone="elevated|tinted" interactive accent="#hex">
 *
 * Generic surface — used for feature cards, panels, callouts. The `accent`
 * prop turns the card into a lift-on-hover tile with a colored border on
 * hover (used by FeatureCard).
 */
export default function Card({
  tone = 'elevated',
  padding = 'md',
  interactive = false,
  accent,
  className = '',
  children,
  as: As = 'div',
  ...rest
}) {
  const padCls = padding === 'none' ? '' : padding === 'sm' ? 'p-4' : padding === 'lg' ? 'p-8' : 'p-6';
  const bg = tone === 'tinted' ? 'var(--color-bg-tinted)' : 'var(--color-bg-elevated)';

  return (
    <As
      className={`rounded-xl border ${padCls} transition-all ${interactive ? 'cursor-pointer' : ''} ${className}`}
      style={{
        backgroundColor: bg,
        borderColor: 'var(--color-border)',
        boxShadow: tone === 'elevated' ? 'var(--shadow-sm)' : 'none',
        ...(interactive && accent ? { '--card-accent': accent } : {}),
      }}
      onMouseEnter={interactive && accent ? (e) => {
        e.currentTarget.style.transform = 'translateY(-4px)';
        e.currentTarget.style.borderColor = accent;
        e.currentTarget.style.boxShadow = `0 12px 32px color-mix(in srgb, ${accent} 22%, transparent)`;
      } : undefined}
      onMouseLeave={interactive && accent ? (e) => {
        e.currentTarget.style.transform = '';
        e.currentTarget.style.borderColor = 'var(--color-border)';
        e.currentTarget.style.boxShadow = 'var(--shadow-sm)';
      } : undefined}
      {...rest}
    >
      {children}
    </As>
  );
}
