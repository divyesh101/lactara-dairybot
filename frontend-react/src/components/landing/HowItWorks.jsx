import { motion, useInView } from 'framer-motion';
import { useRef } from 'react';
import InteractiveFlowDiagram from '../InteractiveFlowDiagram';
import { useT } from '../../i18n';

/**
 * HowItWorks
 *
 * Five-step explanation of the layered RAG architecture, in plain language
 * for a non-engineering reader. The numbered nodes on the timeline are
 * connected by a horizontal line on desktop / vertical line on mobile;
 * the line draws itself in once the section enters the viewport.
 *
 * Below the timeline we keep the existing InteractiveFlowDiagram for the
 * engineering-leaning audience that wants to see the actual pipeline.
 */
const STEP_KEYS = [
  { n: '01', icon: 'route',           titleKey: 'sec4.s1.title', bodyKey: 'sec4.s1.body' },
  { n: '02', icon: 'inventory',       titleKey: 'sec4.s2.title', bodyKey: 'sec4.s2.body' },
  { n: '03', icon: 'tune',            titleKey: 'sec4.s3.title', bodyKey: 'sec4.s3.body' },
  { n: '04', icon: 'travel_explore',  titleKey: 'sec4.s4.title', bodyKey: 'sec4.s4.body' },
  { n: '05', icon: 'verified',        titleKey: 'sec4.s5.title', bodyKey: 'sec4.s5.body' },
];

export default function HowItWorks() {
  const t = useT();
  const STEPS = STEP_KEYS.map((s) => ({
    n: s.n, icon: s.icon, title: t(s.titleKey), body: t(s.bodyKey),
  }));
  const sectionRef = useRef(null);
  const inView = useInView(sectionRef, { once: true, margin: '-80px' });

  return (
    <section
      id="how-it-works"
      className="py-20 md:py-28"
      style={{ backgroundColor: 'var(--color-bg-primary)' }}
      ref={sectionRef}
    >
      <div className="max-w-6xl mx-auto px-6">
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
            {t('sec4.eyebrow')}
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
            {t('sec4.title')}
          </h2>
          <p
            className="mt-4 text-base md:text-lg max-w-[70ch]"
            style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.7 }}
          >
            {t('sec4.body')}
          </p>
        </motion.div>

        {/* Timeline. Horizontal on desktop, vertical on mobile. */}
        <div className="mt-16 relative">
          {/* Animated connector line — draws in once the section is visible. */}
          <motion.div
            className="hidden md:block absolute top-7 left-[6%] right-[6%] h-0.5 origin-left"
            style={{
              backgroundColor: 'color-mix(in srgb, var(--color-brand-primary) 35%, transparent)',
            }}
            initial={{ scaleX: 0 }}
            animate={inView ? { scaleX: 1 } : { scaleX: 0 }}
            transition={{ duration: 1.2, ease: 'easeOut', delay: 0.2 }}
          />
          <motion.div
            className="md:hidden absolute left-7 top-[6%] bottom-[6%] w-0.5 origin-top"
            style={{
              backgroundColor: 'color-mix(in srgb, var(--color-brand-primary) 35%, transparent)',
            }}
            initial={{ scaleY: 0 }}
            animate={inView ? { scaleY: 1 } : { scaleY: 0 }}
            transition={{ duration: 1.2, ease: 'easeOut', delay: 0.2 }}
          />

          <motion.ol
            className="grid md:grid-cols-5 gap-6 md:gap-4"
            initial="hidden"
            whileInView="show"
            viewport={{ once: true, margin: '-60px' }}
            variants={{
              hidden: {},
              show:   { transition: { staggerChildren: 0.12, delayChildren: 0.15 } },
            }}
          >
            {STEPS.map((s) => (
              <motion.li
                key={s.n}
                variants={{
                  hidden: { opacity: 0, y: 20 },
                  show:   { opacity: 1, y: 0, transition: { duration: 0.5, ease: 'easeOut' } },
                }}
                className="relative pl-20 md:pl-0 md:text-center"
              >
                {/* Step node — circle with number. */}
                <div
                  className="absolute md:relative left-0 md:left-auto md:mx-auto top-0 md:top-auto w-14 h-14 rounded-full flex items-center justify-center font-mono font-bold"
                  style={{
                    backgroundColor: 'var(--color-bg-elevated)',
                    border: '2px solid var(--color-brand-primary)',
                    color: 'var(--color-brand-primary)',
                    boxShadow: 'var(--shadow-sm)',
                    fontSize: 14,
                  }}
                >
                  {s.n}
                </div>

                <div className="md:mt-4">
                  <div
                    className="md:mx-auto w-10 h-10 rounded-md flex items-center justify-center mb-3 md:mb-3"
                    style={{
                      backgroundColor: 'color-mix(in srgb, var(--color-accent) 18%, transparent)',
                      color: 'var(--color-brand-primary)',
                    }}
                    aria-hidden
                  >
                    <span className="material-symbols-outlined text-[20px]">{s.icon}</span>
                  </div>
                  <h3
                    className="font-semibold text-base mb-2"
                    style={{
                      fontFamily: 'var(--font-display)',
                      color: 'var(--color-ink-primary)',
                    }}
                  >
                    {s.title}
                  </h3>
                  <p
                    className="text-sm"
                    style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.55 }}
                  >
                    {s.body}
                  </p>
                </div>
              </motion.li>
            ))}
          </motion.ol>
        </div>

        {/* Engineering pipeline diagram — kept for the technical audience. */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: '-60px' }}
          transition={{ duration: 0.6, ease: 'easeOut', delay: 0.1 }}
          className="mt-20 rounded-2xl p-6 md:p-8 border"
          style={{
            backgroundColor: 'var(--color-bg-elevated)',
            borderColor: 'var(--color-border)',
            boxShadow: 'var(--shadow-sm)',
          }}
        >
          {/* Header now lives inside the diagram itself for tighter
              coupling between the heading and the clickable nodes. */}
          <InteractiveFlowDiagram />
        </motion.div>
      </div>
    </section>
  );
}
