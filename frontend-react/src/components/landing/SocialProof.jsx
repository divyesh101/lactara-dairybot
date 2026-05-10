/**
 * SocialProof — placeholder testimonials + "Trusted by" logos.
 * Easy to swap real quotes / logos later.
 */
const TESTIMONIALS = [
  {
    quote: 'The cited answers and the vet-referral safety layer make this the first dairy LLM I trust to put in front of an extension officer.',
    author: 'Field reviewer, dairy co-operative',
    role: 'Pilot tester',
  },
  {
    quote: 'Routing to specialists is the right abstraction — students can audit which corpus a given recommendation came from.',
    author: 'Faculty reviewer',
    role: 'IIT Kharagpur · AgFE',
  },
  {
    quote: 'The Pasteurization Equivalence calculator alone is worth showing in lab demos.',
    author: 'PhD scholar',
    role: 'Dairy Engineering',
  },
];

const LOGOS = [
  { label: 'IIT Kharagpur',          icon: 'school' },
  { label: 'NDDB (placeholder)',     icon: 'co_present' },
  { label: 'NDRI (placeholder)',     icon: 'biotech' },
  { label: 'FSSAI (placeholder)',    icon: 'verified' },
  { label: 'ICAR (placeholder)',     icon: 'agriculture' },
];

export default function SocialProof() {
  return (
    <section
      className="py-20 md:py-24"
      style={{ backgroundColor: 'var(--color-bg-tinted)' }}
    >
      <div className="max-w-6xl mx-auto px-6">
        <div className="reveal max-w-3xl">
          <div
            className="text-xs font-bold uppercase tracking-[0.2em] mb-3"
            style={{ color: 'var(--color-brand-primary)' }}
          >
            Reviewer notes
          </div>
          <h2
            style={{
              fontFamily: 'var(--font-display)',
              fontSize: 'clamp(1.5rem, 2.5vw, 2rem)',
              color: 'var(--color-ink-primary)',
            }}
          >
            What early reviewers said.
          </h2>
          <p
            className="mt-3 text-xs italic"
            style={{ color: 'var(--color-ink-muted)' }}
          >
            Placeholders — swap with real quotes after pilot review.
          </p>
        </div>

        <div className="mt-12 grid md:grid-cols-3 gap-4">
          {TESTIMONIALS.map((t, i) => (
            <figure
              key={i}
              className="reveal rounded-xl p-6 border"
              style={{
                backgroundColor: 'var(--color-bg-elevated)',
                borderColor: 'var(--color-border)',
              }}
            >
              <span
                className="material-symbols-outlined text-[20px]"
                style={{ color: 'var(--color-brand-primary)' }}
                aria-hidden
              >format_quote</span>
              <blockquote
                className="mt-2 text-sm"
                style={{ color: 'var(--color-ink-primary)', lineHeight: 1.6 }}
              >
                {t.quote}
              </blockquote>
              <figcaption
                className="mt-4 text-xs"
                style={{ color: 'var(--color-ink-muted)' }}
              >
                <div className="font-semibold" style={{ color: 'var(--color-ink-secondary)' }}>{t.author}</div>
                <div>{t.role}</div>
              </figcaption>
            </figure>
          ))}
        </div>

        <div className="mt-12 reveal">
          <div
            className="text-[10px] font-bold uppercase tracking-[0.25em] text-center mb-4"
            style={{ color: 'var(--color-ink-muted)' }}
          >
            Sources / partners
          </div>
          <div className="flex flex-wrap justify-center items-center gap-8 opacity-80">
            {LOGOS.map((l) => (
              <div
                key={l.label}
                className="flex items-center gap-2 text-sm"
                style={{ color: 'var(--color-ink-secondary)' }}
              >
                <span className="material-symbols-outlined text-[20px]" aria-hidden>{l.icon}</span>
                <span>{l.label}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
