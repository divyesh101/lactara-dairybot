import { useState } from 'react';
import { getLang, setLang } from '../i18n';

export default function Sidebar({
  sessions,
  currentSessionId,
  onSelectSession,
  onNewSession,
  onDeleteSession,
  onOpenSavedMessages,
  isDarkMode,
  setIsDarkMode,
  isCollapsed,
  onToggleCollapse,
  pinnedModule = null,
  historyQuery = '',
  onChangeHistoryQuery = () => {},
}) {
  // Filter sessions by title — case-insensitive substring match. Empty
  // query passes every session through unchanged.
  const q = historyQuery.trim().toLowerCase();
  const filteredSessions = q
    ? sessions.filter((s) => (s.title || '').toLowerCase().includes(q))
    : sessions;
  // The sidebar tints itself with the active feature theme when a module
  // is pinned (cream → mustard tint for B, blue tint for C, etc.). Falls
  // back to the global cream/elevated surface when nothing is pinned.
  const sidebarBg = pinnedModule
    ? 'var(--feat-sidebar-tint, var(--color-bg-elevated))'
    : 'var(--color-bg-elevated)';

  return (
    <aside
      className={`relative flex-shrink-0 h-full hidden lg:flex transition-all duration-500 ease-[cubic-bezier(0.25,1,0.5,1)] z-30 border-r ${
        isCollapsed ? 'w-0 border-none' : 'w-64'
      }`}
      style={{
        backgroundColor: sidebarBg,
        borderColor: 'var(--color-border)',
        // When the feature theme tokens change, fade the sidebar bg.
        transition:
          'background-color 400ms ease, border-color 400ms ease, width 500ms cubic-bezier(0.25,1,0.5,1)',
      }}
    >
      <div
        className={`flex flex-col h-full w-64 transition-all duration-500 ease-[cubic-bezier(0.25,1,0.5,1)] ${
          isCollapsed ? 'translate-x-[-100%] opacity-0' : 'translate-x-0 opacity-100'
        }`}
      >
        {/* ── Header ─────────────────────────────────────────── */}
        <div
          className="p-4 border-b flex items-center justify-between gap-3 h-16"
          style={{ borderColor: 'var(--color-border)' }}
        >
          <div className="flex items-center gap-3">
            <div
              className="w-8 h-8 rounded-lg flex items-center justify-center shadow-sm"
              style={{ backgroundColor: 'var(--color-brand-primary)' }}
            >
              <span className="material-symbols-outlined text-white text-lg">agriculture</span>
            </div>
            <h1
              className="font-bold tracking-tight text-lg"
              style={{
                fontFamily: 'var(--font-display)',
                color: 'var(--color-ink-primary)',
              }}
            >
              Lactara
            </h1>
          </div>

          <button
            onClick={onToggleCollapse}
            title="Hide Sidebar"
            className="flex flex-col justify-center items-center gap-[5px] w-8 h-8 rounded-lg transition-all duration-300"
            style={{ color: 'var(--color-ink-secondary)' }}
            onMouseEnter={(e) => {
              e.currentTarget.style.color = 'var(--color-brand-primary)';
              e.currentTarget.style.backgroundColor = 'var(--color-brand-soft)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.color = 'var(--color-ink-secondary)';
              e.currentTarget.style.backgroundColor = 'transparent';
            }}
          >
            <span className="block w-5 h-0.5 bg-current rounded-full transition-all duration-300" />
            <span className="block w-5 h-0.5 bg-current rounded-full transition-all duration-300" />
            <span className="block w-5 h-0.5 bg-current rounded-full transition-all duration-300" />
          </button>
        </div>

        {/* ── Action Buttons ─────────────────────────────────── */}
        <div
          className="p-4 border-b space-y-3"
          style={{ borderColor: 'var(--color-border)' }}
        >
          <button
            onClick={onNewSession}
            className="btn-v2 variant-primary size-md w-full"
            style={{
              backgroundColor: 'var(--feat-primary, var(--color-brand-primary))',
              color: 'var(--feat-ink-on, #FFFFFF)',
            }}
          >
            <span className="material-symbols-outlined text-xl">add</span>
            New Chat
          </button>

          <button
            onClick={onOpenSavedMessages}
            className="btn-v2 variant-secondary size-md w-full"
          >
            <span className="material-symbols-outlined text-xl">bookmark</span>
            Saved Messages
          </button>
        </div>

        {/* ── Chat History ────────────────────────────────────── */}
        <div className="flex-1 overflow-y-auto px-3 py-4 no-scrollbar">
          <div
            className="text-xs font-semibold uppercase tracking-wider mb-2 px-2 flex items-center justify-between"
            style={{ color: 'var(--color-ink-muted)' }}
          >
            <span>Chat History</span>
            {q && (
              <span className="font-mono text-[10px] normal-case tracking-normal">
                {filteredSessions.length}/{sessions.length}
              </span>
            )}
          </div>

          {/* Search input — filters sessions by title. */}
          <div className="px-2 mb-3">
            <div
              className="flex items-center gap-1.5 rounded-lg border px-2 py-1.5 transition-colors focus-within:border-current"
              style={{
                backgroundColor: 'var(--color-bg-elevated)',
                borderColor: 'var(--color-border)',
              }}
            >
              <span
                className="material-symbols-outlined text-[16px]"
                style={{ color: 'var(--color-ink-muted)' }}
                aria-hidden
              >
                search
              </span>
              <input
                type="text"
                placeholder="Search chats…"
                value={historyQuery}
                onChange={(e) => onChangeHistoryQuery(e.target.value)}
                className="flex-1 bg-transparent border-none focus:ring-0 outline-none text-xs"
                style={{ color: 'var(--color-ink-primary)' }}
                aria-label="Search chat history"
              />
              {historyQuery && (
                <button
                  type="button"
                  onClick={() => onChangeHistoryQuery('')}
                  className="material-symbols-outlined text-[16px]"
                  style={{ color: 'var(--color-ink-muted)' }}
                  aria-label="Clear search"
                >
                  close
                </button>
              )}
            </div>
          </div>

          {sessions.length === 0 ? (
            <div
              className="text-sm text-center py-4 px-2 italic"
              style={{ color: 'var(--color-ink-muted)' }}
            >
              No previous chats
            </div>
          ) : filteredSessions.length === 0 ? (
            <div
              className="text-sm text-center py-4 px-2 italic"
              style={{ color: 'var(--color-ink-muted)' }}
            >
              No chats match &ldquo;{historyQuery}&rdquo;
            </div>
          ) : (
            <ul className="space-y-1">
              {filteredSessions.map((session) => {
                const isActive = currentSessionId === session.id;
                return (
                  <li key={session.id} className="relative group">
                    <button
                      onClick={() => onSelectSession(session.id)}
                      className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-left transition-all duration-300 pr-10"
                      style={{
                        // Active session: tinted bg + primary left border
                        backgroundColor: isActive
                          ? 'color-mix(in srgb, var(--feat-primary, var(--color-brand-primary)) 16%, var(--color-bg-elevated))'
                          : 'transparent',
                        borderLeft: isActive
                          ? '3px solid var(--feat-primary, var(--color-brand-primary))'
                          : '3px solid transparent',
                        color: isActive
                          ? 'var(--color-ink-primary)'
                          : 'var(--color-ink-secondary)',
                      }}
                      onMouseEnter={(e) => {
                        if (!isActive) {
                          e.currentTarget.style.backgroundColor = 'var(--color-bg-tinted)';
                        }
                      }}
                      onMouseLeave={(e) => {
                        if (!isActive) {
                          e.currentTarget.style.backgroundColor = 'transparent';
                        }
                      }}
                    >
                      <span
                        className="material-symbols-outlined text-[18px]"
                        style={{
                          color: isActive
                            ? 'var(--feat-primary, var(--color-brand-primary))'
                            : 'var(--color-ink-muted)',
                        }}
                      >
                        chat_bubble_outline
                      </span>
                      <div className="flex-1 truncate text-sm font-medium">{session.title}</div>
                    </button>

                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        onDeleteSession(session.id);
                      }}
                      className="absolute right-2 top-1/2 -translate-y-1/2 p-1 rounded opacity-0 group-hover:opacity-100 transition-opacity"
                      style={{ color: 'var(--color-ink-muted)' }}
                      onMouseEnter={(e) => (e.currentTarget.style.color = 'var(--color-danger)')}
                      onMouseLeave={(e) => (e.currentTarget.style.color = 'var(--color-ink-muted)')}
                      title="Delete chat"
                    >
                      <span className="material-symbols-outlined text-[16px]">delete</span>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </div>

        {/* ── Language switch (EN / हिं) — landing-page only ─── */}
        <LangSwitch />

        {/* ── Theme Toggle Footer ─────────────────────────────── */}
        <div
          className="p-4 border-t flex justify-center"
          style={{ borderColor: 'var(--color-border)' }}
        >
          <button
            onClick={() => setIsDarkMode(!isDarkMode)}
            className="relative flex items-center w-16 h-8 rounded-full p-1 transition-all duration-500 ease-[cubic-bezier(0.34,1.56,0.64,1)] hover:scale-105 outline-none"
            style={{
              backgroundColor: isDarkMode
                ? 'var(--color-bg-tinted)'
                : 'var(--color-brand-soft)',
              border: '1px solid var(--color-border)',
              boxShadow: 'inset 0 1px 2px rgba(58, 46, 38, 0.08)',
            }}
            title={isDarkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
          >
            <div className="absolute inset-0 flex justify-between items-center px-2.5 pointer-events-none">
              <span
                className="material-symbols-outlined text-[14px] transition-all duration-500"
                style={{
                  opacity: isDarkMode ? 0 : 1,
                  transform: isDarkMode ? 'rotate(180deg) scale(0.5)' : 'rotate(0) scale(1)',
                  color: 'var(--color-accent)',
                }}
              >
                light_mode
              </span>
              <span
                className="material-symbols-outlined text-[14px] transition-all duration-500"
                style={{
                  opacity: isDarkMode ? 1 : 0,
                  transform: isDarkMode ? 'rotate(0) scale(1)' : 'rotate(-180deg) scale(0.5)',
                  color: 'var(--color-brand-primary)',
                }}
              >
                dark_mode
              </span>
            </div>
            <div
              className="w-6 h-6 rounded-full shadow-md transform transition-all duration-500 ease-[cubic-bezier(0.34,1.56,0.64,1)] z-10"
              style={{
                transform: isDarkMode ? 'translateX(32px)' : 'translateX(0)',
                backgroundColor: isDarkMode
                  ? 'var(--color-brand-primary)'
                  : 'var(--color-bg-elevated)',
              }}
            />
          </button>
        </div>
      </div>
    </aside>
  );
}

/* Compact EN / हिं switch shown above the theme toggle. Drives the
 * landing-page i18n module (and re-flows every <useT/> consumer in the
 * tree) so a user can change their landing language after the initial
 * popup. The chat side has its own per-message language toggle. */
function LangSwitch() {
  const [, setTick] = useState(0);
  const cur = getLang();
  const choose = (lng) => {
    setLang(lng);
    setTick((n) => n + 1);
  };
  return (
    <div
      className="px-4 pt-3 pb-1 flex justify-center gap-1"
      style={{ color: 'var(--color-ink-muted)' }}
    >
      {[
        { id: 'en', label: 'EN' },
        { id: 'hi', label: 'हिं' },
      ].map((o) => (
        <button
          key={o.id}
          onClick={() => choose(o.id)}
          className="px-2 py-1 text-[11px] rounded-md font-semibold transition-colors"
          style={
            cur === o.id
              ? {
                  backgroundColor: 'var(--color-brand-soft)',
                  color: 'var(--color-brand-primary)',
                }
              : { color: 'var(--color-ink-muted)' }
          }
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

