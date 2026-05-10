import { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useT, setLang, getLang } from '../../i18n';

/**
 * <IntroPopup/>
 *
 * First-visit modal that introduces DairyBot and asks the user to pick
 * a language (English / हिंदी). Selection is persisted in localStorage
 * (`dairybot_lang_acked`); on subsequent visits the popup stays hidden.
 *
 * The component is self-mounted at the LandingPage root and unmounts
 * itself when the user dismisses it. Switching language fires a
 * `dairybot:lang` event so every `useT()` subscriber re-renders to the
 * chosen language.
 */
const ACK_KEY = 'dairybot_lang_acked';

export default function IntroPopup() {
  // Show only when no language ack has been recorded yet.
  const [open, setOpen] = useState(() => {
    if (typeof window === 'undefined') return false;
    return !window.localStorage?.getItem(ACK_KEY);
  });
  const t = useT();

  // ESC closes (defaults to English if user hits ESC without choosing).
  useEffect(() => {
    if (!open) return;
    const onKey = (e) => { if (e.key === 'Escape') accept(getLang()); };
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    window.addEventListener('keydown', onKey);
    return () => {
      window.removeEventListener('keydown', onKey);
      document.body.style.overflow = prevOverflow;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  const accept = (lang) => {
    setLang(lang);
    window.localStorage?.setItem(ACK_KEY, '1');
    setOpen(false);
  };

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          key="bg"
          className="fixed inset-0 z-[300] flex items-center justify-center p-4"
          style={{ backgroundColor: 'rgba(31, 51, 68, 0.55)' }}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.22 }}
          role="dialog"
          aria-modal="true"
          aria-labelledby="intro-popup-title"
        >
          <motion.div
            key="panel"
            className="w-full max-w-md rounded-2xl shadow-2xl overflow-hidden"
            initial={{ opacity: 0, scale: 0.94, y: 16 }}
            animate={{ opacity: 1, scale: 1,    y: 0 }}
            exit={{    opacity: 0, scale: 0.94, y: 16 }}
            transition={{ duration: 0.28, ease: 'easeOut' }}
            style={{
              backgroundColor: 'var(--color-bg-elevated)',
              border: '1px solid var(--color-border)',
            }}
          >
            {/* Header strip */}
            <div
              className="px-6 pt-6 pb-5 relative"
              style={{
                background: `linear-gradient(135deg, var(--color-brand-primary) 0%, var(--ag-sky-deep, var(--color-brand-hover)) 100%)`,
                color: '#FFFFFF',
              }}
            >
              <div className="flex items-center gap-3 mb-3">
                <div
                  className="w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0"
                  style={{ backgroundColor: 'rgba(255, 255, 255, 0.18)' }}
                >
                  <span className="material-symbols-outlined text-[26px]">agriculture</span>
                </div>
                <div className="font-semibold tracking-wider text-xs opacity-90 uppercase">
                  DairyBot
                </div>
              </div>

              <h2
                id="intro-popup-title"
                className="text-2xl font-semibold leading-tight"
                style={{ fontFamily: 'var(--font-display)' }}
              >
                {t('intro.welcome')}
              </h2>
              <p
                className="mt-3 text-sm leading-relaxed opacity-95"
                style={{ maxWidth: '32ch' }}
              >
                {t('intro.tagline')}
              </p>
            </div>

            {/* Language picker */}
            <div className="px-6 py-6">
              <div
                className="text-[11px] font-bold uppercase tracking-[0.18em] mb-3"
                style={{ color: 'var(--color-ink-muted)' }}
              >
                {t('intro.lang_q')}
              </div>
              <div className="grid grid-cols-2 gap-3">
                <LangButton label="English"  onClick={() => accept('en')} />
                <LangButton label="हिंदी"    onClick={() => accept('hi')} />
              </div>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

function LangButton({ label, onClick }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="rounded-xl border py-3 px-4 text-sm font-semibold transition-all"
      style={{
        backgroundColor: 'var(--color-bg-elevated)',
        borderColor: 'var(--color-border)',
        color: 'var(--color-ink-primary)',
      }}
      onMouseEnter={(e) => {
        e.currentTarget.style.borderColor = 'var(--color-brand-primary)';
        e.currentTarget.style.backgroundColor = 'var(--color-brand-soft)';
      }}
      onMouseLeave={(e) => {
        e.currentTarget.style.borderColor = 'var(--color-border)';
        e.currentTarget.style.backgroundColor = 'var(--color-bg-elevated)';
      }}
    >
      {label}
    </button>
  );
}
