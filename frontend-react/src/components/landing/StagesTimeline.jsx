/**
 * <StagesTimeline modules onPick(id) />
 *
 * Centerpiece of the landing page — a horizontal timeline of all 9 dairy
 * supply-chain stages (in domain order, not registry order). Each stage
 * is a clickable node that opens the chat pre-pinned to that specialist.
 *
 * Domain order maps from the modules array. We keep registry order
 * (A → I) since A is upstream-most (the cow) and I is reproduction
 * which is "across" the chain — it sits at the end for visual rhythm.
 */
const FALLBACK_ORDER = ["A", "B", "C", "D", "E", "F", "G", "H", "I"];

export default function StagesTimeline({ modules = [], onPick }) {
  // Stable order. If modules don't include all of FALLBACK_ORDER, just
  // use modules as given.
  const ordered = FALLBACK_ORDER
    .map((id) => modules.find((m) => m.id === id))
    .filter(Boolean);
  const list = ordered.length === FALLBACK_ORDER.length ? ordered : modules;

  return (
    <section
      id="stages"
      className="py-20 md:py-28"
      style={{ backgroundColor: 'var(--color-bg-tinted)' }}
    >
      <div className="max-w-6xl mx-auto px-6">
        <div className="reveal max-w-3xl">
          <div
            className="text-xs font-bold uppercase tracking-[0.2em] mb-3"
            style={{ color: 'var(--color-brand-primary)' }}
          >
            The dairy journey
          </div>
          <h2
            style={{
              fontFamily: 'var(--font-display)',
              fontSize: 'clamp(1.875rem, 3vw, 2.5rem)',
              color: 'var(--color-ink-primary)',
            }}
          >
            {list.length} stages, {list.length} specialists.
          </h2>
          <p
            className="mt-4 text-base md:text-lg"
            style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.6 }}
          >
            From the herd to the packet on the shelf. Tap a stage to drop
            into a conversation with that specialist.
          </p>
        </div>

        {/* Horizontal scroll on small screens, full row on lg+ */}
        <div className="mt-12 reveal">
          <div className="relative">
            {/* The connecting rail */}
            <div
              className="absolute top-[42px] left-0 right-0 h-px hidden lg:block"
              style={{ backgroundColor: 'var(--color-border-strong, var(--color-border))' }}
              aria-hidden
            />

            <ol
              className="flex gap-3 overflow-x-auto scroll-smooth no-scrollbar pb-4 lg:pb-0 lg:grid lg:grid-cols-9 lg:gap-2"
              style={{ scrollSnapType: 'x mandatory' }}
            >
              {list.map((m, idx) => (
                <li
                  key={m.id}
                  className="flex-shrink-0 w-[140px] lg:w-auto"
                  style={{ scrollSnapAlign: 'start' }}
                >
                  <button
                    onClick={() => onPick?.(m.id)}
                    className="group w-full flex flex-col items-center text-center focus-visible:outline-none"
                    title={`${m.display_name || m.title} — ${m.one_liner}`}
                  >
                    {/* Step number above the dot */}
                    <div
                      className="text-[10px] font-bold uppercase tracking-wider mb-2"
                      style={{ color: 'var(--color-ink-muted)' }}
                    >
                      Stage {String(idx + 1).padStart(2, '0')}
                    </div>

                    {/* The dot — accent-colored, tinted on hover */}
                    <div
                      className="w-12 h-12 rounded-full flex items-center justify-center border-2 z-10 transition-transform group-hover:scale-110"
                      style={{
                        backgroundColor: 'var(--color-bg-elevated)',
                        borderColor: m.accent || '#0F4C3A',
                        color: m.accent || '#0F4C3A',
                        boxShadow: 'var(--shadow-sm)',
                      }}
                    >
                      <span className="material-symbols-outlined text-[20px]">{m.icon}</span>
                    </div>

                    {/* Module letter pill */}
                    <div
                      className="mt-3 text-[10px] font-bold tracking-wider px-1.5 py-0.5 rounded"
                      style={{
                        backgroundColor: `color-mix(in srgb, ${m.accent} 14%, transparent)`,
                        color: m.accent,
                      }}
                    >
                      {m.id}
                    </div>

                    {/* Display name */}
                    <div
                      className="mt-2 text-xs font-semibold leading-tight px-1 line-clamp-2"
                      style={{
                        fontFamily: 'var(--font-display)',
                        color: 'var(--color-ink-primary)',
                      }}
                    >
                      {m.display_name || m.title}
                    </div>
                  </button>
                </li>
              ))}
            </ol>
          </div>
        </div>
      </div>
    </section>
  );
}
