import { useState, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

/**
 * ReferencesPanel — collapsible right-side rail showing every source
 * cited in the latest assistant response (Phase 3 of the BTP rewrite).
 *
 * Data shape (`citations` prop) matches the existing /chat response:
 *   [{ n, title, authors, year, page, url, snippet, source_type,
 *      origin: 'corpus' | 'web', evidence_level, ... }, ...]
 *
 * Behaviour:
 *   - Slides in/out (300 ms ease-in-out) via framer-motion
 *   - Filter chips: All / Research / Government / University / Industry / Web
 *   - Hover card: lift + faint accent ring + open in new tab on click
 *   - Mobile (< 1024 px): renders as a bottom drawer instead of fixed rail
 *
 * Owns no data; wired in App.jsx from `lastResponse.citations`.
 */

const FILTERS = [
  { id: 'all',         label: 'All' },
  { id: 'research',    label: 'Research' },
  { id: 'government',  label: 'Government' },
  { id: 'university',  label: 'University' },
  { id: 'industry',    label: 'Industry' },
  { id: 'web',         label: 'Web' },
];

// Map a source to one of our filter buckets. Lenient — anything we
// don't recognise lands in "industry" so it's still visible by default.
function bucketFor(c) {
  if (c.origin === 'web') return 'web';
  const t = String(c.source_type || '').toLowerCase();
  if (t.includes('peer') || t.includes('research') || t.includes('paper') || t.includes('journal')) return 'research';
  if (t.includes('gov') || t.includes('regulation') || t.includes('standard') || t.includes('codex') || t.includes('fssai') || t.includes('bis')) return 'government';
  if (t.includes('extension') || t.includes('university') || t.includes('uni') || t.includes('cornell') || t.includes('psu')) return 'university';
  return 'industry';
}

function badgeFor(bucket) {
  switch (bucket) {
    case 'research':   return { label: 'Research',   color: '#5D3A5A' };
    case 'government': return { label: 'Government', color: '#3D5A80' };
    case 'university': return { label: 'University', color: '#6B4F3A' };
    case 'industry':   return { label: 'Industry',   color: '#A0623B' };
    case 'web':        return { label: 'Live web',   color: '#5A6B7C' };
    default:           return { label: 'Source',     color: '#7A6A5A' };
  }
}

function faviconUrl(url) {
  if (!url) return null;
  try {
    const u = new URL(url);
    // Google's favicon service is the most reliable cross-domain fetcher;
    // failure is silent (img onError hides the element).
    return `https://www.google.com/s2/favicons?domain=${u.hostname}&sz=32`;
  } catch {
    return null;
  }
}

function domainOf(url) {
  if (!url) return '—';
  try {
    return new URL(url).hostname.replace(/^www\./, '');
  } catch {
    return '—';
  }
}

export default function ReferencesPanel({ citations = [], isOpen, onToggle }) {
  const [filter, setFilter] = useState('all');

  // Bucketed once per render; cheap.
  const bucketed = useMemo(
    () => citations.map((c) => ({ ...c, _bucket: bucketFor(c) })),
    [citations]
  );

  const visible = useMemo(
    () => (filter === 'all' ? bucketed : bucketed.filter((c) => c._bucket === filter)),
    [bucketed, filter]
  );

  const counts = useMemo(() => {
    const map = { all: citations.length };
    for (const c of bucketed) map[c._bucket] = (map[c._bucket] || 0) + 1;
    return map;
  }, [bucketed, citations.length]);

  return (
    <>
      {/* Toggle button — always visible, lives just outside the panel
          so the user can re-open after collapsing. */}
      <button
        type="button"
        aria-label={isOpen ? 'Hide references panel' : 'Show references panel'}
        aria-expanded={isOpen}
        onClick={onToggle}
        className="hidden lg:flex fixed top-1/2 right-0 -translate-y-1/2 z-40 items-center justify-center w-8 h-20 rounded-l-lg border-l border-y transition-all"
        style={{
          right: isOpen ? 340 : 0,
          backgroundColor: 'var(--color-bg-elevated)',
          borderColor: 'var(--color-border)',
          color: 'var(--feat-primary, var(--color-brand-primary))',
          boxShadow: '-4px 0 12px rgba(58, 46, 38, 0.06)',
          transition: 'right 300ms ease-in-out, background-color 200ms ease',
        }}
      >
        <span className="material-symbols-outlined text-[18px]">
          {isOpen ? 'chevron_right' : 'menu_book'}
        </span>
        {!isOpen && citations.length > 0 && (
          <span
            className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full text-[10px] font-bold flex items-center justify-center"
            style={{
              backgroundColor: 'var(--feat-primary, var(--color-brand-primary))',
              color: 'var(--feat-ink-on, #FFFFFF)',
            }}
          >
            {citations.length}
          </span>
        )}
      </button>

      {/* Desktop rail */}
      <AnimatePresence>
        {isOpen && (
          <motion.aside
            key="rail"
            initial={{ x: 340, opacity: 0 }}
            animate={{ x: 0,   opacity: 1 }}
            exit={{    x: 340, opacity: 0 }}
            transition={{ duration: 0.3, ease: 'easeInOut' }}
            className="hidden lg:flex flex-col fixed top-0 right-0 h-full z-30 border-l"
            style={{
              width: 340,
              backgroundColor: 'var(--color-bg-elevated)',
              borderColor: 'var(--color-border)',
              boxShadow: '-12px 0 32px rgba(58, 46, 38, 0.08)',
            }}
          >
            <PanelInner
              citations={visible}
              counts={counts}
              filter={filter}
              setFilter={setFilter}
              onClose={onToggle}
            />
          </motion.aside>
        )}
      </AnimatePresence>

      {/* Mobile drawer (< lg) — also rendered here so Phase 5 polish can
          adjust without restructuring. */}
      <AnimatePresence>
        {isOpen && (
          <motion.div
            key="drawer-bg"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            onClick={onToggle}
            className="lg:hidden fixed inset-0 z-40"
            style={{ backgroundColor: 'rgba(58, 46, 38, 0.45)' }}
          />
        )}
      </AnimatePresence>
      <AnimatePresence>
        {isOpen && (
          <motion.aside
            key="drawer"
            initial={{ y: '100%' }}
            animate={{ y: 0 }}
            exit={{ y: '100%' }}
            transition={{ duration: 0.3, ease: 'easeInOut' }}
            className="lg:hidden fixed bottom-0 left-0 right-0 z-50 rounded-t-2xl border-t flex flex-col"
            style={{
              maxHeight: '85vh',
              backgroundColor: 'var(--color-bg-elevated)',
              borderColor: 'var(--color-border)',
              boxShadow: '0 -12px 32px rgba(58, 46, 38, 0.18)',
            }}
          >
            {/* Drag handle */}
            <div className="pt-2 pb-1 flex justify-center">
              <div
                className="w-12 h-1 rounded-full"
                style={{ backgroundColor: 'var(--color-border-strong)' }}
              />
            </div>
            <PanelInner
              citations={visible}
              counts={counts}
              filter={filter}
              setFilter={setFilter}
              onClose={onToggle}
            />
          </motion.aside>
        )}
      </AnimatePresence>
    </>
  );
}

function PanelInner({ citations, counts, filter, setFilter, onClose }) {
  return (
    <>
      <header
        className="px-5 py-4 border-b flex items-center justify-between"
        style={{ borderColor: 'var(--color-border)' }}
      >
        <div className="flex items-center gap-2">
          <span
            className="material-symbols-outlined text-[20px]"
            style={{ color: 'var(--feat-primary, var(--color-brand-primary))' }}
          >
            menu_book
          </span>
          <h3
            className="font-semibold text-base"
            style={{
              fontFamily: 'var(--font-display)',
              color: 'var(--color-ink-primary)',
            }}
          >
            Sources & References
          </h3>
          <span
            className="ml-1 text-[11px] font-mono px-2 py-0.5 rounded-full"
            style={{
              backgroundColor: 'var(--color-brand-soft)',
              color: 'var(--color-brand-primary)',
            }}
          >
            {counts.all || 0}
          </span>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="btn-v2 variant-icon size-sm"
          aria-label="Close"
        >
          <span className="material-symbols-outlined text-[18px]">close</span>
        </button>
      </header>

      {/* Filters */}
      <div
        className="px-4 py-3 border-b flex flex-wrap gap-1.5"
        style={{ borderColor: 'var(--color-border)' }}
      >
        {FILTERS.map((f) => {
          const active = filter === f.id;
          const c = counts[f.id] || 0;
          return (
            <button
              key={f.id}
              type="button"
              onClick={() => setFilter(f.id)}
              className="text-[11px] font-semibold px-2.5 py-1 rounded-full border transition-colors"
              style={{
                backgroundColor: active
                  ? 'var(--feat-primary, var(--color-brand-primary))'
                  : 'transparent',
                color: active
                  ? 'var(--feat-ink-on, #FFFFFF)'
                  : 'var(--color-ink-secondary)',
                borderColor: active
                  ? 'var(--feat-primary, var(--color-brand-primary))'
                  : 'var(--color-border)',
                opacity: c === 0 && f.id !== 'all' ? 0.45 : 1,
              }}
            >
              {f.label}
              {c > 0 && (
                <span className="ml-1 font-mono opacity-80">{c}</span>
              )}
            </button>
          );
        })}
      </div>

      {/* List */}
      <div className="flex-1 overflow-y-auto px-3 py-3 no-scrollbar">
        {citations.length === 0 ? (
          <EmptyState />
        ) : (
          <motion.ul
            className="space-y-2"
            initial="hidden"
            animate="show"
            variants={{
              hidden: {},
              show:   { transition: { staggerChildren: 0.04 } },
            }}
          >
            {citations.map((c) => (
              <ReferenceCard key={`${c.n}-${c.url || c.title}`} citation={c} />
            ))}
          </motion.ul>
        )}
      </div>
    </>
  );
}

function ReferenceCard({ citation: c }) {
  const badge = badgeFor(c._bucket);
  const hasRealUrl = !!c.url;
  const fav = faviconUrl(c.url);
  const dom = domainOf(c.url);
  const yr  = c.year ? ` (${c.year})` : '';
  const pg  = c.page ? ` · p. ${c.page}` : '';

  const open = (e) => {
    if (!hasRealUrl) return;  // local-PDF chunks have no public link
    e.preventDefault();
    window.open(c.url, '_blank', 'noopener,noreferrer');
  };

  return (
    <motion.li
      variants={{
        hidden: { opacity: 0, y: 6 },
        show:   { opacity: 1, y: 0, transition: { duration: 0.25 } },
      }}
      whileHover={{ y: hasRealUrl ? -2 : 0 }}
      transition={{ type: 'spring', stiffness: 320, damping: 22 }}
      className={`rounded-lg border p-3 transition-shadow ${hasRealUrl ? 'cursor-pointer' : 'cursor-default'}`}
      style={{
        backgroundColor: 'var(--color-bg-elevated)',
        borderColor: 'var(--color-border)',
      }}
      onClick={open}
      onMouseEnter={(e) => {
        if (!hasRealUrl) return;
        e.currentTarget.style.boxShadow = `0 4px 16px color-mix(in srgb, var(--feat-primary, var(--color-brand-primary)) 18%, transparent)`;
        e.currentTarget.style.borderColor = 'var(--feat-primary, var(--color-brand-primary))';
      }}
      onMouseLeave={(e) => {
        if (!hasRealUrl) return;
        e.currentTarget.style.boxShadow = 'none';
        e.currentTarget.style.borderColor = 'var(--color-border)';
      }}
      title={hasRealUrl ? c.url : 'Local corpus PDF — no public link'}
    >
      <div className="flex items-start gap-2">
        {/* Citation # badge */}
        <span
          className="font-mono font-bold flex items-center justify-center rounded-md flex-shrink-0"
          style={{
            width: 22,
            height: 22,
            fontSize: 11,
            backgroundColor:
              'color-mix(in srgb, var(--feat-primary, var(--color-brand-primary)) 14%, transparent)',
            color: 'var(--feat-primary, var(--color-brand-primary))',
          }}
        >
          {c.n}
        </span>

        <div className="flex-1 min-w-0">
          {/* Domain row — for corpus chunks with no URL we show the
              filename if available, then a "Local PDF" pill so the
              user knows there's no public link. */}
          <div
            className="flex items-center gap-1.5 mb-1 text-[10.5px]"
            style={{ color: 'var(--color-ink-muted)' }}
          >
            {hasRealUrl && fav ? (
              <img
                src={fav}
                alt=""
                className="w-3 h-3 rounded-sm"
                onError={(e) => { e.currentTarget.style.display = 'none'; }}
              />
            ) : (
              <span
                className="material-symbols-outlined text-[12px]"
                aria-hidden
              >
                {hasRealUrl ? 'language' : 'description'}
              </span>
            )}
            <span className="truncate">
              {hasRealUrl ? dom : (c.filename || 'Local corpus PDF')}
            </span>
            {!hasRealUrl && (
              <span
                className="ml-1 px-1 rounded text-[9px] font-bold uppercase tracking-wider"
                style={{
                  backgroundColor: 'var(--color-bg-tinted)',
                  color: 'var(--color-ink-muted)',
                }}
                title="No public URL — chunk lives only in the local corpus"
              >
                no link
              </span>
            )}
          </div>

          {/* Title */}
          <div
            className="font-semibold text-[13px] leading-snug line-clamp-2"
            style={{ color: 'var(--color-ink-primary)' }}
          >
            {c.title || '(untitled source)'}
          </div>

          {/* Authors / year / page */}
          {(c.authors || c.year || c.page) && (
            <div
              className="text-[11px] mt-0.5"
              style={{ color: 'var(--color-ink-secondary)' }}
            >
              {c.authors}{yr}{pg}
            </div>
          )}

          {/* Snippet */}
          {c.snippet && (
            <p
              className="text-[11.5px] mt-1.5 italic line-clamp-2"
              style={{ color: 'var(--color-ink-muted)', lineHeight: 1.45 }}
            >
              &ldquo;{c.snippet}&rdquo;
            </p>
          )}

          {/* Type badge + evidence level */}
          <div className="flex items-center gap-2 mt-2">
            <span
              className="text-[9px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded"
              style={{
                backgroundColor: `color-mix(in srgb, ${badge.color} 14%, transparent)`,
                color: badge.color,
              }}
            >
              {badge.label}
            </span>
            {c.evidence_level != null && (
              <span
                className="text-[9px] font-mono"
                style={{ color: 'var(--color-ink-muted)' }}
              >
                ev. lvl {c.evidence_level}
              </span>
            )}
          </div>
        </div>

        {/* Open icon — only when there's a real URL to open. */}
        {hasRealUrl && (
          <span
            className="material-symbols-outlined text-[16px] flex-shrink-0"
            style={{ color: 'var(--color-ink-muted)' }}
            aria-hidden
          >
            open_in_new
          </span>
        )}
      </div>
    </motion.li>
  );
}

function EmptyState() {
  return (
    <div
      className="text-center py-10 px-4"
      style={{ color: 'var(--color-ink-muted)' }}
    >
      <span className="material-symbols-outlined text-3xl mb-3 block">menu_book</span>
      <div className="text-sm font-semibold mb-1" style={{ color: 'var(--color-ink-secondary)' }}>
        No sources yet
      </div>
      <p className="text-[12px]" style={{ lineHeight: 1.5 }}>
        Ask the assistant a question — every claim it makes will appear
        here with a clickable link to the original source.
      </p>
    </div>
  );
}
