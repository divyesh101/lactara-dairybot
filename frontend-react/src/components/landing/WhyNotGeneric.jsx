import { useState } from 'react';
import { Button, Card } from '../primitives';

/**
 * Three pillars + an expandable "Under the hood" mini-pipeline.
 * The single most important section for the engineering reviewer.
 */
export default function WhyNotGeneric({ totalChunks = '—', uniqueDocuments = '—', moduleCount = 9 }) {
  const [showTechnical, setShowTechnical] = useState(false);

  const pillars = [
    {
      icon: 'inventory_2',
      title: 'Curated dairy corpus, not the open internet.',
      body: (
        <>
          A hand-picked corpus of <strong>{uniqueDocuments}</strong> source
          documents indexed as <strong>{(typeof totalChunks === 'number' ? totalChunks.toLocaleString() : totalChunks)}</strong>{' '}
          metadata-tagged chunks. Each chunk carries a source-type
          (extension bulletin · standard · peer-reviewed) and an
          evidence-level (1 = systematic review, 3 = grey literature).
          Retrieval is biased toward stronger evidence.
        </>
      ),
    },
    {
      icon: 'hub',
      title: 'Nine domain-specialist modes, not one generic assistant.',
      body: (
        <>
          The bot routes your question to one of <strong>{moduleCount}</strong> supply-chain
          specialists — each with its own system prompt, retrieval namespace,
          calculators, and safety rules.
        </>
      ),
    },
    {
      icon: 'health_and_safety',
      title: 'Engineered safety layer, not a thin disclaimer.',
      body: (
        <>
          A 27-pattern red-flag detector intercepts veterinary-urgent queries{' '}
          <strong>before</strong> the LLM responds. A confidence indicator
          surfaces when sources are weak. Animal-health questions are routed
          through a mandatory veterinary referral.
        </>
      ),
    },
  ];

  return (
    <section
      id="why"
      className="py-20 md:py-28"
    >
      <div className="max-w-6xl mx-auto px-6">
        <div className="reveal max-w-3xl">
          <div
            className="text-xs font-bold uppercase tracking-[0.2em] mb-3"
            style={{ color: 'var(--color-brand-primary)' }}
          >
            The honest pitch
          </div>
          <h2
            style={{
              fontFamily: 'var(--font-display)',
              fontSize: 'clamp(1.875rem, 3vw, 2.5rem)',
              color: 'var(--color-ink-primary)',
            }}
          >
            Why this isn't a generic chatbot.
          </h2>
          <p
            className="mt-4 text-base md:text-lg"
            style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.6 }}
          >
            Lactara is a domain-engineered RAG system for the dairy supply
            chain — not a wrapper around a generic LLM. Three deliberate
            choices make the difference.
          </p>
        </div>

        <div className="mt-12 grid md:grid-cols-3 gap-4">
          {pillars.map((p, i) => (
            <Card key={i} className="reveal" tone="elevated" padding="md">
              <div
                className="w-11 h-11 rounded-md flex items-center justify-center mb-4"
                style={{
                  backgroundColor: 'var(--color-brand-soft)',
                  color: 'var(--color-brand-primary)',
                }}
                aria-hidden
              >
                <span className="material-symbols-outlined">{p.icon}</span>
              </div>
              <h3
                className="font-semibold text-lg mb-3"
                style={{ fontFamily: 'var(--font-display)', color: 'var(--color-ink-primary)' }}
              >
                {p.title}
              </h3>
              <p className="text-sm" style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.65 }}>
                {p.body}
              </p>
            </Card>
          ))}
        </div>

        <div className="mt-10 reveal">
          <Button
            variant="secondary"
            size="md"
            onClick={() => setShowTechnical((s) => !s)}
            icon="code_blocks"
            aria-expanded={showTechnical}
          >
            {showTechnical ? 'Hide pipeline' : 'Show the pipeline'}
          </Button>

          {showTechnical && (
            <Card className="mt-6 animate-fade-in" tone="elevated" padding="md">
              <PipelineStrip />
              <p
                className="mt-4 text-sm"
                style={{ color: 'var(--color-ink-muted)', fontFamily: 'var(--font-mono)' }}
              >
                User query → Intent router → Module-specific retrieval → Evidence-level ranking → LLM (Groq / Mistral) → Safety post-processor → Cited answer with confidence badge
              </p>
            </Card>
          )}
        </div>
      </div>
    </section>
  );
}

function PipelineStrip() {
  const stages = [
    { id: 'q',    icon: 'edit',                      label: 'Query',         sub: 'text · image · voice' },
    { id: 'safe', icon: 'shield_lock',               label: 'Safety pre',    sub: '27 red-flag rules' },
    { id: 'rt',   icon: 'route',                     label: 'Router',        sub: 'A–I · keyword + embeds' },
    { id: 'rag',  icon: 'inventory_2',               label: 'Retrieval',     sub: 'BGE-large · Chroma · evidence rank' },
    { id: 'llm',  icon: 'precision_manufacturing',   label: 'LLM',           sub: 'Groq llama-3.3-70b · Mistral pixtral' },
    { id: 'cite', icon: 'format_quote',              label: 'References',    sub: 'numbered · with provenance' },
    { id: 'post', icon: 'verified_user',             label: 'Safety post',   sub: 'banner + confidence badge' },
  ];
  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
      {stages.map((s, i) => (
        <div
          key={s.id}
          className="rounded-lg p-3 text-center"
          style={{
            backgroundColor: 'var(--color-bg-tinted)',
            border: '1px solid var(--color-border)',
          }}
        >
          <div
            className="text-[9px] font-bold tracking-wider mb-1"
            style={{ color: 'var(--color-ink-muted)' }}
          >
            STEP {i + 1}
          </div>
          <span
            className="material-symbols-outlined text-[24px]"
            style={{ color: 'var(--color-brand-primary)' }}
            aria-hidden
          >
            {s.icon}
          </span>
          <div className="font-semibold text-xs mt-1" style={{ color: 'var(--color-ink-primary)' }}>
            {s.label}
          </div>
          <div className="text-[10px] mt-0.5 leading-tight" style={{ color: 'var(--color-ink-muted)' }}>
            {s.sub}
          </div>
        </div>
      ))}
    </div>
  );
}
