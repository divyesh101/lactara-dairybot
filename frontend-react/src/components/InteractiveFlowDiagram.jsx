import { useState } from 'react';

/**
 * Interactive pipeline diagram for the "Under the hood" callout in
 * Section 4 of the landing page. Each node represents a real component
 * in the running system. Clicking a node reveals what the component
 * does, why it exists, and which technology actually runs it.
 *
 * Order matches the live flow in `utils.process_query_v2`:
 *   1. Router      → maps the query to one of nine specialists
 *   2. Rewriter    → folds prior chat into vague follow-ups
 *   3. Hybrid recall  → BM25 + dense + RRF
 *   4. Reranker    → cross-encoder rescores top candidates
 *   5. Web agent   → Tavily on allowlisted domains (auto OR Deep Research)
 *   6. Synthesis   → LLM with model-fallback chain + safety layer
 *
 * Colours come from CSS variables so light / dark mode + the dairy
 * blue palette stay coherent.
 */
const flowSteps = [
  {
    id: 'router',
    label: 'Router',
    description: 'Decides which of the nine dairy specialists should answer the question.',
    why: 'Each specialist has its own retrieval namespace, prompt, calculators and safety rules. Picking the right one is the difference between an on-topic answer and a generic one.',
    how: 'A small embedding-similarity classifier compares your query against each module\'s scope description; keyword rules win ties. The user can pin a specialist manually to override.',
    icon: 'route',
  },
  {
    id: 'rewriter',
    label: 'Follow-up rewriter',
    description: 'Turns vague follow-ups ("explain more", "what about that") into self-contained search queries.',
    why: 'Without rewriting, "explain more" retrieves whatever generic words match — it loses the topic. With rewriting, retrieval stays anchored to what you were actually discussing.',
    how: 'A fast llama-3.1-8b-instant call sees the last 4 turns of conversation and outputs one self-contained search query. Skipped for fresh, substantive questions to save tokens.',
    icon: 'edit_note',
  },
  {
    id: 'hybrid',
    label: 'Hybrid retrieval',
    description: 'Runs BM25 lexical search and dense vector search in parallel and fuses both.',
    why: 'Dense search finds semantic matches; BM25 catches exact strings (FSSAI clause numbers, D-values, breed names). Each alone misses things the other catches.',
    how: 'Chroma 0.5 with BAAI/bge-large-en-v1.5 embeddings for dense; rank-bm25 for lexical. Lists are fused with reciprocal rank fusion (k=60).',
    icon: 'inventory',
  },
  {
    id: 'reranker',
    label: 'Cross-encoder rerank',
    description: 'Rescores the top fused candidates against your exact question.',
    why: 'Bi-encoder retrieval is fast but coarse. A cross-encoder reads query and chunk together and produces a sharper relevance score — only the genuinely best chunks reach the LLM.',
    how: 'BAAI/bge-reranker-base, lazy-loaded once at startup, runs on CPU in 50–150 ms per query for the top 16 candidates.',
    icon: 'tune',
  },
  {
    id: 'agent',
    label: 'Web agent',
    description: 'Live web research over an allowlist of authoritative dairy domains.',
    why: 'The corpus cannot cover everything. When confidence is low — or when the user explicitly clicks Deep Research — fresh, citable web sources fill the gap.',
    how: 'Tavily search with search_depth="advanced" in Deep Research mode. Results are filtered against an allowlist (FSSAI, NDDB, DAHD, ICAR, NDRI, BIS, FAO, Codex, Europe PMC, Wikipedia, journal domains).',
    icon: 'travel_explore',
  },
  {
    id: 'synth',
    label: 'Synthesis & safety',
    description: 'A specialist LLM writes a cited answer with hard-coded safety guardrails.',
    why: 'The LLM is the only step that can read the ranked context and turn it into prose. Safety lives outside the LLM so it cannot be prompted around.',
    how: 'Groq llama-3.3-70b-versatile, automatic fallback to llama-3.1-8b-instant on rate limit. Pre-LLM red-flag classifier and post-LLM disclaimer appender. Brainstorm mode prompts cite named sources when the corpus is thin.',
    icon: 'psychology',
  },
];

export default function InteractiveFlowDiagram() {
  const [activeStep, setActiveStep] = useState(null);

  return (
    <div
      className="w-full py-10"
      style={{ color: 'var(--color-ink-primary)' }}
    >
      <div className="px-2 mb-8 max-w-3xl">
        <h3
          className="text-2xl font-bold mb-2"
          style={{ fontFamily: 'var(--font-display)' }}
        >
          What is actually running
        </h3>
        <p style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.6 }}>
          Each node below is a real component in the live system — click to see
          why it exists and which technology runs it.
        </p>
      </div>

      <div className="relative flex flex-col md:flex-row md:flex-wrap lg:flex-nowrap items-stretch justify-between gap-3 px-1 mb-10">
        {flowSteps.map((step, idx) => {
          const isActive = activeStep?.id === step.id;
          return (
            <div
              key={step.id}
              className="flex flex-col md:flex-row items-center gap-2 md:gap-1 flex-1 min-w-0"
            >
              <button
                onClick={() => setActiveStep(isActive ? null : step)}
                className="relative z-10 w-full md:w-auto md:flex-1 px-3 py-3 rounded-xl flex flex-col items-center justify-center gap-1.5 transition-all duration-300 border-2 min-h-[88px]"
                style={{
                  borderColor: isActive
                    ? 'var(--color-brand-primary)'
                    : 'var(--color-border)',
                  backgroundColor: isActive
                    ? 'var(--color-brand-primary)'
                    : 'var(--color-bg-elevated)',
                  color: isActive
                    ? '#FFFFFF'
                    : 'var(--color-ink-primary)',
                  boxShadow: isActive ? 'var(--shadow-md)' : 'var(--shadow-sm)',
                  transform: isActive ? 'scale(1.02)' : 'scale(1)',
                }}
              >
                <span className="material-symbols-outlined text-[24px]">
                  {step.icon}
                </span>
                <span
                  className="text-[11px] font-bold uppercase tracking-tight text-center leading-tight"
                  style={{ letterSpacing: '0.01em' }}
                >
                  {step.label}
                </span>
              </button>

              {idx < flowSteps.length - 1 && (
                <>
                  <span
                    className="hidden md:inline material-symbols-outlined text-xl flex-shrink-0"
                    style={{ color: 'var(--color-ink-muted)' }}
                    aria-hidden
                  >
                    chevron_right
                  </span>
                  <span
                    className="md:hidden material-symbols-outlined text-xl"
                    style={{ color: 'var(--color-ink-muted)' }}
                    aria-hidden
                  >
                    arrow_downward
                  </span>
                </>
              )}
            </div>
          );
        })}
      </div>

      {/* Details panel */}
      <div className="min-h-[160px]">
        {activeStep ? (
          <div
            className="rounded-2xl p-6 md:p-7 border animate-fade-in-up"
            style={{
              backgroundColor: 'var(--color-brand-soft)',
              borderColor: 'var(--color-brand-primary)',
            }}
          >
            <div className="flex items-center gap-3 mb-4">
              <div
                className="w-11 h-11 rounded-xl flex items-center justify-center flex-shrink-0"
                style={{
                  backgroundColor: 'var(--color-brand-primary)',
                  color: '#FFFFFF',
                }}
              >
                <span className="material-symbols-outlined text-[22px]">
                  {activeStep.icon}
                </span>
              </div>
              <h4
                className="text-lg md:text-xl font-bold"
                style={{
                  fontFamily: 'var(--font-display)',
                  color: 'var(--color-ink-primary)',
                }}
              >
                {activeStep.label}
              </h4>
            </div>

            <p
              className="mb-5 text-base"
              style={{ color: 'var(--color-ink-primary)', lineHeight: 1.65 }}
            >
              {activeStep.description}
            </p>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div
                className="rounded-xl p-4 border"
                style={{
                  backgroundColor: 'var(--color-bg-elevated)',
                  borderColor: 'var(--color-border)',
                }}
              >
                <span
                  className="text-[10px] font-bold uppercase tracking-[0.18em] block mb-2"
                  style={{ color: 'var(--color-brand-primary)' }}
                >
                  Why it exists
                </span>
                <p
                  className="text-sm"
                  style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.6 }}
                >
                  {activeStep.why}
                </p>
              </div>
              <div
                className="rounded-xl p-4 border"
                style={{
                  backgroundColor: 'var(--color-bg-elevated)',
                  borderColor: 'var(--color-border)',
                }}
              >
                <span
                  className="text-[10px] font-bold uppercase tracking-[0.18em] block mb-2"
                  style={{ color: 'var(--color-brand-primary)' }}
                >
                  How it runs
                </span>
                <p
                  className="text-sm"
                  style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.6 }}
                >
                  {activeStep.how}
                </p>
              </div>
            </div>
          </div>
        ) : (
          <div
            className="h-full flex items-center justify-center border-2 border-dashed rounded-2xl p-10 text-sm"
            style={{
              borderColor: 'var(--color-border)',
              color: 'var(--color-ink-muted)',
            }}
          >
            Click any pipeline node above to see why it exists and which
            technology runs it.
          </div>
        )}
      </div>
    </div>
  );
}
