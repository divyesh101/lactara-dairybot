import { motion } from 'framer-motion';
import { useT } from '../../i18n';
import { getFeatureTheme } from '../../themes';

/**
 * Section 2 — "The dairy journey, end to end".
 *
 * Replaces the old StagesTimeline. Each of the nine stages gets:
 *   - icon + display name
 *   - one-paragraph description of what happens at this stage
 *   - "Entrepreneur opportunity" line (the spec called this out)
 * Click anywhere on a stage card to start a chat with that specialist
 * pinned. Visually we lay them out as a 3-column journey on desktop,
 * 1-column on mobile, so it reads top-to-bottom or left-to-right.
 *
 * The deeper writeup intentionally lives HERE (not in featureCopy.js)
 * because section 2 is the educational deep-dive on the dairy chain;
 * section 3 is the bot showcase. They serve different audiences.
 */

// Per-stage detailed prose. Keys mirror the module ids (A..I) so the
// theme colors auto-match.
const STAGES = [
  {
    id: 'A',
    icon: 'pets',
    title: 'Herd & welfare',
    body:
      'The starting point of every dairy operation. How comfortable, healthy, and well-bred your animals are sets a hard ceiling on milk yield, fertility, and farm profitability. Welfare is upstream of every other stage — a stressed cow simply cannot produce safe, abundant milk.',
    scope:
      'Smallholder farms (5-20 cows), commercial dairies, premium A2-milk operations, breeding farms supplying genetics to cooperatives.',
  },
  {
    id: 'B',
    icon: 'grass',
    title: 'Feed & nutrition',
    body:
      'Feed is the single largest cost on a dairy farm and the dominant lever on yield, milk fat, and reproductive performance. Balanced rations match a cow\'s dry-matter intake against her energy, protein, mineral, and water needs — and adjust season by season as fodder availability changes.',
    scope:
      'TMR (total mixed ration) feed-mill operators, silage-bunker contractors, mineral-mix and concentrate brands, fodder-seed suppliers.',
  },
  {
    id: 'C',
    icon: 'water_drop',
    title: 'Milking & hygiene',
    body:
      'Hygiene at the udder is the difference between Grade-A milk and a bulk-tank rejection. The milking routine — pre-strip, pre-dip, dry, attach, post-dip — and parlour sanitation directly drive somatic-cell-count, mastitis incidence, and the price your milk fetches.',
    scope:
      'Mobile milking-machine service contractors, teat-dip / sanitation suppliers, somatic-cell-count testing labs, parlour design consultancies.',
  },
  {
    id: 'D',
    icon: 'ac_unit',
    title: 'Cold chain & logistics',
    body:
      'Every hour above 4 °C doubles bacterial load. The cold chain runs from a farm-gate Bulk Milk Cooler through insulated tankers to the processing plant — and a single warm hour anywhere along that path turns a saleable batch into spoilage.',
    scope:
      'BMC manufacturers, insulated-tanker fleet operators, last-mile cooperative procurement aggregators, IoT temperature-monitoring services.',
  },
  {
    id: 'E',
    icon: 'precision_manufacturing',
    title: 'Processing & engineering',
    body:
      'Where raw milk becomes the products you actually buy: pasteurised milk, skim and standardised milk, butter, ghee, paneer, cheese, yoghurt, ice-cream, milk powder. Process design — pasteurisation D/Z values, homogenisation pressure, separator RPM, CIP cycles — dictates microbial safety, shelf life, and energy cost.',
    scope:
      'Mini and modular dairy plants, paneer / ghee / khoya start-ups, specialty-cheese makers, milk-powder export operations, plant-engineering consultants.',
  },
  {
    id: 'F',
    icon: 'science',
    title: 'Quality & food safety',
    body:
      'The compliance backbone: adulteration screening, microbial testing, FSSAI / BIS / Codex compliance, HACCP planning, hygiene audits. Failing a regulatory test costs more than the entire QC budget — and standards change often enough that a six-month-old SOP is already stale.',
    scope:
      'FSSAI-licensed third-party labs, food-safety auditing firms, traceability-software providers, HACCP consultancies, milk-adulteration test-kit makers.',
  },
  {
    id: 'G',
    icon: 'inventory_2',
    title: 'Packaging & distribution',
    body:
      'A perfectly safe pack with a bad label or wrong shelf-life statement still gets pulled. Packaging is the customer-facing edge of food safety — material choice (Tetra, HDPE, glass), labelling rules, and cold-chain integrity at retail all decide whether your product reaches the consumer in good shape.',
    scope:
      'Aseptic and flexible-packaging converters, cold-chain logistics startups, D2C dairy brands, retail private-label co-packers.',
  },
  {
    id: 'H',
    icon: 'eco',
    title: 'Sustainability & by-products',
    body:
      'Sustainability is no longer optional — buyers and regulators increasingly demand evidence of low-emission, circular dairy operations. Whey utilisation, biogas, manure management, water and energy efficiency, and effluent treatment are not just compliance: they are revenue lines.',
    scope:
      'Whey-protein and -drink processors, biogas-digester EPCs, dairy-effluent ETP designers, carbon-credit aggregators, organic-fertiliser manufacturers.',
  },
  {
    id: 'I',
    icon: 'family_restroom',
    title: 'Breeding & reproduction',
    body:
      'Calving interval is the financial heartbeat of a dairy herd. A 30-day slip in conception costs roughly the same as one cow\'s monthly milk yield. Heat detection, optimal AI timing, gestation tracking, calving care, and fertility records are the unglamorous routines that decide whether a herd is profitable.',
    scope:
      'AI-technician services, fixed-time-AI protocols, semen-distribution agencies, oestrus-detection IoT, embryo-transfer services.',
  },
];

export default function DairyJourney({ onPick }) {
  const t = useT();

  return (
    <section
      id="journey"
      className="py-20 md:py-28"
      style={{ backgroundColor: 'var(--color-bg-primary)' }}
    >
      <div className="max-w-6xl mx-auto px-6">
        {/* Header */}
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
            {t('sec2.eyebrow')}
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
            {t('sec2.title')}
          </h2>
          <p
            className="mt-6 text-base md:text-lg"
            style={{
              color: 'var(--color-ink-secondary)',
              lineHeight: 1.7,
              maxWidth: '72ch',
            }}
          >
            {t('sec2.body')}
          </p>
          <div
            className="mt-3 text-xs font-medium"
            style={{ color: 'var(--color-ink-muted)' }}
          >
            {t('sec2.click_help')}
          </div>
        </motion.div>

        {/* Stage grid */}
        <motion.ol
          className="mt-12 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5"
          initial="hidden"
          whileInView="show"
          viewport={{ once: true, margin: '-60px' }}
          variants={{
            hidden: {},
            show:   { transition: { staggerChildren: 0.06, delayChildren: 0.05 } },
          }}
        >
          {STAGES.map((s, i) => (
            <StageCard
              key={s.id}
              stage={s}
              index={i + 1}
              scopeLabel={t('sec2.scope')}
              onClick={() => onPick?.(s.id)}
            />
          ))}
        </motion.ol>
      </div>
    </section>
  );
}

function StageCard({ stage, index, scopeLabel, onClick }) {
  const theme = getFeatureTheme(stage.id);
  const accent = theme.primary;

  return (
    <motion.li
      variants={{
        hidden: { opacity: 0, y: 18 },
        show:   { opacity: 1, y: 0, transition: { duration: 0.45, ease: 'easeOut' } },
      }}
      whileHover={{ y: -4 }}
      transition={{ type: 'spring', stiffness: 320, damping: 22 }}
      className="rounded-2xl border h-full overflow-hidden cursor-pointer"
      style={{
        backgroundColor: 'var(--color-bg-elevated)',
        borderColor: 'var(--color-border)',
        boxShadow: 'var(--shadow-sm)',
        transition: 'border-color 240ms ease, box-shadow 240ms ease',
      }}
      onClick={onClick}
      onMouseEnter={(e) => {
        e.currentTarget.style.borderColor = accent;
        e.currentTarget.style.boxShadow = `0 12px 32px color-mix(in srgb, ${accent} 18%, transparent)`;
      }}
      onMouseLeave={(e) => {
        e.currentTarget.style.borderColor = 'var(--color-border)';
        e.currentTarget.style.boxShadow = 'var(--shadow-sm)';
      }}
    >
      <div
        className="px-5 pt-4 pb-3 flex items-center gap-3 border-b"
        style={{
          borderColor: 'var(--color-border)',
          backgroundColor: `color-mix(in srgb, ${accent} 8%, transparent)`,
        }}
      >
        <span
          className="font-mono font-bold text-sm flex-shrink-0 w-8 h-8 rounded-md flex items-center justify-center"
          style={{
            backgroundColor: 'var(--color-bg-elevated)',
            color: accent,
            border: `1.5px solid ${accent}`,
          }}
        >
          {String(index).padStart(2, '0')}
        </span>
        <div
          className="w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0"
          style={{
            backgroundColor: `color-mix(in srgb, ${accent} 16%, transparent)`,
            color: accent,
          }}
          aria-hidden
        >
          <span className="material-symbols-outlined text-[22px]">{stage.icon}</span>
        </div>
        <h3
          className="font-semibold text-base flex-1 leading-tight"
          style={{
            fontFamily: 'var(--font-display)',
            color: 'var(--color-ink-primary)',
          }}
        >
          {stage.title}
        </h3>
      </div>

      <div className="px-5 py-4">
        <p
          className="text-sm"
          style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.6 }}
        >
          {stage.body}
        </p>

        <div
          className="mt-4 pt-3 border-t"
          style={{ borderColor: 'var(--color-border)' }}
        >
          <div
            className="text-[10px] font-bold uppercase tracking-[0.18em] mb-1"
            style={{ color: accent }}
          >
            {scopeLabel}
          </div>
          <p
            className="text-[12.5px]"
            style={{ color: 'var(--color-ink-muted)', lineHeight: 1.55 }}
          >
            {stage.scope}
          </p>
        </div>
      </div>
    </motion.li>
  );
}
