/**
 * <SegmentedControl
 *   options=[{value, label, icon?, ariaLabel?}]
 *   value, onChange, size="sm|md", accent?
 * />
 *
 * The pill-shaped 2-or-3-way toggle used in the chat header for
 * Theme · Language · Mode. Keyboard nav: ←/→ moves through options.
 * Active option is highlighted with the accent (or brand) colour.
 */
import { useRef } from 'react';

export default function SegmentedControl({
  options = [],
  value,
  onChange,
  size = 'sm',
  accent,           // CSS hex; falls back to brand-primary
  ariaLabel,
  className = '',
}) {
  const refs = useRef([]);
  const activeColor = accent || 'var(--color-brand-primary)';
  const h = size === 'md' ? 36 : 28;
  const pad = size === 'md' ? '0 12px' : '0 10px';
  const fs = size === 'md' ? '13px' : '11.5px';

  const onKey = (e, idx) => {
    if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
      e.preventDefault();
      const dir = e.key === 'ArrowRight' ? 1 : -1;
      const next = (idx + dir + options.length) % options.length;
      refs.current[next]?.focus();
      onChange?.(options[next].value);
    }
  };

  return (
    <div
      role="radiogroup"
      aria-label={ariaLabel}
      className={`inline-flex items-center rounded-full border p-0.5 ${className}`}
      style={{
        backgroundColor: 'var(--color-bg-tinted)',
        borderColor: 'var(--color-border)',
        height: h + 2,
      }}
    >
      {options.map((opt, idx) => {
        const isActive = opt.value === value;
        return (
          <button
            key={opt.value}
            ref={(el) => (refs.current[idx] = el)}
            type="button"
            role="radio"
            aria-checked={isActive}
            aria-label={opt.ariaLabel || opt.label}
            onClick={() => onChange?.(opt.value)}
            onKeyDown={(e) => onKey(e, idx)}
            className={`flex items-center gap-1 rounded-full font-bold uppercase tracking-wider transition-all`}
            style={{
              height: h,
              padding: pad,
              fontSize: fs,
              backgroundColor: isActive ? activeColor : 'transparent',
              color: isActive
                ? '#FFFFFF'
                : 'var(--color-ink-secondary)',
              boxShadow: isActive ? `0 1px 4px color-mix(in srgb, ${activeColor.startsWith('var') ? 'var(--color-brand-primary)' : activeColor} 35%, transparent)` : 'none',
            }}
          >
            {opt.icon && (
              <span className="material-symbols-outlined" style={{ fontSize: '14px' }} aria-hidden>
                {opt.icon}
              </span>
            )}
            {opt.label && <span>{opt.label}</span>}
          </button>
        );
      })}
    </div>
  );
}
