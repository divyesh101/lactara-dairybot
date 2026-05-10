import { useState, useEffect, useRef } from 'react';
import { marked } from 'marked';
import DOMPurify from 'dompurify';

/* ───── GFM-style alert callouts ───────────────────────────────────────────
   Convert blockquotes that begin with `> [!info]` / `> [!warning]` /
   `> [!recommendation]` / `> [!danger]` into <div class="callout-…">
   blocks before passing to `marked`. The CSS in index.css styles them. */
const _CALLOUT_RE = /(^|\n)((?:>\s*\[\!(info|warning|recommendation|danger|tip|note|caution)\][^\n]*(?:\n>\s*[^\n]*)*))/gi;

/* Replace `[n]` markers AND bare standalone digits matching a known citation
   number with styled clickable chips. The bare-digit pass is gated on the
   set of valid citation numbers so we don't mangle real numerical content
   (e.g. "450 kg cow" or "72 °C") — only convert if the digit is actually
   one of the message's citations. */
const _BRACKET_CITE_RE = /\[(\d{1,3})\](?!\()/g;
const _BARE_NUM_RE = /\b(\d{1,2})\b/g;

function renderCitationChips(html, validNumbers = null) {
  const valid = validNumbers ? new Set(validNumbers.map(String)) : null;

  return html.replace(/(>)([^<]+)(<)/g, (_, gt, body, lt) => {
    // First pass: explicit `[n]` markers — always convert.
    let out = body.replace(_BRACKET_CITE_RE, (_m, n) =>
      `<button type="button" class="cite-chip" data-n="${n}" title="See source ${n}">${n}</button>`
    );

    // Second pass: bare digits matching a real citation number.
    // Restrictions to avoid false positives:
    //   - the digit must be in the citations set (so 5000 mg/L isn't bracketed)
    //   - skip digits adjacent to other digits (e.g. inside "100", "2024")
    //   - skip digits inside an existing chip we just inserted (no nesting)
    if (valid && valid.size > 0) {
      // Walk character-by-character, skipping anything between
      // <button class="cite-chip"...>...</button> we already wrote.
      out = out.replace(
        /(<button[^>]*class="cite-chip"[^>]*>[\s\S]*?<\/button>)|\b(\d{1,2})\b/g,
        (m, alreadyChip, n) => {
          if (alreadyChip) return alreadyChip;
          if (!valid.has(n)) return n;
          return `<button type="button" class="cite-chip" data-n="${n}" title="See source ${n}">${n}</button>`;
        }
      );
    }

    return gt + out + lt;
  });
}

/* When the LLM produces a numbered list inline ("1. foo. 2. bar. 3. baz")
 * marked renders it as one paragraph instead of an ordered list. Detect
 * the pattern (≥ 2 consecutive "N. " markers on the same line, where
 * each N is sequential) and split it onto its own lines so marked picks
 * it up as a proper <ol>. We deliberately require sequential numbering
 * to avoid mangling references like "Section 1. Overview".
 */
function fixInlineNumberedLists(text) {
  if (!text) return text;
  return text.replace(
    /(?:(?:^|[^\n])\s)(\d+)\.\s+(?=\S)((?:[^\n])*?(?:\s\d+\.\s+\S[^\n]*){1,})/g,
    (whole) => {
      // Anchor: split on " N. " (space + number + dot + space) but only
      // when the leading number is sequential (1., 2., 3., ...).
      const items = [];
      let lastIdx = 0;
      const re = /\s(\d+)\.\s+/g;
      let m;
      let expected = null;
      const matches = [];
      while ((m = re.exec(whole)) !== null) {
        const n = parseInt(m[1], 10);
        if (expected === null) { expected = n + 1; matches.push(m); continue; }
        if (n === expected) { expected += 1; matches.push(m); }
        else { break; }
      }
      if (matches.length < 2) return whole;
      // Reconstruct: keep prefix before first match, then "\nN. ..." for each.
      const first = matches[0];
      const prefix = whole.slice(0, first.index).replace(/\s+$/, '');
      let out = prefix;
      for (let i = 0; i < matches.length; i++) {
        const start = matches[i].index + matches[i][0].length;
        const end = (i + 1 < matches.length) ? matches[i + 1].index : whole.length;
        const body = whole.slice(start, end).trim();
        out += `\n${matches[i][1]}. ${body}`;
      }
      return out + '\n';
    }
  );
}

function preprocessCallouts(text) {
  return text.replace(_CALLOUT_RE, (_, pre, block, kindRaw) => {
    const kind = kindRaw.toLowerCase();
    // Map non-standard names to our four tones
    const tone =
      kind === 'tip' || kind === 'recommendation' ? 'recommendation' :
      kind === 'note' || kind === 'info'          ? 'info'           :
      kind === 'caution' || kind === 'warning'    ? 'warning'        :
      'danger';
    // Strip leading `>` and the [!kind] marker, keep newlines, then run
    // through marked recursively for nested formatting.
    const body = block
      .replace(/^>\s?/gm, '')
      .replace(/^\[\![a-z]+\]\s*/i, '')
      .trim();
    const inner = marked.parseInline(body, { breaks: true, gfm: true });
    return `${pre}<div class="callout callout-${tone}"><div class="callout-body">${inner}</div></div>`;
  });
}

export default function MessageBubble({ message, onFollowupClick, onSave, isSaved, onAction, onAnimationDone, isDarkMode }) {
  const isUser = message.role === 'user';
  const [isPlaying, setIsPlaying] = useState(false);
  const synthRef = useRef(window.speechSynthesis);

  // Streaming type-on animation.
  //
  // Bug we're avoiding: the parent (ChatWindow) creates a fresh `message`
  // object on every render via `enrichMessage()`. If we put `message` in
  // this effect's deps, *any* parent re-render (e.g. user scrolls →
  // setIsNearBottom → re-render) will fire the effect again and reset
  // the typing counter to 0 — visually restarting the animation.
  //
  // Fix: depend ONLY on the actual stable values that should retrigger
  // the animation (the content string + the `isNew` flag captured by
  // ref). Persist the typed-character index in a ref so re-renders
  // never lose it.
  const [displayedContent, setDisplayedContent] = useState(
    isUser || !message.isNew ? (message.content || '') : ''
  );
  const [isTypingAnimation, setIsTypingAnimation] = useState(false);
  const typedIndexRef = useRef(0);
  const intervalRef = useRef(null);
  const animatedKeyRef = useRef(null);   // tracks which message we're animating

  useEffect(() => {
    const content = message.content || '';
    // Stable identity for THIS message instance — the assistant marks new
    // messages with `isNew: true`. We only want to animate once per such
    // message; subsequent re-renders should resume / no-op.
    const key = isUser ? null : (message.isNew ? content : `done:${content}`);

    // Non-animatable cases: user message OR already-shown assistant message.
    if (isUser || !message.isNew || !content) {
      if (intervalRef.current) { clearInterval(intervalRef.current); intervalRef.current = null; }
      setDisplayedContent(content);
      setIsTypingAnimation(false);
      typedIndexRef.current = content.length;
      animatedKeyRef.current = key;
      return;
    }

    // Already animating THIS exact message? Don't restart — a parent
    // re-render fired our effect but content + isNew haven't changed.
    if (animatedKeyRef.current === key && intervalRef.current) {
      return;
    }

    // Already finished animating this content? No-op.
    if (typedIndexRef.current >= content.length && animatedKeyRef.current === key) {
      setDisplayedContent(content);
      setIsTypingAnimation(false);
      return;
    }

    // Fresh message — kick off the animation, resuming from any prior
    // typed index (will be 0 on a true new message).
    animatedKeyRef.current = key;
    setIsTypingAnimation(true);
    if (typedIndexRef.current > content.length) typedIndexRef.current = 0;

    intervalRef.current = setInterval(() => {
      typedIndexRef.current += 3; // chars per tick
      if (typedIndexRef.current >= content.length) {
        setDisplayedContent(content);
        setIsTypingAnimation(false);
        typedIndexRef.current = content.length;
        clearInterval(intervalRef.current);
        intervalRef.current = null;
        // Mutate the local prop so this component's NEXT render won't
        // think isNew is still true (defensive — the source-state
        // update via `onAnimationDone` is the durable fix).
        message.isNew = false;
        // Notify the parent so it can flip isNew=false on the source
        // session message. Without this, a sibling re-render (from
        // sending another message) would re-derive enrichMessage with
        // isNew=true and re-trigger the typewriter on this bubble.
        onAnimationDone?.();
      } else {
        setDisplayedContent(content.substring(0, typedIndexRef.current));
      }
    }, 15);

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };
    // Deps: only the strings that, if they change, mean a different
    // animation should run. NOT `message` (unstable identity).
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [message.content, message.isNew, isUser]);

  // Markdown formatting:
  //   1. Pre-process `> [!info]` / `[!warning]` etc. blockquotes into
  //      <div class="callout-…"> blocks.
  //   2. After marked parses, post-process bare `[n]` markers in text
  //      nodes into <button class="cite-chip" data-n="n">n</button>
  //      so they read like ChatGPT's superscript citations.
  //   3. DOMPurify sanitises the lot.
  const formatText = (text) => {
    if (!text) return { __html: '' };
    try {
      const fixedLists = fixInlineNumberedLists(text);
      const withCallouts = preprocessCallouts(fixedLists);
      let html = marked.parse(withCallouts, { breaks: true, gfm: true });
      const validNums = (message.citations || []).map((c) => c.n);
      html = renderCitationChips(html, validNums);
      const clean = DOMPurify.sanitize(html, {
        ADD_ATTR: ['target', 'data-n'],
        ADD_TAGS: ['callout', 'sup'],
      });
      return { __html: clean };
    } catch (e) {
      console.error("Markdown parse error:", e);
      return { __html: text };
    }
  };

  // Click handler for citation chips — scrolls the bubble's Sources
  // pill open and flashes the matching reference.
  const handleBodyClick = (e) => {
    const chip = e.target.closest?.('.cite-chip');
    if (!chip) return;
    e.preventDefault();
    const detailsEl = e.currentTarget.parentElement?.querySelector('details.group\\/srcs')
      || e.currentTarget.closest('.relative')?.querySelector('details');
    if (detailsEl && !detailsEl.open) detailsEl.open = true;
    const n = chip.getAttribute('data-n');
    setTimeout(() => {
      detailsEl?.querySelector(`li[data-cite="${n}"]`)?.scrollIntoView({
        behavior: 'smooth', block: 'nearest',
      });
    }, 50);
  };

  // Text-to-Speech Logic
  const handleVoiceToggle = () => {
    if (!synthRef.current) return;

    if (isPlaying) {
      synthRef.current.cancel();
      setIsPlaying(false);
    } else {
      // Strip markdown tags to just get readable text
      const tempDiv = document.createElement('div');
      try {
        tempDiv.innerHTML = marked.parse(message.content || '');
      } catch (e) {
        tempDiv.innerHTML = message.content || '';
      }
      const textToSpeak = tempDiv.textContent || tempDiv.innerText || '';

      // Basic language detection (if it contains Hindi characters)
      const hasHindi = /[\u0900-\u097F]/.test(textToSpeak);
      const utterance = new SpeechSynthesisUtterance(textToSpeak);
      
      // Try to find a native Hindi voice if available
      const voices = synthRef.current.getVoices();
      let selectedVoice = null;
      if (hasHindi) {
        selectedVoice = voices.find(v => v.lang.includes('hi') || v.lang.includes('HI'));
      }
      
      utterance.lang = hasHindi ? 'hi-IN' : 'en-US';
      if (selectedVoice) {
        utterance.voice = selectedVoice;
      }
      
      utterance.rate = 1.0;
      utterance.pitch = 1.0;

      utterance.onend = () => setIsPlaying(false);
      utterance.onerror = () => setIsPlaying(false);

      synthRef.current.cancel(); // stop anything else
      window.dispatchEvent(new Event('dairybot_audio_start')); // notify other bubbles
      synthRef.current.speak(utterance);
      setIsPlaying(true);
    }
  };

  // Sync state and ensure only one plays
  useEffect(() => {
    const handleOtherPlay = () => setIsPlaying(false);
    window.addEventListener('dairybot_audio_start', handleOtherPlay);
    return () => {
      window.removeEventListener('dairybot_audio_start', handleOtherPlay);
      if (isPlaying && synthRef.current) {
        synthRef.current.cancel();
      }
    };
  }, [isPlaying]);

  if (message.role === 'system_info') {
    return (
      <div className="flex justify-center w-full my-4 animate-fade-in">
        <div
          className="px-4 py-1.5 rounded-full text-[11px] font-bold tracking-wide uppercase shadow-sm border flex items-center gap-2"
          style={{
            backgroundColor: 'var(--color-brand-soft)',
            borderColor: 'var(--color-border)',
            color: 'var(--color-brand-primary)',
          }}
        >
          <span className="material-symbols-outlined text-[14px]">info</span>
          {message.content}
        </div>
      </div>
    );
  }

  const TIER_COLOURS = {
    informational: 'bg-blue-50 text-blue-700 border-blue-200',
    caution: 'bg-amber-50 text-amber-800 border-amber-200',
    veterinary_urgent: 'bg-red-100 text-red-800 border-red-300',
  };

  // Specialist accent — primary hex still comes via `featurePrimary` (used
  // for borders and cite chips), but the bubble background reads from the
  // --feat-bubble-bg CSS var so dark mode auto-overrides correctly.
  const spec = message.specialist || null;
  const specAccent = message.featurePrimary || spec?.accent || 'var(--color-brand-primary)';
  const specIcon   = spec?.icon || 'smart_toy';

  return (
    <div className={`flex w-full ${isUser ? 'justify-end' : 'justify-start'} mb-6 px-4 md:px-0`}>
      <div className={`flex max-w-[92%] md:max-w-5xl 2xl:max-w-6xl gap-4 ${isUser ? 'flex-row-reverse' : 'flex-row'}`}>

        {/* Avatar — tinted with specialist accent */}
        {!isUser && (
          <div
            className="w-8 h-8 rounded-full text-white flex items-center justify-center flex-shrink-0 shadow-sm mt-1"
            style={{ backgroundColor: specAccent }}
            title={spec?.display_name || 'Lactara'}
          >
            <span className="material-symbols-outlined text-sm">{specIcon}</span>
          </div>
        )}

        {/* Message Container */}
        <div className={`relative flex flex-col group ${isUser ? 'items-end' : 'items-start'}`}>
          {/* Detected specialist + risk pill (assistant only) */}
          {!isUser && (message.module_id || message.risk_tier) && (
            <div className="flex items-center gap-1.5 mb-1.5 ml-1 flex-wrap">
              {message.module_id && (
                <span
                  className="text-[10px] font-bold uppercase tracking-wider rounded-full px-2 py-0.5 flex items-center gap-1 border"
                  style={{
                    backgroundColor: `color-mix(in srgb, ${specAccent} 14%, transparent)`,
                    borderColor: `color-mix(in srgb, ${specAccent} 35%, transparent)`,
                    color: specAccent,
                  }}
                >
                  <span className="material-symbols-outlined text-[12px]">{specIcon}</span>
                  {spec?.display_name || `Module ${message.module_id}`}
                </span>
              )}
              {message.risk_tier && message.risk_tier !== 'informational' && (
                <span className={`text-[10px] font-bold uppercase tracking-wider rounded-full px-2 py-0.5 border ${TIER_COLOURS[message.risk_tier] || ''}`}>
                  {message.risk_tier === 'veterinary_urgent' ? '⚠ Vet Urgent' : message.risk_tier}
                </span>
              )}
            </div>
          )}
          <div className={`text-[10px] text-gray-400 mb-1 opacity-0 group-hover:opacity-100 transition-opacity ${isUser ? 'mr-1' : 'ml-1'}`}>
            {message.timestamp || new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}
          </div>
          
          <div
            className={`px-5 py-3.5 rounded-2xl shadow-sm transition-all duration-500 font-medium ${
              isUser ? 'rounded-tr-sm' : 'rounded-tl-sm'
            }`}
            style={
              isUser
                ? {
                    // User bubble — primary brand brown with cream text.
                    backgroundColor: 'var(--color-brand-primary)',
                    color: '#FBF8F1',
                  }
                : {
                    // Assistant bubble — read from the feature CSS var so
                    // dark mode auto-swaps (see [data-theme="dark"] override
                    // in index.css).
                    backgroundColor: 'var(--feat-bubble-bg, var(--color-bg-tinted))',
                    color: 'var(--color-ink-primary)',
                    border: '1px solid var(--color-border)',
                    borderLeft: spec ? `3px solid ${specAccent}` : undefined,
                    borderTopLeftRadius: spec ? '4px' : undefined,
                  }
            }
          >
            {message.image && (
              <img 
                src={message.image} 
                alt="User upload" 
                className="max-w-[250px] md:max-w-[350px] rounded-lg mb-3 shadow-sm border border-gray-200" 
              />
            )}
            
            {message.content && (
              <div
                className="markdown-body text-[16px] md:text-[17px] lg:text-[18px] break-words"
                style={{ '--cite-accent': specAccent }}
                onClick={handleBodyClick}
                dangerouslySetInnerHTML={formatText(displayedContent + (isTypingAnimation ? '<span class="animate-pulse">|</span>' : ''))}
              />
            )}
          </div>

          {/* Collapsible Sources pill — shown only when the answer has
              real citations and we're not still typing. */}
          {!isUser && !isTypingAnimation && message.citations?.length > 0 && (
            <SourcesPill citations={message.citations} accent={specAccent} isDarkMode={isDarkMode} />
          )}

          {/* Assistant Actions (TTS + Followups) - Hidden during streaming */}
          {!isUser && !isTypingAnimation && (
            <div className="mt-2 flex flex-col gap-2">
              <div className="flex items-center gap-2">
                <button
                  onClick={handleVoiceToggle}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium transition-all border opacity-0 group-hover:opacity-100 focus:opacity-100"
                  style={
                    isPlaying
                      ? {
                          backgroundColor: 'var(--color-brand-soft)',
                          color: 'var(--color-brand-primary)',
                          borderColor: 'var(--color-brand-primary)',
                          opacity: 1,
                        }
                      : {
                          color: 'var(--color-ink-muted)',
                          borderColor: 'transparent',
                          backgroundColor: 'transparent',
                        }
                  }
                  title="Listen to response"
                >
                  <span className="material-symbols-outlined text-[16px]">
                    {isPlaying ? 'pause_circle' : 'volume_up'}
                  </span>
                  {isPlaying ? (
                    <div className="flex items-center gap-0.5 h-3 ml-0.5">
                      <div className="waveform-bar"></div>
                      <div className="waveform-bar"></div>
                      <div className="waveform-bar"></div>
                      <div className="waveform-bar"></div>
                    </div>
                  ) : 'Read aloud'}
                </button>
                <button 
                  onClick={onSave}
                  className={`group/btn relative flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium transition-all ${
                    isSaved 
                      ? 'bg-yellow-100 text-yellow-700 shadow-inner' 
                      : isDarkMode
                        ? 'text-gray-400 hover:bg-[#222826] hover:text-[#EAEAEA] border border-transparent hover:border-[#2a3330] opacity-0 group-hover:opacity-100 focus:opacity-100'
                        : 'text-gray-400 hover:bg-gray-100 hover:text-gray-700 border border-transparent hover:border-gray-200 opacity-0 group-hover:opacity-100 focus:opacity-100'
                  }`}
                >
                  <span className="material-symbols-outlined text-[16px]">
                    {isSaved ? 'bookmark' : 'bookmark_border'}
                  </span>
                  {isSaved ? 'Saved' : 'Save'}
                  <span className="absolute -top-8 left-1/2 -translate-x-1/2 bg-gray-800 text-white text-[10px] py-1 px-2 rounded opacity-0 group-hover/btn:opacity-100 transition-opacity whitespace-nowrap pointer-events-none z-10">
                    {isSaved ? 'Saved' : 'Save Message'}
                  </span>
                </button>
                
                <button 
                  onClick={() => navigator.clipboard.writeText(message.content)}
                  className={`group/btn relative flex items-center gap-1.5 px-2 py-1.5 rounded-full text-xs font-medium text-gray-400 hover:scale-110 transition-all opacity-0 group-hover:opacity-100 focus:opacity-100 ${isDarkMode ? 'hover:bg-[#222826] hover:text-[#EAEAEA]' : 'hover:bg-gray-100 hover:text-gray-700'}`}
                >
                  <span className="material-symbols-outlined text-[16px]">content_copy</span>
                  <span className="absolute -top-8 left-1/2 -translate-x-1/2 bg-gray-800 text-white text-[10px] py-1 px-2 rounded opacity-0 group-hover/btn:opacity-100 transition-opacity whitespace-nowrap pointer-events-none z-10">
                    Copy Text
                  </span>
                </button>
                
                <button 
                  onClick={() => onAction && onAction('explain_simpler')}
                  className={`group/btn relative flex items-center gap-1.5 px-2 py-1.5 rounded-full text-xs font-medium text-gray-400 hover:scale-110 transition-all opacity-0 group-hover:opacity-100 focus:opacity-100 ${isDarkMode ? 'hover:bg-[#222826] hover:text-[#EAEAEA]' : 'hover:bg-gray-100 hover:text-gray-700'}`}
                >
                  <span className="material-symbols-outlined text-[16px]">psychology</span>
                  <span className="absolute -top-8 left-1/2 -translate-x-1/2 bg-gray-800 text-white text-[10px] py-1 px-2 rounded opacity-0 group-hover/btn:opacity-100 transition-opacity whitespace-nowrap pointer-events-none z-10">
                    Explain Simpler
                  </span>
                </button>

                <button 
                  onClick={() => onAction && onAction('regenerate')}
                  className={`group/btn relative flex items-center gap-1.5 px-2 py-1.5 rounded-full text-xs font-medium text-gray-400 transition-all opacity-0 group-hover:opacity-100 focus:opacity-100 ${isDarkMode ? 'hover:bg-[#222826] hover:text-[#EAEAEA]' : 'hover:bg-gray-100 hover:text-gray-700'}`}
                >
                  <span className="material-symbols-outlined text-[16px]">refresh</span>
                  <span className="absolute -top-8 left-1/2 -translate-x-1/2 bg-gray-800 text-white text-[10px] py-1 px-2 rounded opacity-0 group-hover/btn:opacity-100 transition-opacity whitespace-nowrap pointer-events-none z-10">
                    Regenerate
                  </span>
                </button>
              </div>

              {/* Follow-up suggestions — chips tinted with the active
                  feature accent so they preview the next-question theme. */}
              {message.followups && message.followups.length > 0 && (
                <div className="flex flex-wrap gap-2 mt-2">
                  {message.followups.map((f, i) => (
                    <button
                      key={i}
                      onClick={() => onFollowupClick(f)}
                      className="text-xs px-3 py-1.5 rounded-full transition-colors shadow-sm border"
                      style={{
                        backgroundColor: 'var(--color-bg-elevated)',
                        borderColor: `color-mix(in srgb, ${specAccent} 35%, var(--color-border))`,
                        color: specAccent,
                      }}
                      onMouseEnter={(e) => {
                        e.currentTarget.style.backgroundColor = `color-mix(in srgb, ${specAccent} 10%, var(--color-bg-elevated))`;
                      }}
                      onMouseLeave={(e) => {
                        e.currentTarget.style.backgroundColor = 'var(--color-bg-elevated)';
                      }}
                    >
                      {f}
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

/* ─────────────────────────────────────────────────────────────────────────
   SourcesPill — collapsible "📚 N sources" disclosure under the bubble.
   Closed by default. Mirrors the ChatGPT / Claude pattern: don't dump the
   full reference list inline; show it on demand.
   ───────────────────────────────────────────────────────────────────────── */
function SourcesPill({ citations, accent = '#0F4C3A', isDarkMode }) {
  if (!citations || citations.length === 0) return null;
  const tint = `color-mix(in srgb, ${accent} 12%, transparent)`;
  const border = `color-mix(in srgb, ${accent} 30%, transparent)`;
  // Background hover tint for clickable source rows.
  const rowHoverBg = `color-mix(in srgb, ${accent} 8%, transparent)`;

  // For sources without a real URL we generate a Google Scholar search
  // link from the title + snippet. Gives the user an internet escape
  // hatch when the corpus's URL is empty or the PDF link isn't useful.
  const scholarUrl = (c) => {
    const q = encodeURIComponent(`${c.title || ''} ${c.snippet || ''}`.trim().slice(0, 220));
    return `https://scholar.google.com/scholar?q=${q}`;
  };
  const webUrl = (c) => {
    const q = encodeURIComponent(`${c.title || ''} dairy ${c.snippet || ''}`.trim().slice(0, 220));
    return `https://www.google.com/search?q=${q}`;
  };

  return (
    <details className="mt-2 group/srcs w-full max-w-2xl">
      <summary
        className="cursor-pointer list-none flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold border w-fit transition-colors hover:brightness-105"
        style={{ backgroundColor: tint, borderColor: border, color: accent }}
      >
        <span className="material-symbols-outlined text-[14px]">menu_book</span>
        {citations.length} source{citations.length === 1 ? '' : 's'}
        <span className="material-symbols-outlined text-[14px] transition-transform group-open/srcs:rotate-180">expand_more</span>
      </summary>

      <ol
        className={`mt-3 space-y-2 text-[12px]`}
      >
        {citations.map((c) => {
          const yr = c.year ? ` (${c.year})` : '';
          const pg = c.page ? ` · p. ${c.page}` : '';
          const hasRealUrl = !!c.url;
          const isWeb  = c.origin === 'web';
          // Honest labelling: never silently substitute a fabricated
          // Scholar-search URL for a missing real link. If the chunk has
          // no real source, mark it as a local-PDF reference and let the
          // user decide whether to escape-hatch to Scholar via the
          // explicit footer button.
          const sourceIcon =
            isWeb ? 'language' :
            hasRealUrl ? 'description' :
            'menu_book';
          const sourceLabel =
            isWeb ? `live web · ${c.authors || 'source'} ↗` :
            hasRealUrl ? 'opens PDF ↗' :
            'local PDF — no public link';

          return (
            <li
              key={c.n}
              data-cite={c.n}
              className="leading-snug rounded-lg border transition-all"
              style={{
                borderColor: border,
                backgroundColor: 'var(--color-bg-elevated)',
              }}
            >
              {/* Title row. Becomes a link only when there's a REAL URL —
                  no fabricated Scholar fallbacks here. Local-PDF chunks
                  render as plain rows so the user isn't tricked into
                  thinking there's a public source. */}
              {hasRealUrl ? (
                <a
                  href={c.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-start gap-2 p-2.5 hover:no-underline"
                  style={{ color: 'inherit' }}
                  onMouseEnter={(e) => (e.currentTarget.parentElement.style.backgroundColor = rowHoverBg)}
                  onMouseLeave={(e) => (e.currentTarget.parentElement.style.backgroundColor = 'var(--color-bg-elevated)')}
                >
                  <CitationBody
                    c={c} accent={accent} tint={tint}
                    sourceIcon={sourceIcon} sourceLabel={sourceLabel}
                    isWeb={isWeb} hasRealUrl yr={yr} pg={pg}
                  />
                </a>
              ) : (
                <div className="flex items-start gap-2 p-2.5">
                  <CitationBody
                    c={c} accent={accent} tint={tint}
                    sourceIcon={sourceIcon} sourceLabel={sourceLabel}
                    isWeb={isWeb} hasRealUrl={false} yr={yr} pg={pg}
                  />
                </div>
              )}
              {/* Footer: explicit "Web search / Scholar" buttons. These
                  go to a Google-search query (clearly labelled), so the
                  user never confuses them with the real source link on
                  the title row. */}
              <div
                className="px-2.5 py-1 border-t flex items-center justify-end gap-3 text-[10px]"
                style={{ borderColor: border }}
              >
                <a
                  href={webUrl(c)}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center gap-0.5 hover:underline"
                  style={{ color: 'var(--color-ink-muted)' }}
                  title="Cross-check this fact via Google web search"
                  onClick={(e) => e.stopPropagation()}
                >
                  <span className="material-symbols-outlined text-[12px]" aria-hidden>language</span>
                  Web search
                </a>
                <a
                  href={scholarUrl(c)}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center gap-0.5 hover:underline"
                  style={{ color: 'var(--color-ink-muted)' }}
                  title="Find peer-reviewed papers on this topic"
                  onClick={(e) => e.stopPropagation()}
                >
                  <span className="material-symbols-outlined text-[12px]" aria-hidden>school</span>
                  Scholar
                </a>
              </div>
            </li>
          );
        })}
      </ol>
    </details>
  );
}

/* Body of one citation row. Extracted so we can render either inside an
 * <a> (when the chunk has a real URL) or a plain <div> (local-PDF chunks
 * with no public link), without duplicating the whole layout. */
function CitationBody({ c, accent, tint, sourceIcon, sourceLabel, isWeb, hasRealUrl, yr, pg }) {
  return (
    <>
      <span
        className="font-mono font-bold flex items-center justify-center rounded-md flex-shrink-0"
        style={{
          width: '24px', height: '24px',
          backgroundColor: tint, color: accent, fontSize: '11px',
        }}
      >
        {c.n}
      </span>

      <div className="flex-1 min-w-0">
        <div className="font-semibold flex items-center gap-1.5" style={{ color: 'var(--color-ink-primary)' }}>
          <span
            className="material-symbols-outlined text-[14px] flex-shrink-0"
            style={{ color: accent, opacity: 0.75 }}
            aria-hidden
          >{sourceIcon}</span>
          <span className="truncate">{c.title || '(untitled chunk)'}</span>
          {hasRealUrl && (
            <span
              className="material-symbols-outlined text-[14px] flex-shrink-0"
              style={{ color: accent }}
              aria-hidden
            >open_in_new</span>
          )}
        </div>
        {(c.authors && c.authors !== '—') || c.year || c.page ? (
          <div className="text-[11px]" style={{ color: 'var(--color-ink-secondary)' }}>
            {c.authors && c.authors !== '—' ? c.authors : ''}{yr}{pg}
          </div>
        ) : null}
        {c.snippet && (
          <div
            className="text-[10.5px] mt-1 italic line-clamp-2"
            style={{ color: 'var(--color-ink-muted)' }}
          >
            &ldquo;{c.snippet}&rdquo;
          </div>
        )}
        <div className="flex items-center gap-2 mt-1.5 text-[9.5px] uppercase tracking-wider" style={{ color: 'var(--color-ink-muted)' }}>
          <span
            className="px-1.5 py-0.5 rounded font-bold"
            style={{
              backgroundColor: isWeb ? 'color-mix(in srgb, var(--color-info) 15%, transparent)' : tint,
              color: isWeb ? 'var(--color-info)' : accent,
            }}
          >
            {isWeb ? 'WEB' : 'CORPUS'}
          </span>
          <span>{(c.source_type || 'other').replace('_', ' ')}</span>
          <span>·</span>
          <span>ev. lvl {c.evidence_level ?? 3}</span>
          <span style={{ color: accent }}>· {sourceLabel}</span>
        </div>
      </div>
    </>
  );
}
