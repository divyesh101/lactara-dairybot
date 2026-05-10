import { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Button } from '../primitives';
import { PastureScene, BarnScene, MilkParlorScene } from './dairyArt';
import { useT } from '../../i18n';

/**
 * Hero section — full-bleed animated carousel + headline + CTA.
 *
 * Each slide is a hand-built SVG dairy scene (pasture / barn / parlour /
 * sunset herd) layered with a sky gradient, rolling hills, foreground
 * silhouettes — no abstract colour blobs. The slides cross-fade every
 * ~6 s and a slow Ken Burns zoom is applied so the page never feels
 * static. `prefers-reduced-motion` halts the autoplay and the zoom.
 */

// ---------------------------------------------------------------------------
// Slide deck. Each slide is a hand-composed SVG scene that EVOKES a stage
// of dairy farming. Order is loosely "morning herd → milking → parlour →
// barn → cooling → sunset" so the carousel walks the dairy day.
// ---------------------------------------------------------------------------
const HERO_SLIDES = [
  {
    id: 'morning-pasture',
    title: 'Dairy cattle grazing on green pasture at sunrise',
    Scene: PastureScene,
    sceneProps: {
      sky: '#FBE9D2', skyAccent: '#E8B86D',
      hillFar: '#A4B97A', hillMid: '#6E8447', pasture: '#5E7A3A',
      cow: '#3A2E26', cowSpot: '#FBF8F1',
    },
  },
  {
    id: 'milking-parlour',
    title: 'Modern stainless-steel milking parlour',
    Scene: MilkParlorScene,
  },
  {
    id: 'red-barn',
    title: 'Classic red barn at golden hour',
    Scene: BarnScene,
    sceneProps: {
      sky: '#FBE9D2', skyAccent: '#E8B86D',
      barn: '#A0522D', barnDark: '#7A3D1F',
      roof: '#3A2E26', field: '#8A9A5B',
    },
  },
  {
    id: 'midday-pasture',
    title: 'Holstein herd grazing at midday',
    Scene: PastureScene,
    sceneProps: {
      sky: '#EEF4F9', skyAccent: '#CFDDE8',
      hillFar: '#9FB174', hillMid: '#7A9450', pasture: '#5E7A3A',
      cow: '#1F1913', cowSpot: '#FFFDF7', sun: '#FFFDF7',
    },
  },
  {
    id: 'cool-storage',
    title: 'Cold-chain milk-storage hall',
    Scene: MilkParlorScene,
    sceneProps: {
      ambient: '#DDE5F0', ambientDark: '#3D5A80', floor: '#28384F',
      steel: '#E8EBEF', steelDark: '#7E8B98', drop: '#F5EFE6',
    },
  },
  {
    id: 'sunset-barn',
    title: 'Dairy farm at sunset',
    Scene: BarnScene,
    sceneProps: {
      sky: '#5D3A5A', skyAccent: '#B5651D',
      barn: '#5C2D14', barnDark: '#3A1A07',
      roof: '#1A0E08', field: '#3F5026', silo: '#9B8A6F',
    },
  },
];

const SLIDE_DURATION_MS = 6000;

export default function HeroSection({ onStart, stats }) {
  const t = useT();
  const total = stats?.total_chunks ?? '—';
  const mods  = stats?.modules_count ?? 9;
  const calcs = stats?.calculators_count ?? 6;

  const [activeIdx, setActiveIdx] = useState(0);
  const reducedMotion =
    typeof window !== 'undefined' &&
    window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

  // Auto-advance the carousel. Skipped under reduced-motion so the page
  // doesn't shift for users who asked for stillness.
  useEffect(() => {
    if (reducedMotion) return;
    const t = setInterval(() => {
      setActiveIdx((i) => (i + 1) % HERO_SLIDES.length);
    }, SLIDE_DURATION_MS);
    return () => clearInterval(t);
  }, [reducedMotion]);

  return (
    <section
      id="top"
      className="relative min-h-[88vh] w-full overflow-hidden flex items-center"
    >
      {/* Animated background carousel — each slide is a composed SVG
          dairy scene (pasture / barn / parlour / sunset herd). */}
      <div className="absolute inset-0 -z-10" aria-hidden>
        <AnimatePresence>
          <motion.div
            key={HERO_SLIDES[activeIdx].id}
            className="absolute inset-0"
            initial={{ opacity: 0, scale: 1 }}
            animate={{ opacity: 1, scale: reducedMotion ? 1 : 1.08 }}
            exit={{ opacity: 0 }}
            transition={{
              opacity: { duration: 1.6, ease: 'easeInOut' },
              scale:   { duration: SLIDE_DURATION_MS / 1000, ease: 'linear' },
            }}
          >
            <SlideArtwork slide={HERO_SLIDES[activeIdx]} />
          </motion.div>
        </AnimatePresence>

        {/* Dark gradient overlay so foreground text stays AA-legible.
            Slightly stronger at the bottom where the headline sits. */}
        <div
          className="absolute inset-0"
          style={{
            background:
              'linear-gradient(180deg, rgba(58,46,38,0.35) 0%, rgba(58,46,38,0.45) 55%, rgba(58,46,38,0.65) 100%)',
          }}
        />
      </div>

      {/* Foreground content */}
      <div className="relative w-full max-w-6xl mx-auto px-6 py-24 md:py-32">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, ease: 'easeOut' }}
          className="max-w-3xl"
        >
          <div
            className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium backdrop-blur-md"
            style={{
              backgroundColor: 'rgba(245, 239, 230, 0.18)',
              color: '#FAF3E0',
              border: '1px solid rgba(245, 239, 230, 0.28)',
            }}
          >
            <span
              className="w-1.5 h-1.5 rounded-full"
              style={{ backgroundColor: '#D4A24C' }}
              aria-hidden
            />
            B.Tech project · IIT Kharagpur · Agricultural &amp; Food Engineering
          </div>

          <h1
            className="mt-6 leading-[1.05] tracking-tight"
            style={{
              fontFamily: 'var(--font-display)',
              fontSize: 'clamp(2.5rem, 5.5vw, 4.5rem)',
              color: '#FFFFFF',
              textShadow: '0 2px 24px rgba(0,0,0,0.25)',
            }}
          >
            {t('hero.line1')}<br />
            <span style={{ color: '#A4D6EE' }}>{t('hero.line2')}</span>
          </h1>

          <p
            className="mt-6 max-w-[60ch] text-lg md:text-xl"
            style={{
              color: '#EAF2F8',
              lineHeight: 1.55,
              textShadow: '0 1px 12px rgba(0,0,0,0.2)',
            }}
          >
            {t('hero.body')}
          </p>

          <div className="mt-10 flex flex-wrap gap-3">
            <Button
              variant="primary"
              size="lg"
              onClick={() => onStart()}
              iconRight="arrow_forward"
            >
              {t('hero.cta_primary')}
            </Button>
            <Button
              variant="secondary"
              size="lg"
              className="hero-secondary-light"
              onClick={() =>
                document
                  .getElementById('how-it-works')
                  ?.scrollIntoView({ behavior: 'smooth' })
              }
            >
              {t('hero.cta_secondary')}
            </Button>
          </div>

          {stats && (
            <div className="mt-12 grid grid-cols-3 gap-8 max-w-md">
              <Stat value={total.toLocaleString?.() ?? total} label={t('hero.stat.indexed')} />
              <Stat value={mods} label={t('hero.stat.specialists')} />
              <Stat value={calcs} label={t('hero.stat.calc')} />
            </div>
          )}
        </motion.div>

        {/* Slide indicator dots — bottom-left, low-key. */}
        <div
          className="absolute bottom-8 left-1/2 -translate-x-1/2 flex items-center gap-2"
          role="tablist"
          aria-label="Hero slide selector"
        >
          {HERO_SLIDES.map((s, i) => (
            <button
              key={s.id}
              role="tab"
              aria-selected={i === activeIdx}
              aria-label={`Show: ${s.title}`}
              onClick={() => setActiveIdx(i)}
              className="transition-all"
              style={{
                width: i === activeIdx ? 28 : 8,
                height: 8,
                borderRadius: 999,
                backgroundColor:
                  i === activeIdx ? '#E8B86D' : 'rgba(245, 239, 230, 0.5)',
                cursor: 'pointer',
                border: 'none',
              }}
            />
          ))}
        </div>
      </div>

      {/* Scoped style for the secondary CTA — light-on-dark variant only
          inside the hero. Avoids polluting the global .btn-v2 styles. */}
      <style>{`
        .hero-secondary-light.btn-v2.variant-secondary {
          background-color: rgba(245, 239, 230, 0.10);
          color: #FBF8F1;
          border-color: rgba(245, 239, 230, 0.45);
          backdrop-filter: blur(8px);
        }
        .hero-secondary-light.btn-v2.variant-secondary:hover {
          background-color: rgba(245, 239, 230, 0.18);
          border-color: rgba(245, 239, 230, 0.70);
        }
      `}</style>
    </section>
  );
}

// ---------------------------------------------------------------------------
// SlideArtwork — render whichever scene the slide declares.
// Real photos can be swapped in by passing `image: '/path.jpg'` on a slide.
// ---------------------------------------------------------------------------
function SlideArtwork({ slide }) {
  if (slide.image) {
    return (
      <img
        src={slide.image}
        alt=""
        className="w-full h-full object-cover"
        loading="lazy"
      />
    );
  }
  const Scene = slide.Scene;
  if (!Scene) return null;
  return <Scene {...(slide.sceneProps || {})} />;
}

function Stat({ value, label }) {
  return (
    <div>
      <div
        className="font-semibold text-3xl"
        style={{
          fontFamily: 'var(--font-display)',
          color: '#FBF8F1',
          textShadow: '0 1px 8px rgba(0,0,0,0.25)',
        }}
      >
        {value ?? '—'}
      </div>
      <div
        className="text-[11px] uppercase tracking-[0.18em] mt-2"
        style={{ color: '#E5DACB' }}
      >
        {label}
      </div>
    </div>
  );
}

