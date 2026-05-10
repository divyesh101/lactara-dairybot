import { useEffect, useRef, useState } from 'react';
import MessageBubble from './MessageBubble';
import InputBar from './InputBar';
import useSpecialistTheme from '../hooks/useSpecialistTheme';
import { getFeatureTheme } from '../themes';

export default function ChatWindow({ session, isTyping, isDeepResearching = false, onSendMessage, onStop, language, onSaveMessage, savedMessages, isDarkMode, modules = [], pinnedModule = null, onMessageAnimated }) {
  // Lookup helper — given a module id, return the {display_name, accent, icon}
  // bundle MessageBubble needs, plus the agriculture-mapped theme colors
  // (featurePrimary / featureBubbleBg) so each bubble dresses itself.
  const moduleById = Object.fromEntries(modules.map((m) => [m.id, m]));
  const enrichMessage = (msg) => {
    if (msg.role !== 'assistant') return msg;
    const id = msg.module_id || pinnedModule;
    const spec = id ? moduleById[id] : null;
    if (!spec) return msg;
    const ft = getFeatureTheme(id);
    return {
      ...msg,
      specialist: spec,
      featurePrimary: ft.primary,
    };
  };

  // Per-specialist theme — drives the subtle background pattern and the
  // empty-state tint.
  const pinnedSpec = pinnedModule ? moduleById[pinnedModule] : null;
  const theme = useSpecialistTheme(pinnedSpec);
  const chatContainerRef = useRef(null);
  const bottomRef = useRef(null);
  const [isNearBottom, setIsNearBottom] = useState(true);
  // Mirror `isNearBottom` into a ref so the auto-scroll effect can read
  // the *latest* value without re-firing every time the user scrolls.
  const isNearBottomRef = useRef(true);
  // Track whether the user has scrolled away during the current typing
  // session — once they do, we suppress further auto-scrolls until the
  // next time they send a message.
  const userScrolledAwayRef = useRef(false);

  const handleScroll = () => {
    if (chatContainerRef.current) {
      const { scrollTop, scrollHeight, clientHeight } = chatContainerRef.current;
      const near = scrollHeight - scrollTop - clientHeight < 150;
      setIsNearBottom(near);
      isNearBottomRef.current = near;
      if (!near) userScrolledAwayRef.current = true;
    }
  };

  const lastUserMsgIndex = session?.messages?.map(m => m.role).lastIndexOf('user');

  useEffect(() => {
    // User just sent a new message — reset the "scrolled away" guard so
    // the next bot reply can scroll into view normally.
    if (isTyping) {
      userScrolledAwayRef.current = false;
      // Always pull to bottom on send — that's an explicit user action.
      setTimeout(() => {
        bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
      }, 50);
      return;
    }

    // Response just arrived. Only scroll if the user hasn't deliberately
    // scrolled away (i.e. they're still near the bottom). Otherwise we'd
    // yank them away from whatever they're reading.
    if (!isTyping && session?.messages?.length > 0 && lastUserMsgIndex !== -1) {
      if (userScrolledAwayRef.current || !isNearBottomRef.current) return;
      setTimeout(() => {
        const userMsgEl = document.getElementById(`msg-${lastUserMsgIndex}`);
        if (userMsgEl) {
          userMsgEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      }, 100);
    }
  }, [session?.messages?.length, isTyping, lastUserMsgIndex]);

  // Empty-state suggestions: prefer the pinned specialist's curated
  // starter prompts, fall back to a generic dairy set.
  // (`pinnedSpec` and `theme` are already declared above.)
  const suggestions =
    pinnedSpec?.starter_prompts?.length
      ? pinnedSpec.starter_prompts
      : (language === 'hindi'
          ? [
              "गाय के दूध उत्पादन को कैसे बढ़ाएं?",
              "थनैला रोग (Mastitis) के लक्षण क्या हैं?",
              "डेयरी फार्मिंग के लिए सबसे अच्छा चारा कौन सा है?",
            ]
          : [
              "How to increase cow milk yield?",
              "What are the symptoms of Mastitis?",
              "Best fodder for dairy cows?",
            ]);

  return (
    <div
      className="flex-1 flex flex-col relative min-h-0 transition-[background-color] duration-500"
      style={{
        // When a feature is pinned: feature shell bg (themed via CSS var
        // so dark mode auto-swaps it) plus a tiled domain-themed SVG
        // pattern on top (paw, drop, gear, ...). Otherwise: global cream.
        backgroundColor: pinnedSpec
          ? 'var(--feat-shell-bg, var(--color-bg-primary))'
          : 'var(--color-bg-primary)',
        backgroundImage: pinnedSpec
          ? `${theme.patternImage}, linear-gradient(180deg, ${theme.accentTint} 0%, transparent 240px)`
          : 'none',
        backgroundRepeat: 'repeat, no-repeat',
      }}
    >
      <div
        ref={chatContainerRef}
        onScroll={handleScroll}
        className="flex-1 overflow-y-auto pt-6 pb-32 px-4 scrollbar-thin scrollbar-thumb-gray-200"
      >
        <div className="max-w-5xl 2xl:max-w-6xl mx-auto w-full flex flex-col justify-end min-h-full">
          
          {(!session || session.messages.length === 0) ? (
            <div className="flex flex-col items-center justify-center text-center my-auto py-10 opacity-0 animate-fade-in-up">
              <div
                className="w-20 h-20 rounded-full flex items-center justify-center mb-6"
                style={{
                  backgroundColor: pinnedSpec
                    ? `color-mix(in srgb, ${theme.primary} 16%, transparent)`
                    : 'var(--color-brand-soft)',
                  color: pinnedSpec ? theme.primary : 'var(--color-brand-primary)',
                }}
              >
                <span className="material-symbols-outlined text-4xl">{pinnedSpec?.icon || 'forum'}</span>
              </div>
              <h3
                className="text-xl font-bold mb-2"
                style={{
                  fontFamily: 'var(--font-display)',
                  color: 'var(--color-ink-primary)',
                }}
              >
                {pinnedSpec ? `Talk to the ${pinnedSpec.display_name}` : 'How can I help you today?'}
              </h3>
              <p
                className="mb-8 max-w-md"
                style={{ color: 'var(--color-ink-secondary)', lineHeight: 1.55 }}
              >
                {pinnedSpec
                  ? pinnedSpec.one_liner
                  : "I'm Lactara — pick a specialist from the sidebar or just ask. I cover the whole dairy supply chain."}
              </p>

              <div className="flex flex-wrap justify-center gap-3 max-w-2xl">
                {suggestions.map((s, i) => (
                  <button
                    key={i}
                    onClick={() => onSendMessage(s)}
                    className="px-4 py-2 rounded-xl text-sm border transition-all duration-200"
                    style={{
                      backgroundColor: 'var(--color-bg-elevated)',
                      borderColor: 'var(--color-border)',
                      color: 'var(--color-ink-secondary)',
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.borderColor = theme.primary;
                      e.currentTarget.style.color = theme.primary;
                      e.currentTarget.style.boxShadow = 'var(--shadow-sm)';
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.borderColor = 'var(--color-border)';
                      e.currentTarget.style.color = 'var(--color-ink-secondary)';
                      e.currentTarget.style.boxShadow = 'none';
                    }}
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="w-full flex flex-col">
              {session.messages.map((msg, idx) => {
                return (
                  <div key={idx} id={`msg-${idx}`}>
                    <MessageBubble
                      message={enrichMessage(msg)}
                      onFollowupClick={(f) => onSendMessage(f)}
                      onSave={() => onSaveMessage(msg.content)}
                      isSaved={savedMessages?.some(m => m.content === msg.content)}
                      isDarkMode={isDarkMode}
                      // Once the typewriter finishes, tell App.jsx to clear
                      // isNew on the source session message — otherwise a
                      // later re-render (e.g. user sends another message)
                      // would re-trigger the animation on this bubble.
                      onAnimationDone={() => onMessageAnimated?.(idx)}
                      onAction={(action) => {
                        const safeContent = msg.content || "";
                        if (action === 'explain_simpler') onSendMessage(`Please explain this simpler: "${safeContent.substring(0, 50)}..."`);
                        if (action === 'regenerate') onSendMessage(`Please regenerate a different response for my last query.`);
                      }}
                    />
                  </div>
                );
              })}
              
              {isTyping && (
                <div className="flex w-full justify-start mb-6 px-4 md:px-0 animate-fade-in">
                  <div className="flex gap-4">
                    <div
                      className="w-8 h-8 rounded-full text-white flex items-center justify-center shadow-sm flex-shrink-0"
                      style={{ backgroundColor: theme.primary }}
                    >
                      <span className="material-symbols-outlined text-sm">
                        {isDeepResearching
                          ? 'travel_explore'
                          : (pinnedSpec?.icon || 'smart_toy')}
                      </span>
                    </div>
                    <div
                      className="px-5 py-4 rounded-2xl rounded-tl-sm shadow-sm flex items-center gap-2 border"
                      style={{
                        backgroundColor: pinnedSpec
                          ? 'var(--feat-bubble-bg, var(--color-bg-elevated))'
                          : 'var(--color-bg-elevated)',
                        borderColor: 'var(--color-border)',
                        minHeight: 48,
                      }}
                    >
                      {/* Bouncing dots — always shown so the user sees life. */}
                      <div className="flex items-center gap-1.5">
                        <div
                          className="w-2 h-2 rounded-full animate-bounce"
                          style={{ backgroundColor: theme.primary, opacity: 0.65, animationDelay: '0ms' }}
                        />
                        <div
                          className="w-2 h-2 rounded-full animate-bounce"
                          style={{ backgroundColor: theme.primary, opacity: 0.65, animationDelay: '150ms' }}
                        />
                        <div
                          className="w-2 h-2 rounded-full animate-bounce"
                          style={{ backgroundColor: theme.primary, opacity: 0.65, animationDelay: '300ms' }}
                        />
                      </div>
                      {/* Deep Research label — only when this in-flight
                          request was sent with the 🔍 button. */}
                      {isDeepResearching && (
                        <span
                          className="text-[12.5px] font-semibold ml-2 flex items-center gap-1.5"
                          style={{ color: theme.primary }}
                        >
                          <span
                            className="material-symbols-outlined text-[14px]"
                            style={{
                              animation: 'composer-deep-spin 4s linear infinite',
                              transformOrigin: 'center',
                            }}
                            aria-hidden
                          >
                            travel_explore
                          </span>
                          Searching live web sources… (~30 s)
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {session.messages.length > 0 && !isTyping && (
                <div className="flex flex-wrap justify-center gap-2 mt-4 mb-8 animate-fade-in">
                  {['Continue response', 'Summarize chat', 'Give key points'].map((action, i) => (
                    <button
                      key={i}
                      onClick={() => onSendMessage(action)}
                      className="text-xs font-medium px-3 py-1.5 rounded-full transition-colors shadow-sm border"
                      style={{
                        backgroundColor: 'var(--color-bg-elevated)',
                        borderColor: `color-mix(in srgb, ${theme.primary} 30%, var(--color-border))`,
                        color: theme.primary,
                      }}
                      onMouseEnter={(e) => {
                        e.currentTarget.style.backgroundColor = `color-mix(in srgb, ${theme.primary} 10%, var(--color-bg-elevated))`;
                      }}
                      onMouseLeave={(e) => {
                        e.currentTarget.style.backgroundColor = 'var(--color-bg-elevated)';
                      }}
                    >
                      {action}
                    </button>
                  ))}
                </div>
              )}
              
              <div ref={bottomRef} className="h-4" />
            </div>
          )}
        </div>
      </div>

      <div className="absolute bottom-6 left-0 w-full px-4">
        <InputBar
          onSendMessage={onSendMessage}
          onStop={onStop}
          isTyping={isTyping}
          isDarkMode={isDarkMode}
        />
      </div>
    </div>
  );
}
