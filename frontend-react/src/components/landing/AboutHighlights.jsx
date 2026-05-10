import { motion } from 'framer-motion';
import { useT } from '../../i18n';

/**
 * Section 1 — "What is DairyBot?"
 *
 * Replaces the old highlight grid. Now lead with the word the user
 * actually typed: an eyebrow ("Section 1"), a heading ("What is
 * DairyBot?"), one detailed paragraph that explains the system in
 * plain language, and four supporting flashcards underneath.
 *
 * All copy is i18n'd via `useT()` so a Hindi visitor sees Hindi.
 */

const HIGHLIGHTS = [
  { icon: 'auto_awesome', titleKey: 'sec1.card1.title', bodyKey: 'sec1.card1.body' },
  { icon: 'verified',     titleKey: 'sec1.card2.title', bodyKey: 'sec1.card2.body' },
  { icon: 'fact_check',   titleKey: 'sec1.card3.title', bodyKey: 'sec1.card3.body' },
  { icon: 'shield',       titleKey: 'sec1.card4.title', bodyKey: 'sec1.card4.body' },
];

export default function AboutHighlights() {
  const t = useT();
  return (
    <section
      id="about"
      className="py-20 md:py-28"
      style={{ backgroundColor: 'var(--color-bg-elevated)' }}
    >
      <div className="max-w-5xl mx-auto px-6">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: '-80px' }}
          transition={{ duration: 0.6, ease: 'easeOut' }}
          className="max-w-3xl"
        >
          <div
            className="text-xs font-bold uppercase tracking-[0.22em] mb-3"
            style={{ color: 'var(--color-brand-primary)' }}
          >
            {t('sec1.eyebrow')}
          </div>
          <h2
            className="leading-[1.1]"
            style={{
              fontFamily: 'var(--font-display)',
              fontSize: 'clamp(2rem, 3.5vw, 3rem)',
              color: 'var(--color-ink-primary)',
              letterSpacing: '-0.015em',
            }}
          >
            {t('sec1.title')}
          </h2>
          <p
            className="mt-6 text-base md:text-lg"
            style={{
              color: 'var(--color-ink-secondary)',
              lineHeight: 1.7,
              maxWidth: '70ch',
            }}
          >
            {t('sec1.body')}
          </p>
        </motion.div>

        <motion.div
          className="mt-14 grid sm:grid-cols-2 lg:grid-cols-4 gap-4"
          initial="hidden"
          whileInView="show"
          viewport={{ once: true, margin: '-60px' }}
          variants={{
            hidden: {},
            show:   { transition: { staggerChildren: 0.08, delayChildren: 0.1 } },
          }}
        >
          {HIGHLIGHTS.map((h) => (
            <motion.article
              key={h.titleKey}
              variants={{
                hidden: { opacity: 0, y: 18 },
                show:   { opacity: 1, y: 0,  transition: { duration: 0.5, ease: 'easeOut' } },
              }}
              whileHover={{ y: -6 }}
              transition={{ type: 'spring', stiffness: 320, damping: 22 }}
              className="rounded-2xl p-6 border h-full flex flex-col"
              style={{
                backgroundColor: 'var(--color-bg-primary)',
                borderColor: 'var(--color-border)',
              }}
            >
              <div
                className="w-12 h-12 rounded-xl flex items-center justify-center mb-5"
                style={{
                  backgroundColor: 'var(--color-brand-soft)',
                  color: 'var(--color-brand-primary)',
                }}
                aria-hidden
              >
                <span className="material-symbols-outlined text-[24px]">{h.icon}</span>
              </div>
              <h3
                className="font-semibold text-lg mb-2"
                style={{
                  fontFamily: 'var(--font-display)',
                  color: 'var(--color-ink-primary)',
                  letterSpacing: '-0.005em',
                }}
              >
                {t(h.titleKey)}
              </h3>
              <p
                className="text-sm flex-1"
                style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.6 }}
              >
                {t(h.bodyKey)}
              </p>
            </motion.article>
          ))}
        </motion.div>
      </div>
    </section>
  );
}
