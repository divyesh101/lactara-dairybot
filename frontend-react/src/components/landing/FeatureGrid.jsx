import { useState } from 'react';
import { motion } from 'framer-motion';
import FeatureCard from './FeatureCard';
import FeatureModal from './FeatureModal';
import { useT } from '../../i18n';

/**
 * <FeatureGrid modules sectionCounts onPick />
 *
 * 9 specialist tiles + a 10th "Auto-route" tile.
 *
 * Responsive grid: 1 column on mobile, 2 on tablet, 3 on desktop.
 * Stagger-fade as the section enters the viewport.
 */
const FALLBACK = [
  { id: 'A', display_name: 'Herd & Welfare Advisor',         icon: 'pets',                     accent: '#2C8E78', one_liner: 'Cattle raising, breeding, calf rearing, animal health.', calculators: ['scc_severity'], starter_prompts: [] },
  { id: 'B', display_name: 'Nutrition & Fodder Specialist',  icon: 'grass',                    accent: '#6FA34B', one_liner: 'Ration balancing, feed, silage, minerals.', calculators: ['feed_ration'], starter_prompts: [] },
  { id: 'C', display_name: 'Milking & Hygiene Specialist',   icon: 'water_drop',               accent: '#3F9CC3', one_liner: 'Milking parlor, teat health, SCC, clean milk.', calculators: ['scc_severity'], starter_prompts: [] },
  { id: 'D', display_name: 'Cold Chain & Logistics Engineer',icon: 'ac_unit',                  accent: '#4A6FB5', one_liner: 'BMC, transit, temperature integrity.', calculators: ['cold_chain_risk'], starter_prompts: [] },
  { id: 'E', display_name: 'Dairy Process Engineer',         icon: 'precision_manufacturing',  accent: '#B0712E', one_liner: 'Pasteurization, separation, fermentation, CIP.', calculators: ['pasteurization_eq', 'cip_cycle'], starter_prompts: [] },
  { id: 'F', display_name: 'Quality & Food Safety Officer',  icon: 'science',                  accent: '#9C4F8E', one_liner: 'Adulteration tests, FSSAI/BIS, HACCP.', calculators: ['adulteration_test_selector'], starter_prompts: [] },
  { id: 'G', display_name: 'Packaging & Distribution Lead',  icon: 'inventory_2',              accent: '#C77700', one_liner: 'Aseptic packaging, shelf life, retail cold chain.', calculators: [], starter_prompts: [] },
  { id: 'H', display_name: 'Sustainability & By-products',   icon: 'eco',                      accent: '#4F8C3D', one_liner: 'Whey, biogas, effluent, footprint.', calculators: [], starter_prompts: [] },
  { id: 'I', display_name: 'Breeding & Reproduction',        icon: 'family_restroom',          accent: '#B95F8A', one_liner: 'Heat detection, AI, gestation, calving.', calculators: [], starter_prompts: [] },
];

export default function FeatureGrid({ modules = [], sectionCounts = {}, onPick }) {
  const list = modules.length ? modules : FALLBACK;
  const t = useT();
  // Single shared modal at the grid level. Click "Learn more" on any
  // card → set this to that module → modal animates in. Closing or
  // clicking "Start chat" inside the modal clears it.
  const [activeFeature, setActiveFeature] = useState(null);

  return (
    <section
      id="features"
      className="py-20 md:py-28"
      style={{ backgroundColor: 'var(--color-bg-tinted)' }}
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
            {t('sec3.eyebrow')}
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
            {t('sec3.title')}
          </h2>
          <p
            className="mt-6 text-base md:text-lg"
            style={{
              color: 'var(--color-ink-secondary)',
              lineHeight: 1.7,
              maxWidth: '70ch',
            }}
          >
            {t('sec3.body')}
          </p>
        </motion.div>

        <motion.div
          className="mt-12 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5"
          initial="hidden"
          whileInView="show"
          viewport={{ once: true, margin: '-80px' }}
          variants={{
            hidden: {},
            show:   { transition: { staggerChildren: 0.06, delayChildren: 0.05 } },
          }}
        >
          {list.map((m) => (
            <motion.div
              key={m.id}
              variants={{
                hidden: { opacity: 0, y: 18 },
                show:   { opacity: 1, y: 0, transition: { duration: 0.45, ease: 'easeOut' } },
              }}
            >
              <FeatureCard
                module={m}
                onLearnMore={(mod) => setActiveFeature(mod)}
                onOpen={() => onPick?.(m.id)}
              />
            </motion.div>
          ))}

        </motion.div>
      </div>

      {/* Single shared "Learn more" modal — rendered at section level so
          it overlays the whole viewport, not just one card. */}
      <FeatureModal
        module={activeFeature}
        onClose={() => setActiveFeature(null)}
        onStart={() => {
          // Either start chat with this specialist pinned, or with a
          // pre-filled sample question if the user clicked one of the
          // example chips. Caller decides via onPick — we just close
          // the modal and route through.
          const id = activeFeature?.id;
          setActiveFeature(null);
          if (id) onPick?.(id);
        }}
      />
    </section>
  );
}
