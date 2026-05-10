import { useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Button } from '../primitives';
import { getFeatureTheme } from '../../themes';
import { getFeatureCopy } from './featureCopy';
import { useT } from '../../i18n';

/**
 * <FeatureModal module={...} onClose={} onStart={} />
 *
 * Centered popup that appears when the user clicks "Learn more" on a
 * landing-page FeatureCard. The body is now flowing prose (not a
 * bullet list) — three full paragraphs covering what the stage is, why
 * it matters, and what DairyBot does for you. Sample-question chips and
 * a single audience line round it off.
 *
 * A11y: ESC to close, backdrop click to close, body scroll locked,
 * `role="dialog"` + labelled by the heading.
 */
export default function FeatureModal({ module: m, onClose, onStart }) {
  const open = !!m;
  const theme = open ? getFeatureTheme(m.id) : null;
  const copy  = open ? getFeatureCopy(m.id) : null;
  const t = useT();

  useEffect(() => {
    if (!open) return;
    const onKey = (e) => { if (e.key === 'Escape') onClose?.(); };
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    window.addEventListener('keydown', onKey);
    return () => {
      window.removeEventListener('keydown', onKey);
      document.body.style.overflow = prevOverflow;
    };
  }, [open, onClose]);

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          key="backdrop"
          className="fixed inset-0 z-[200] flex items-center justify-center p-4 sm:p-6"
          style={{ backgroundColor: 'rgba(31, 51, 68, 0.55)' }}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.2 }}
          onClick={onClose}
          role="dialog"
          aria-modal="true"
          aria-labelledby={`feature-modal-${m.id}-title`}
        >
          <motion.div
            key="panel"
            className="relative w-full max-w-2xl max-h-[90vh] overflow-hidden rounded-2xl shadow-2xl flex flex-col"
            initial={{ opacity: 0, scale: 0.96, y: 12 }}
            animate={{ opacity: 1, scale: 1,    y: 0 }}
            exit={{    opacity: 0, scale: 0.96, y: 12 }}
            transition={{ duration: 0.25, ease: 'easeOut' }}
            onClick={(e) => e.stopPropagation()}
            style={{
              backgroundColor: 'var(--color-bg-elevated)',
              border: '1px solid var(--color-border)',
            }}
          >
            {/* Coloured header strip */}
            <div
              className="px-6 pt-6 pb-5 relative"
              style={{
                background: `linear-gradient(135deg, ${theme.primary} 0%, color-mix(in srgb, ${theme.primary} 70%, ${theme.accent}) 100%)`,
                color: theme.inkOnPrimary,
              }}
            >
              <button
                onClick={onClose}
                aria-label={t('modal.close')}
                className="absolute top-4 right-4 flex items-center justify-center w-9 h-9 rounded-full transition-colors"
                style={{
                  backgroundColor: 'rgba(255, 255, 255, 0.18)',
                  color: theme.inkOnPrimary,
                }}
                onMouseEnter={(e) => {
                  e.currentTarget.style.backgroundColor = 'rgba(255, 255, 255, 0.32)';
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.backgroundColor = 'rgba(255, 255, 255, 0.18)';
                }}
              >
                <span className="material-symbols-outlined text-[18px]">close</span>
              </button>

              <div className="flex items-center gap-4">
                <div
                  className="w-14 h-14 rounded-xl flex items-center justify-center flex-shrink-0"
                  style={{ backgroundColor: 'rgba(255, 255, 255, 0.18)' }}
                >
                  <span className="material-symbols-outlined text-[28px]">{m.icon}</span>
                </div>
                <div className="min-w-0">
                  <h2
                    id={`feature-modal-${m.id}-title`}
                    className="font-semibold text-2xl leading-tight"
                    style={{
                      fontFamily: 'var(--font-display)',
                      letterSpacing: '-0.01em',
                    }}
                  >
                    {m.display_name || m.title}
                  </h2>
                </div>
              </div>

              <p
                className="mt-4 text-sm opacity-95 leading-relaxed max-w-[60ch]"
                style={{ color: theme.inkOnPrimary }}
              >
                {m.one_liner}
              </p>
            </div>

            {/* Scrolling body — three flowing paragraphs, no bullet lists */}
            <div className="overflow-y-auto px-6 py-6 space-y-6 flex-1">
              {copy && (
                <>
                  <Section label={t('modal.what')} body={copy.what} accent={theme.primary} />
                  <Section label={t('modal.why')}  body={copy.why}  accent={theme.primary} />
                  <Section label={t('modal.does')} body={copy.does} accent={theme.primary} />
                  <Section label={t('modal.who')}  body={copy.who}  accent={theme.primary} />

                  {copy.examples?.length > 0 && (
                    <div>
                      <SectionLabel accent={theme.primary}>{t('modal.try')}</SectionLabel>
                      <div className="flex flex-wrap gap-2">
                        {copy.examples.map((q, i) => (
                          <button
                            key={i}
                            type="button"
                            onClick={() => onStart?.(q)}
                            className="text-xs px-3 py-1.5 rounded-full border transition-all text-left"
                            style={{
                              borderColor: `color-mix(in srgb, ${theme.primary} 30%, var(--color-border))`,
                              backgroundColor: 'var(--color-bg-tinted)',
                              color: 'var(--color-ink-primary)',
                              fontFamily: 'var(--font-mono)',
                            }}
                            onMouseEnter={(e) => {
                              e.currentTarget.style.backgroundColor =
                                `color-mix(in srgb, ${theme.primary} 10%, var(--color-bg-elevated))`;
                              e.currentTarget.style.borderColor = theme.primary;
                            }}
                            onMouseLeave={(e) => {
                              e.currentTarget.style.backgroundColor = 'var(--color-bg-tinted)';
                              e.currentTarget.style.borderColor = `color-mix(in srgb, ${theme.primary} 30%, var(--color-border))`;
                            }}
                          >
                            “{q}”
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                </>
              )}
            </div>

            {/* Sticky footer */}
            <div
              className="px-6 py-4 border-t flex items-center justify-end gap-3 flex-shrink-0"
              style={{
                borderColor: 'var(--color-border)',
                backgroundColor: 'var(--color-bg-elevated)',
              }}
            >
              <Button variant="secondary" size="md" onClick={onClose}>
                {t('modal.close')}
              </Button>
              <Button
                variant="primary"
                size="md"
                onClick={() => onStart?.()}
                iconRight="arrow_forward"
                style={{
                  backgroundColor: theme.primary,
                  color: theme.inkOnPrimary,
                }}
              >
                {t('modal.start')}
              </Button>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

function SectionLabel({ children, accent }) {
  return (
    <div
      className="text-[10px] font-bold uppercase tracking-[0.18em] mb-2"
      style={{ color: accent }}
    >
      {children}
    </div>
  );
}

function Section({ label, body, accent }) {
  if (!body) return null;
  return (
    <div>
      <SectionLabel accent={accent}>{label}</SectionLabel>
      <p
        className="text-[14.5px]"
        style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.7 }}
      >
        {body}
      </p>
    </div>
  );
}
