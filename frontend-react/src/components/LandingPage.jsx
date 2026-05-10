import { useEffect, useRef, useState } from 'react';
import Nav             from './landing/Nav';
import HeroSection     from './landing/HeroSection';
import AboutHighlights from './landing/AboutHighlights';
import DairyJourney    from './landing/DairyJourney';
import FeatureGrid     from './landing/FeatureGrid';
import HowItWorks      from './landing/HowItWorks';
import Footer          from './landing/Footer';
import IntroPopup      from './landing/IntroPopup';
import { Callout }     from './primitives';
import { PastureWave, BarnSkyline } from './landing/dairyArt';

/**
 * Landing-page shell — four scrolling sections plus hero.
 *
 *   Hero       full-bleed dairy carousel + headline + CTA
 *   Section 1  "What is DairyBot?" — paragraph intro + 4 flashcards
 *   Section 2  "Dairy journey, end to end" — 9 stages + entrepreneurship
 *              opportunity for each
 *   Section 3  "Nine specialists, one assistant" — symmetric 3×3 grid;
 *              Learn-more popup carries detailed paragraph descriptions
 *   Section 4  "How it works" — five-step layered RAG pipeline
 *
 * Removed by spec: WhyNotGeneric (the "honest pitch" panel),
 * ResearchCredibility, SocialProof. The IntroPopup auto-mounts on the
 * first visit and offers an English / हिंदी language choice that
 * propagates to every `useT()` consumer.
 */
function useReveal() {
  const ref = useRef(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const obs = new IntersectionObserver(
      (entries) => {
        entries.forEach((e) => {
          if (e.isIntersecting) {
            e.target.classList.add('is-visible');
            obs.unobserve(e.target);
          }
        });
      },
      { threshold: 0.12, rootMargin: '0px 0px -60px 0px' }
    );
    el.querySelectorAll('.reveal').forEach((n) => obs.observe(n));
    return () => obs.disconnect();
  }, []);
  return ref;
}

export default function LandingPage({ onStart, modules = [], stats }) {
  const rootRef = useReveal();
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 16);
    window.addEventListener('scroll', onScroll);
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  return (
    <div
      ref={rootRef}
      className="min-h-screen w-full overflow-x-hidden"
      style={{
        backgroundColor: 'var(--color-bg-primary)',
        color: 'var(--color-ink-primary)',
      }}
    >
      {/* First-visit welcome + language picker. Self-mounts/unmounts. */}
      <IntroPopup />

      <Nav scrolled={scrolled} onStart={() => onStart()} />

      <HeroSection onStart={onStart} stats={stats} />

      {/* Hero → Section 1 transition */}
      <div style={{ marginTop: -1 }}>
        <PastureWave fill="var(--color-bg-elevated)" height={80} />
      </div>

      {/* SECTION 1 — What is DairyBot? */}
      <AboutHighlights />

      {/* Section 1 → Section 2 transition */}
      <PastureWave fill="var(--color-bg-primary)" flip height={64} />

      {/* SECTION 2 — Dairy journey + entrepreneurship scope */}
      <DairyJourney onPick={onStart} />

      {/* Section 2 → Section 3 transition */}
      <PastureWave fill="var(--color-bg-tinted)" height={64} />

      {/* SECTION 3 — Nine specialists in symmetric 3×3 grid */}
      <FeatureGrid modules={modules} onPick={onStart} />

      {/* Section 3 → Section 4 transition */}
      <PastureWave fill="var(--color-bg-primary)" flip height={64} />

      {/* SECTION 4 — How it works (layered RAG pipeline) */}
      <HowItWorks />

      {/* Safety statement — top-of-mind for any review audience. */}
      <section className="py-16 md:py-20" style={{ backgroundColor: 'var(--color-bg-elevated)' }}>
        <div className="max-w-5xl mx-auto px-6">
          <div className="reveal">
            <Callout tone="warning" title="Safety statement">
              DairyBot is a decision-support tool built for educational and
              research use. It <strong>does not diagnose, prescribe, or
              replace clinical examination</strong> by a registered
              veterinarian. It is <strong>not</strong> a substitute for
              FSSAI / BIS / Codex compliance work performed by a qualified
              food-safety officer. Always verify against your local SOP
              and standards before acting on any output.
            </Callout>
          </div>
        </div>
      </section>

      <AboutSection />

      <div
        aria-hidden
        style={{ backgroundColor: 'var(--color-bg-tinted)', paddingTop: 16 }}
      >
        <BarnSkyline fill="var(--color-brand-primary)" height={110} />
      </div>

      <Footer />
    </div>
  );
}

/* About — kept inline because it's small and project-specific */
function AboutSection() {
  const stack = [
    'React 19', 'Vite 5', 'Tailwind 4', 'react-router 6',
    'FastAPI', 'Python 3.10', 'Chroma 0.5', 'BAAI/bge-large-en-v1.5',
    'Groq · llama-3.3-70b', 'Mistral · pixtral-12b', 'Mistral · large',
    'Whisper-large-v3-turbo',
  ];

  return (
    <section
      id="about-project"
      className="py-20 md:py-28"
      style={{ backgroundColor: 'var(--color-bg-tinted)' }}
    >
      <div className="max-w-5xl mx-auto px-6">
        <div className="reveal max-w-3xl">
          <div
            className="text-xs font-bold uppercase tracking-[0.22em] mb-3"
            style={{ color: 'var(--color-brand-primary)' }}
          >
            About the project
          </div>
          <h2
            style={{
              fontFamily: 'var(--font-display)',
              fontSize: 'clamp(1.875rem, 3vw, 2.5rem)',
              color: 'var(--color-ink-primary)',
              letterSpacing: '-0.015em',
            }}
          >
            Built at IIT Kharagpur.
          </h2>
          <p
            className="mt-4 text-base md:text-lg"
            style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.6 }}
          >
            B.Tech project, Department of Agricultural &amp; Food Engineering.
          </p>
        </div>

        <div className="mt-10 grid md:grid-cols-2 gap-4">
          <div
            className="reveal rounded-xl p-6 border"
            style={{ backgroundColor: 'var(--color-bg-elevated)', borderColor: 'var(--color-border)' }}
          >
            <div
              className="text-xs font-bold uppercase tracking-wider mb-3"
              style={{ color: 'var(--color-brand-primary)' }}
            >
              Developer
            </div>
            <div
              className="font-semibold text-lg"
              style={{ fontFamily: 'var(--font-display)', color: 'var(--color-ink-primary)' }}
            >
              Divyesh V. Jawkhede
            </div>
            <div className="font-mono text-xs mt-1" style={{ color: 'var(--color-ink-muted)' }}>22AG36027</div>
            <p className="text-sm mt-3" style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.6 }}>
              Lead developer — backend pipeline, RAG architecture, frontend.
            </p>
          </div>
          <div
            className="reveal rounded-xl p-6 border"
            style={{ backgroundColor: 'var(--color-bg-elevated)', borderColor: 'var(--color-border)' }}
          >
            <div
              className="text-xs font-bold uppercase tracking-wider mb-3"
              style={{ color: 'var(--color-brand-primary)' }}
            >
              Supervisor
            </div>
            <div
              className="font-semibold text-lg"
              style={{ fontFamily: 'var(--font-display)', color: 'var(--color-ink-primary)' }}
            >
              Prof. Brajesh Kumar Panda
            </div>
            <p className="text-sm mt-3" style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.6 }}>
              Project guide — domain mentorship, scientific direction, review.
            </p>
          </div>
        </div>

        <div className="mt-10 reveal">
          <div
            className="text-xs font-bold uppercase tracking-wider mb-3"
            style={{ color: 'var(--color-ink-muted)' }}
          >
            Tech stack
          </div>
          <div className="flex flex-wrap gap-2">
            {stack.map((s) => (
              <span
                key={s}
                className="text-xs font-mono px-2.5 py-1 rounded-md border"
                style={{
                  borderColor: 'var(--color-border)',
                  backgroundColor: 'var(--color-bg-elevated)',
                  color: 'var(--color-ink-secondary)',
                }}
              >
                {s}
              </span>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
