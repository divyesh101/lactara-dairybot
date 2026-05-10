/**
 * <Button variant size loading icon iconRight>
 *
 * Thin React wrapper around the `.btn-v2` CSS class system defined in
 * `src/index.css`. Use this everywhere instead of hand-rolling Tailwind
 * button classes — keeps states (focus, hover, active, loading, disabled)
 * consistent.
 *
 * Variants: 'primary' | 'accent' | 'secondary' | 'ghost' | 'icon' |
 *           'destructive' | 'pill'
 * Sizes:    'sm' | 'md' | 'lg'   (default 'md')
 *
 * Loading: pass `loading` truthy — the cursor goes to progress, the label
 * becomes "Working…", and `aria-busy` is set so screen readers announce it.
 * Buttons are disabled while loading.
 */
export default function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled = false,
  icon,
  iconRight,
  children,
  className = '',
  type = 'button',
  ...rest
}) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={`btn-v2 variant-${variant} size-${size} ${className}`}
      {...rest}
    >
      {icon && <span className="material-symbols-outlined text-[18px]" aria-hidden>{icon}</span>}
      <span>{loading ? 'Working…' : children}</span>
      {iconRight && !loading && (
        <span className="material-symbols-outlined text-[18px]" aria-hidden>{iconRight}</span>
      )}
      {loading && (
        <span className="inline-block w-3 h-3 border-2 border-current border-t-transparent rounded-full animate-spin" aria-hidden />
      )}
    </button>
  );
}
