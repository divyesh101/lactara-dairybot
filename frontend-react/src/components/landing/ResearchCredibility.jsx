import { Card } from '../primitives';

const SOURCE_COLORS = {
  peer_reviewed:        '#0F4C3A',
  standard:             '#2563A6',
  government:           '#4A6FB5',
  textbook:             '#9C4F8E',
  extension_bulletin:   '#6FA34B',
  other:                '#8A938F',
  unknown:              '#C5CEC8',
};

/**
 * Live source-mix bar pulled from /stats. Composition stays honest —
 * never hardcoded.
 */
export default function ResearchCredibility({ stats }) {
  const sourceMix = stats?.by_source_type || {};
  const total = Object.values(sourceMix).reduce((a, b) => a + b, 0) || 1;
  const items = Object.entries(sourceMix).sort((a, b) => b[1] - a[1]);

  return (
    <section
      id="research"
      className="py-20 md:py-28"
      style={{ backgroundColor: 'var(--color-bg-tinted)' }}
    >
      <div className="max-w-6xl mx-auto px-6">
        <div className="reveal max-w-3xl">
          <div
            className="text-xs font-bold uppercase tracking-[0.2em] mb-3"
            style={{ color: 'var(--color-brand-primary)' }}
          >
            Research
          </div>
          <h2
            style={{
              fontFamily: 'var(--font-display)',
              fontSize: 'clamp(1.875rem, 3vw, 2.5rem)',
              color: 'var(--color-ink-primary)',
            }}
          >
            What's in the knowledge base.
          </h2>
          <p
            className="mt-4 text-base md:text-lg"
            style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.6 }}
          >
            The bar below shows the actual source-type composition of the
            corpus today — pulled live from the vector DB. Use the in-app{' '}
            <strong>Summarize Paper</strong> uploader to extend it with
            peer-reviewed literature.
          </p>
        </div>

        <Card className="mt-12 reveal" tone="elevated" padding="md">
          {items.length === 0 ? (
            <p className="text-sm" style={{ color: 'var(--color-ink-muted)' }}>
              Stats not loaded yet — start the backend at <span className="font-mono">/stats</span>.
            </p>
          ) : (
            <>
              <div
                className="flex h-3 rounded-full overflow-hidden border"
                style={{ borderColor: 'var(--color-border)' }}
              >
                {items.map(([k, v]) => (
                  <div
                    key={k}
                    title={`${k.replace('_', ' ')}: ${v}`}
                    style={{
                      width: `${(v / total) * 100}%`,
                      backgroundColor: SOURCE_COLORS[k] || 'var(--color-brand-primary)',
                    }}
                  />
                ))}
              </div>
              <div className="mt-4 flex flex-wrap gap-x-6 gap-y-2 text-xs">
                {items.map(([k, v]) => (
                  <div key={k} className="flex items-center gap-2">
                    <span
                      className="w-3 h-3 rounded-sm inline-block"
                      style={{ backgroundColor: SOURCE_COLORS[k] || 'var(--color-brand-primary)' }}
                      aria-hidden
                    />
                    <span className="capitalize" style={{ color: 'var(--color-ink-primary)' }}>
                      {k.replace('_', ' ')}
                    </span>
                    <span style={{ color: 'var(--color-ink-muted)' }}>
                      {v} chunks · {Math.round((v / total) * 100)}%
                    </span>
                  </div>
                ))}
              </div>
            </>
          )}
          <div className="mt-6 text-xs" style={{ color: 'var(--color-ink-muted)' }}>
            Total: <strong>{stats?.total_chunks ?? '—'} chunks</strong> across{' '}
            <strong>{stats?.unique_documents ?? '—'} documents</strong>.
          </div>
        </Card>
      </div>
    </section>
  );
}
