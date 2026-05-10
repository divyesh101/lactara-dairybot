import { useState, useEffect, useRef } from 'react';
import { useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import ErrorBoundary from './components/ErrorBoundary';
import ChatWindow from './components/ChatWindow';
import ReferencesPanel from './components/ReferencesPanel';
import CalculatorsModal from './components/CalculatorsModal';
import LandingPage from './components/LandingPage';
import MessageBubble from './components/MessageBubble';
import { Button, SegmentedControl } from './components/primitives';
import useSpecialistTheme from './hooks/useSpecialistTheme';

const API_URL = 'http://127.0.0.1:8000';

// Wait `ms` then resolve.
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// fetch() but retries on transient network errors (TypeError: Failed to fetch),
// which is exactly the class of error you get when the backend is briefly
// down or still warming up. Throws the last error if every attempt fails.
// AbortError (user clicked Stop) bubbles out immediately — no retry.
async function fetchWithRetry(input, init, { attempts = 4, baseDelay = 800 } = {}) {
  let lastErr;
  for (let i = 0; i < attempts; i++) {
    try {
      return await fetch(input, init);
    } catch (e) {
      // User-initiated abort: don't retry.
      if (e?.name === 'AbortError') throw e;
      lastErr = e;
      if (i < attempts - 1) await sleep(baseDelay * Math.pow(2, i));
    }
  }
  throw lastErr;
}

function App() {
  const location = useLocation();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();

  // Top-level "view" is now derived from the URL.
  //   /         -> landing
  //   /chat     -> chat (with optional ?specialist=X and ?saved=1)
  const isLanding = location.pathname === '/' || location.pathname === '';
  const isSavedView = searchParams.get('saved') === '1';
  const [sessions, setSessions] = useState(() => {
    const saved = localStorage.getItem('dairybot_sessions');
    return saved ? JSON.parse(saved) : [{ id: 1, title: 'New Dairy Chat', messages: [], timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) }];
  });
  const [currentSessionId, setCurrentSessionId] = useState(1);
  const [language, setLanguage] = useState('english');
  const [isTyping, setIsTyping] = useState(false);
  // True only while a Deep Research request is in flight. Lets the
  // typing indicator say "Searching live web sources..." instead of
  // the generic dots, so the user keeps the visual reassurance that
  // their click on 🔍 actually took effect.
  const [isDeepResearching, setIsDeepResearching] = useState(false);
  // References panel opens by default once we have citations to show.
  const [showReferences, setShowReferences] = useState(true);
  // Calculators popup — opens via the Tools icon in the chat header.
  // Closed by default; the bot tells users where the icon is.
  const [showCalculators, setShowCalculators] = useState(false);
  // Track whether the viewport is wide enough for the references panel
  // to be a fixed right rail (lg+ = 1024 px). Below that, it renders as
  // a bottom drawer and we don't shrink the chat shell.
  const [isWideScreen, setIsWideScreen] = useState(() =>
    typeof window !== 'undefined'
      ? window.matchMedia('(min-width: 1024px)').matches
      : true,
  );
  useEffect(() => {
    const mq = window.matchMedia('(min-width: 1024px)');
    const onChange = (e) => setIsWideScreen(e.matches);
    mq.addEventListener('change', onChange);
    return () => mq.removeEventListener('change', onChange);
  }, []);
  const [savedMessages, setSavedMessages] = useState([]);
  // Filter for the chat-history list in the sidebar.
  const [historyQuery, setHistoryQuery] = useState('');
  // Auto-route theme: when no specialist is pinned, the last response's
  // module_id drives the visible UI theme so the shell shifts to match
  // the specialist that just answered. Reset on session change.
  const [routedModule, setRoutedModule] = useState(null);
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);

  // Modular Dairy Supply Chain state
  const [modules, setModules] = useState([]);
  const [calculators, setCalculators] = useState([]);
  const [stats, setStats] = useState(null);   // /stats payload — feeds the landing page
  const [pinnedModule, setPinnedModule] = useState(null);
  const [lastResponse, setLastResponse] = useState(null); // {module_id, citations, provenance, risk_tier, ...}
  // 'checking' on first paint, 'warming_up' while embedding model loads,
  // 'ready' once /health.ready is true, 'down' if we've been polling >60 s.
  const [backendStatus, setBackendStatus] = useState('checking');
  // {label, key} so the "Switching to X" toast animates on every change.
  const [switchToast, setSwitchToast] = useState(null);
  
  // Theme initialization (localStorage -> System Preference -> false)
  const [isDarkMode, setIsDarkMode] = useState(() => {
    const savedTheme = localStorage.getItem('dairybot_theme');
    if (savedTheme) return savedTheme === 'dark';
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
  });

  useEffect(() => {
    // v2 design tokens use [data-theme="dark|light"]; legacy components
    // still read the `.dark` class — set both so nothing breaks during the
    // recolor migration.
    document.documentElement.classList.toggle('dark', isDarkMode);
    document.documentElement.setAttribute('data-theme', isDarkMode ? 'dark' : 'light');
    localStorage.setItem('dairybot_theme', isDarkMode ? 'dark' : 'light');
  }, [isDarkMode]);

  // Sync pinned module both ways with the ?specialist=X URL param so
  // /chat?specialist=E from the landing-page tile lands the user already
  // scoped to the Dairy Process Engineer.
  useEffect(() => {
    if (isLanding) return;
    const fromUrl = searchParams.get('specialist');
    if (fromUrl && fromUrl !== pinnedModule) {
      setPinnedModule(fromUrl);
    } else if (!fromUrl && pinnedModule) {
      // Reflect a manual pin set inside the bot back into the URL
      const next = new URLSearchParams(searchParams);
      next.set('specialist', pinnedModule);
      setSearchParams(next, { replace: true });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams, pinnedModule, isLanding]);

  // Language change notification
  useEffect(() => {
    if (!isLanding && !isSavedView && currentSession) {
      const langName = language === 'hindi' ? 'Hindi 🇮🇳' : 'English 🇺🇸';
      const notificationMsg = {
        role: 'system_info',
        content: `Language switched to ${langName}`,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      };
      
      // Only add if the last message isn't already this notification
      setSessions(prev => prev.map(s => {
        if (s.id === currentSessionId) {
          const lastMsg = s.messages[s.messages.length - 1];
          if (lastMsg?.role === 'system_info' && lastMsg.content.includes(langName)) return s;
          return { ...s, messages: [...s.messages, notificationMsg] };
        }
        return s;
      }));
    }
  }, [language]);

  // Listen for OS theme changes...

  // Load from LocalStorage for sessions. Strip `isNew` from every
  // restored message — that flag drives the typewriter animation, and
  // a freshly-loaded chat from history should appear instantly, not
  // re-type itself character-by-character.
  useEffect(() => {
    const storedSessions = localStorage.getItem('dairybot_react_memory_v2');
    if (storedSessions) {
      try {
        const parsed = JSON.parse(storedSessions);
        const sanitized = parsed.map((s) => ({
          ...s,
          messages: (s.messages || []).map((m) => ({ ...m, isNew: false })),
        }));
        setSessions(sanitized);
      } catch {
        /* corrupt storage — ignore */
      }
    }

    const storedMessages = localStorage.getItem('dairybot_saved_messages');
    if (storedMessages) setSavedMessages(JSON.parse(storedMessages));
  }, []);

  // Poll /health until the backend reports `ready: true`, then load catalogues.
  // This keeps polling forever (with a stretched cadence after the first
  // minute) so a temporary backend restart auto-recovers without a refresh.
  useEffect(() => {
    let cancelled = false;
    const start = Date.now();

    const loadCatalogues = async () => {
      try {
        const [mRes, cRes, sRes] = await Promise.all([
          fetch(`${API_URL}/modules`).then((r) => r.json()),
          fetch(`${API_URL}/calculators`).then((r) => r.json()),
          fetch(`${API_URL}/stats`).then((r) => r.json()).catch(() => null),
        ]);
        if (cancelled) return;
        if (mRes?.modules) setModules(mRes.modules);
        if (cRes?.calculators) setCalculators(cRes.calculators);
        if (sRes?.status === 'success') setStats(sRes);
      } catch (e) {
        console.warn('Catalogue load failed; will retry when backend reports ready.', e);
      }
    };

    const poll = async () => {
      while (!cancelled) {
        try {
          const r = await fetch(`${API_URL}/health`, { cache: 'no-store' });
          const data = await r.json();
          if (data?.ready) {
            if (!cancelled) {
              setBackendStatus('ready');
              await loadCatalogues();
            }
            // Once ready, slow the poll way down — we only need to detect
            // the backend going down, not warming up.
            await sleep(15000);
            continue;
          }
          if (!cancelled) setBackendStatus('warming_up');
        } catch (e) {
          if (!cancelled) {
            const elapsed = Date.now() - start;
            setBackendStatus(elapsed > 60000 ? 'down' : 'warming_up');
          }
        }
        await sleep(1500);
      }
    };

    poll();
    return () => { cancelled = true; };
  }, []);

  // Save to LocalStorage
  useEffect(() => {
    localStorage.setItem('dairybot_react_memory_v2', JSON.stringify(sessions));
  }, [sessions]);

  useEffect(() => {
    localStorage.setItem('dairybot_saved_messages', JSON.stringify(savedMessages));
  }, [savedMessages]);

  const currentSession = sessions.find(s => s.id === currentSessionId) || null;
  // Effective module driving the visible UI theme.
  //   1. User pin always wins (Sidebar selection)
  //   2. Otherwise the last router-chosen module (set in sendMessage)
  //   3. Otherwise null → neutral cream chrome
  const displayedModule = pinnedModule || routedModule;
  const activeSpec  = displayedModule ? modules.find((m) => m.id === displayedModule) : null;
  const activeTheme = useSpecialistTheme(activeSpec);

  // Reset the routed-theme cache whenever the user opens a different chat
  // session — otherwise the new chat would inherit the prior conversation's
  // theme until the first response arrives.
  useEffect(() => {
    setRoutedModule(null);
  }, [currentSessionId]);

  // Show a brief "Switching to X" toast whenever the pinned module
  // changes — silent on first mount and on un-pin (no toast for null).
  const lastPinnedRef = useRef(pinnedModule);
  useEffect(() => {
    if (lastPinnedRef.current === pinnedModule) return;
    lastPinnedRef.current = pinnedModule;
    if (!pinnedModule) return;
    const m = modules.find((x) => x.id === pinnedModule);
    if (!m) return;
    const key = `${pinnedModule}-${Date.now()}`;
    setSwitchToast({ label: m.display_name || m.title, key });
    const t = setTimeout(() => {
      // Only clear if this is still the most recent toast.
      setSwitchToast((cur) => (cur?.key === key ? null : cur));
    }, 2200);
    return () => clearTimeout(t);
  }, [pinnedModule, modules]);

  const handleStart = (specialistId = null) => {
    if (sessions.length === 0) createNewSession();
    else if (!currentSessionId) setCurrentSessionId(sessions[0].id);
    if (specialistId) {
      navigate(`/chat?specialist=${specialistId}`);
      setPinnedModule(specialistId);
    } else {
      navigate('/chat');
    }
  };

  const createNewSession = () => {
    const newId = 'session_' + Date.now();
    setSessions(prev => [{
      id: newId,
      title: 'New Conversation',
      timestamp: new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'}),
      messages: []
    }, ...prev]);
    setCurrentSessionId(newId);
  };

  const deleteSession = (id) => {
    setSessions(prev => {
      const newSessions = prev.filter(s => s.id !== id);
      if (currentSessionId === id) setCurrentSessionId(newSessions.length > 0 ? newSessions[0].id : null);
      return newSessions;
    });
  };

  const handleSaveMessage = (content) => {
    setSavedMessages(prev => {
      // Avoid exact duplicates
      if (prev.some(m => m.content === content)) return prev;
      return [{
        id: 'msg_' + Date.now(),
        content,
        timestamp: new Date().toLocaleString()
      }, ...prev];
    });
  };

  const deleteSavedMessage = (id) => {
    setSavedMessages(prev => prev.filter(m => m.id !== id));
  };

  const generateTitle = async (text, sessionId) => {
    try {
      const res = await fetch(`${API_URL}/summarize`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text })
      });
      const data = await res.json();
      if (data.status === 'success') {
        setSessions(prev => prev.map(s => s.id === sessionId ? { ...s, title: data.title } : s));
      }
    } catch (e) {
      console.error("Title generation failed", e);
    }
  };

  // Holds the AbortController for the currently in-flight chat request
  // so the user can hit Stop and we can hard-cancel both the network
  // request AND the typing animation that follows.
  const inflightRef = useRef(null);

  const stopGenerating = () => {
    inflightRef.current?.abort();
    inflightRef.current = null;
    setIsTyping(false);
  };

  const sendMessage = async (text, imageBase64 = null, opts = {}) => {
    const deepResearch = !!opts.deepResearch;
    if (!text && !imageBase64) return;

    const isFirstMessage = !currentSession || currentSession.messages.length === 0;

    const newUserMsg = { role: 'user', content: text, image: imageBase64 };

    setSessions(prev => prev.map(s => s.id === currentSessionId ? {
      ...s, timestamp: new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'}), messages: [...s.messages, newUserMsg]
    } : s));

    if (isFirstMessage && text) {
      // Async generate title in background
      generateTitle(text, currentSessionId);
    }

    setIsTyping(true);
    // Track whether THIS request is a Deep Research call so the typing
    // indicator can advertise it ("Searching live web sources…").
    if (deepResearch) setIsDeepResearching(true);
    // Auto-open the references panel as soon as a query is sent so it's
    // already in place by the time citations land. The chat shell smoothly
    // shrinks to make room (see paddingRight transition on <main> below).
    if (!isSavedView) setShowReferences(true);
    // Wire up an AbortController so the Stop button can cancel mid-request.
    const controller = new AbortController();
    inflightRef.current = controller;

    const historyForApi = currentSession ? currentSession.messages.map(m => ({
      role: m.role, content: m.content
    })) : [];

    try {
      // Send the RAW user query. fetchWithRetry handles transient "Failed
      // to fetch" (backend restart, brief warm-up window) without
      // bubbling an error to the user, but bails immediately on
      // AbortError (user pressed Stop).
      const response = await fetchWithRetry(`${API_URL}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: text || "Please analyze this image.",
          language,
          image_data: imageBase64,
          chat_history: historyForApi,
          manual_module: pinnedModule || undefined,
          deep_research: deepResearch,
        }),
        signal: controller.signal,
      });

      setIsTyping(false);

      // Parse JSON response first so we can read any error payload
      let data;
      try {
        data = await response.json();
      } catch (e) {
        // If JSON is malformed, treat it as a generic error
        throw new Error("Invalid server response");
      }

      // HTTP‑level errors (e.g., 429, 500)
      if (!response.ok) {
        const errMsg = data.error || `Server error ${response.status}`;
        throw new Error(errMsg);
      }

      // Application‑level status
      if (data.status !== 'success') {
        const errMsg = data.error || "Failed to process";
        throw new Error(errMsg);
      }

      // Success path – add the bot message with full provenance bundle
      const newBotMsg = {
        role: 'assistant',
        content: data.response,
        followups: data.followups,
        isNew: true,
        module_id: data.module_id,
        risk_tier: data.risk_tier,
        citations: data.citations || [],
        provenance: data.provenance || null,
      };
      setLastResponse(data);
      // Auto-route theme shift: if the user hasn't pinned a specialist,
      // adopt whichever specialist the router just used so the UI dresses
      // itself in that theme. The 400 ms transition on [data-feature-theme]
      // makes this a smooth cross-fade. If a manual pin is set, leave the
      // routed cache alone — the user's choice wins.
      if (!pinnedModule && data.module_id) {
        setRoutedModule(data.module_id);
      }
      setSessions(prev =>
        prev.map(s =>
          s.id === currentSessionId
            ? {
                ...s,
                timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
                messages: [...s.messages, newBotMsg],
              }
            : s,
        ),
      );
    } catch (error) {
      setIsTyping(false);
      // User pressed Stop — silently drop, no error bubble. The user
      // already knows they cancelled.
      if (error?.name === 'AbortError') {
        return;
      }
      console.error("Chat Error:", error);
      const errorMsg = {
        role: 'assistant',
        content: `**Error:** ${error.message || "Unknown error"}.

Please check:
1. Is the backend running at \`${API_URL}\`?
2. Is your internet connection active?
3. Check the backend console for more details.`
      };
      setSessions(prev => prev.map(s => s.id === currentSessionId ? { ...s, messages: [...s.messages, errorMsg] } : s));
    } finally {
      // Clear the controller reference so the Stop button hides on the
      // next render cycle. Also clear the Deep Research indicator —
      // the in-flight request is over (success, error, or abort).
      inflightRef.current = null;
      setIsDeepResearching(false);
    }
  };

  const shareSession = async () => {
    if (!currentSession) return;
    const chatText = currentSession.messages
      .map(m => `${m.role.toUpperCase()}: ${m.content}`)
      .join('\n\n');
    
    try {
      await navigator.clipboard.writeText(chatText);
      alert('Chat content copied to clipboard! Ready to share.');
    } catch (err) {
      console.error('Failed to copy chat:', err);
    }
  };

  if (isLanding) {
    return (
      <LandingPage
        onStart={handleStart}
        modules={modules}
        stats={stats}
        calculators={calculators}
      />
    );
  }

  return (
    <ErrorBoundary><div
      className="flex h-screen w-full overflow-hidden font-sans"
      data-feature-theme={displayedModule || undefined}
      style={{ backgroundColor: 'var(--color-bg-primary)' }}
    >
      {backendStatus !== 'ready' && (
        <BackendStatusBanner status={backendStatus} apiUrl={API_URL} />
      )}
      {switchToast && (
        <SwitchToast key={switchToast.key} label={switchToast.label} />
      )}
      <Sidebar
        sessions={sessions}
        currentSessionId={currentSessionId}
        onSelectSession={(id) => {
          setCurrentSessionId(id);
          if (isSavedView) {
            const next = new URLSearchParams(searchParams);
            next.delete('saved');
            setSearchParams(next, { replace: true });
          }
        }}
        onNewSession={createNewSession}
        onDeleteSession={deleteSession}
        onOpenSavedMessages={() => {
          const next = new URLSearchParams(searchParams);
          next.set('saved', '1');
          setSearchParams(next, { replace: true });
        }}
        isDarkMode={isDarkMode}
        setIsDarkMode={setIsDarkMode}
        isCollapsed={isSidebarCollapsed}
        onToggleCollapse={() => setIsSidebarCollapsed(!isSidebarCollapsed)}
        pinnedModule={pinnedModule}
        historyQuery={historyQuery}
        onChangeHistoryQuery={setHistoryQuery}
      />

      <main
        className="flex-1 flex flex-col h-full relative max-w-full z-10 min-w-0 min-h-0"
        style={{
          // When a feature is active (pinned OR auto-routed), --feat-shell-bg
          // is set on the chat-shell <div data-feature-theme=...> ancestor
          // and we pick it up here. Falls back to the global cream surface
          // when no specialist is yet active.
          backgroundColor: displayedModule ? 'var(--feat-shell-bg)' : 'var(--color-bg-primary)',
          // Shrink to make room for the right-side references rail when
          // it's open AND we're on a desktop-wide screen (it renders as a
          // bottom drawer below lg, where shrinking would look broken).
          // 340 px matches the panel width; the transition syncs visually
          // with the panel's own slide-in (300 ms ease-in-out).
          paddingRight:
            showReferences && !isSavedView && isWideScreen ? 340 : 0,
          transition:
            'background-color 500ms ease, padding-right 300ms ease-in-out',
        }}
      >
        <ChatHeader
          currentSession={currentSession}
          activeSpec={activeSpec}
          activeTheme={activeTheme}
          isSidebarCollapsed={isSidebarCollapsed}
          onToggleSidebar={() => setIsSidebarCollapsed(!isSidebarCollapsed)}
          onHome={() => navigate('/')}
          onShare={shareSession}
          onOpenCalculators={() => setShowCalculators(true)}
          isDarkMode={isDarkMode}
          onToggleTheme={() => setIsDarkMode(!isDarkMode)}
          language={language}
          onChangeLanguage={setLanguage}
          modules={modules}
          pinnedModule={pinnedModule}
          onPinModule={(id) => {
            const hasUserMessages = (currentSession?.messages || [])
              .some((m) => m.role === 'user');
            const isMidConversation = hasUserMessages && id !== pinnedModule;

            const apply = () => {
              setPinnedModule(id);
              const next = new URLSearchParams(searchParams);
              if (id) next.set('specialist', id); else next.delete('specialist');
              setSearchParams(next, { replace: true });
              if (currentSession && id) {
                const spec = modules.find((m) => m.id === id);
                setSessions((prev) => prev.map((s) => s.id === currentSessionId ? {
                  ...s,
                  messages: [...s.messages, {
                    role: 'system_info',
                    content: `Switched to ${spec?.display_name || id}. Previous context preserved; retrieval now scoped to ${spec?.title || id}.`,
                    timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
                  }],
                } : s));
              }
            };

            if (isMidConversation) {
              const target = modules.find((m) => m.id === id);
              const ok = window.confirm(
                `Switch to ${target?.display_name || id} mid-conversation?\n\n` +
                `Your message history is preserved, but follow-up answers will be ` +
                `scoped to ${target?.title || id} retrieval.`,
              );
              if (!ok) return;
            }
            apply();
          }}
          isSavedView={isSavedView}
        />

        {isSavedView ? (
          <div className={`flex-1 overflow-y-auto p-6 ${isDarkMode ? 'bg-[#0F1110]' : 'bg-slate-50'}`}>
            <div className="max-w-4xl mx-auto">
              <div className="flex items-center gap-3 mb-8">
                <span className={`material-symbols-outlined text-3xl ${isDarkMode ? 'text-[#7FB77E]' : 'text-green-600'}`}>bookmark</span>
                <h2 className={`text-3xl font-bold ${isDarkMode ? 'text-[#F4EAD5]' : 'text-gray-800'}`}>Saved Messages</h2>
              </div>
              
              {savedMessages.length === 0 ? (
                <div className="text-center py-20 text-gray-500">
                  <span className="material-symbols-outlined text-5xl text-gray-300 mb-4 block">bookmark_border</span>
                  <p>You haven't saved any messages yet.</p>
                  <p className="text-sm mt-2">Click the bookmark icon on any AI response to save it here.</p>
                </div>
              ) : (
                <div className="space-y-4 animate-fade-in-up">
                  {savedMessages.map(msg => (
                    <div key={msg.id} className="relative group transition-all duration-300">
                      <div className="absolute right-0 top-0 z-20 flex gap-2 opacity-0 group-hover:opacity-100 transition-opacity bg-white/50 backdrop-blur-sm p-1 rounded-bl-lg rounded-tr-lg">
                        <button onClick={() => navigator.clipboard.writeText(msg.content)} className="p-1.5 text-gray-400 hover:text-green-600 bg-gray-50 hover:bg-green-50 rounded-lg transition-colors shadow-sm hover:shadow-md" title="Copy text">
                          <span className="material-symbols-outlined text-[18px]">content_copy</span>
                        </button>
                        <button onClick={() => deleteSavedMessage(msg.id)} className="p-1.5 text-gray-400 hover:text-red-600 bg-gray-50 hover:bg-red-50 rounded-lg transition-colors shadow-sm hover:shadow-md" title="Delete saved message">
                          <span className="material-symbols-outlined text-[18px]">delete</span>
                        </button>
                      </div>
                      <div className="pointer-events-auto">
                        <MessageBubble 
                          message={{ role: 'assistant', content: msg.content, timestamp: msg.timestamp }} 
                          isSaved={true}
                          onSave={() => {}}
                          isDarkMode={isDarkMode}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        ) : (
          <ChatWindow
            session={currentSession}
            isTyping={isTyping}
            isDeepResearching={isDeepResearching}
            onSendMessage={sendMessage}
            onStop={stopGenerating}
            language={language}
            onSaveMessage={handleSaveMessage}
            savedMessages={savedMessages}
            isDarkMode={isDarkMode}
            modules={modules}
            // Once a bubble's typewriter finishes, flip isNew=false on
            // the source session message so future re-renders (sending
            // another message, theme change, etc.) don't re-animate it.
            onMessageAnimated={(idx) => {
              setSessions((prev) => prev.map((s) => {
                if (s.id !== currentSessionId) return s;
                const messages = s.messages.map((m, i) =>
                  i === idx && m.isNew ? { ...m, isNew: false } : m
                );
                return { ...s, messages };
              }));
            }}
            // Use the effective displayed module (pin OR auto-routed) so
            // the chat-area pattern + empty-state icon track the active
            // specialist regardless of how it was selected.
            pinnedModule={displayedModule}
          />
        )}
        
        {/* Microcopy footer */}
        <div className="absolute bottom-1 left-0 w-full text-center pb-1 pointer-events-none z-30">
          <p className={`text-[10px] font-medium inline-block px-2 py-0.5 rounded-full ${isDarkMode ? 'bg-[#1A1F1C]/50 text-gray-500' : 'bg-white/50 text-gray-400'} backdrop-blur-sm`}>AI can make mistakes. Always consult a vet for critical treatments.</p>
        </div>
      </main>

      {/* Right-side references rail. Always mounted (it manages its own
          visibility) so the toggle handle stays reachable. */}
      <ReferencesPanel
        citations={lastResponse?.citations || []}
        isOpen={showReferences && !isSavedView}
        onToggle={() => setShowReferences((s) => !s)}
      />

      {/* Calculators popup — small "do one thing" UI. Opened from the
          Tools icon in the chat header; the bot also tells users about
          it when they ask "what calculators do you have?". */}
      <CalculatorsModal
        apiUrl={API_URL}
        calculators={calculators}
        isOpen={showCalculators}
        onClose={() => setShowCalculators(false)}
      />
    </div></ErrorBoundary>
  );
}

export default App;

/* ───────────────────────────────────────────────────────────────────────
   SwitchToast — slim banner that announces a feature change. Lives only
   for ~2 s; the parent unmounts it via state. Pulls colors from the
   feature theme via --feat-* CSS vars on the chat-shell ancestor.
   ─────────────────────────────────────────────────────────────────────── */
function SwitchToast({ label }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="fixed top-6 left-1/2 -translate-x-1/2 z-[120] px-4 py-2 rounded-full text-sm font-semibold flex items-center gap-2 animate-fade-in-up"
      style={{
        backgroundColor: 'var(--feat-primary, var(--color-brand-primary))',
        color: 'var(--feat-ink-on, #FFFFFF)',
        boxShadow: '0 8px 24px rgba(58, 46, 38, 0.25)',
      }}
    >
      <span className="material-symbols-outlined text-[18px]">swap_horiz</span>
      Switching to {label}
    </div>
  );
}

/* ───────────────────────────────────────────────────────────────────────
   BackendStatusBanner — shown across the top while the backend is not yet
   ready. Auto-clears when /health.ready flips to true. Eliminates the old
   "Failed to fetch" stuck-error UX during the embedding-model warm-up.
   ─────────────────────────────────────────────────────────────────────── */
function BackendStatusBanner({ status, apiUrl }) {
  const isDown = status === 'down';
  const message = isDown
    ? `Backend not reachable at ${apiUrl}. Start it with start-dairybot.bat or run-backend.bat.`
    : 'Backend is starting up — embedding model is loading. Hold on a few seconds…';
  return (
    <div
      className="fixed top-0 left-0 right-0 z-[100] px-4 py-2 text-sm font-medium text-center shadow-md"
      style={{
        backgroundColor: isDown ? '#7F1D1D' : '#92400E',
        color: '#FFF7ED',
      }}
      role="status"
      aria-live="polite"
    >
      {!isDown && (
        <span className="inline-block w-3 h-3 mr-2 align-middle rounded-full bg-amber-200 animate-pulse" />
      )}
      {message}
    </div>
  );
}

/* ───────────────────────────────────────────────────────────────────────
   Inline SpecialistSwitcher — current specialist + popover to change.
   ─────────────────────────────────────────────────────────────────────── */
function SpecialistSwitcher({ modules, pinnedModule, onPin }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    const close = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    document.addEventListener('mousedown', close);
    return () => document.removeEventListener('mousedown', close);
  }, []);

  const current = modules.find((m) => m.id === pinnedModule) || null;
  const accent = current?.accent || '#0F4C3A';

  return (
    <div className="relative" ref={ref}>
      <button
        onClick={() => setOpen((s) => !s)}
        className="flex items-center gap-2 px-3 py-1.5 rounded-full border text-xs font-semibold transition-colors"
        style={{
          borderColor: current ? accent : 'var(--color-border)',
          color: current ? accent : 'var(--color-ink-secondary)',
          backgroundColor: current ? `color-mix(in srgb, ${accent} 10%, transparent)` : 'transparent',
        }}
        title="Switch specialist"
        aria-haspopup="listbox"
        aria-expanded={open}
      >
        <span className="material-symbols-outlined text-[16px]">{current?.icon || 'route'}</span>
        <span className="hidden md:inline">{current?.display_name || 'Auto-route'}</span>
        <span className="material-symbols-outlined text-[14px]">expand_more</span>
      </button>

      {open && (
        <div
          className="absolute right-0 mt-2 w-72 max-h-[60vh] overflow-y-auto rounded-xl border shadow-xl z-50 p-1"
          style={{ backgroundColor: 'var(--color-bg-elevated)', borderColor: 'var(--color-border)', boxShadow: 'var(--shadow-lg)' }}
          role="listbox"
        >
          <button
            onClick={() => { onPin(null); setOpen(false); }}
            className="w-full flex items-center gap-3 px-3 py-2 rounded-lg text-left text-sm transition-colors"
            style={{ backgroundColor: !pinnedModule ? 'var(--color-brand-soft)' : 'transparent' }}
          >
            <span className="material-symbols-outlined text-[18px]" style={{ color: 'var(--color-brand-primary)' }}>route</span>
            <div>
              <div className="font-semibold" style={{ color: 'var(--color-ink-primary)' }}>Auto-route</div>
              <div className="text-[10px]" style={{ color: 'var(--color-ink-muted)' }}>Let the embedding router decide</div>
            </div>
          </button>
          <div className="my-1 border-t" style={{ borderColor: 'var(--color-border)' }} />
          {modules.map((m) => {
            const active = pinnedModule === m.id;
            return (
              <button
                key={m.id}
                onClick={() => { onPin(m.id); setOpen(false); }}
                className="w-full flex items-center gap-3 px-3 py-2 rounded-lg text-left text-sm transition-colors hover:opacity-90"
                style={{ backgroundColor: active ? `color-mix(in srgb, ${m.accent} 14%, transparent)` : 'transparent' }}
              >
                <div className="w-7 h-7 rounded-md flex items-center justify-center flex-shrink-0" style={{ backgroundColor: `color-mix(in srgb, ${m.accent} 16%, transparent)`, color: m.accent }}>
                  <span className="material-symbols-outlined text-[16px]">{m.icon}</span>
                </div>
                <div className="flex-1 min-w-0">
                  <div className="font-semibold truncate" style={{ color: 'var(--color-ink-primary)' }}>{m.display_name}</div>
                  <div className="text-[10px] truncate" style={{ color: 'var(--color-ink-muted)' }}>{m.one_liner}</div>
                </div>
                <div className="text-[9px] font-mono opacity-60" style={{ color: m.accent }}>{m.id}</div>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}

/* ─────────────────────────────────────────────────────────────────────────
   ChatHeader — redesigned chat top bar.

   Layout (left → right):
     • Sidebar collapse button (icon)
     • Home button (icon)
     • Specialist banner: large icon tinted with specialist accent,
       display_name + one_liner. The banner background is a subtle
       accent gradient.
     • Right cluster:
       - SegmentedControl: Language (EN / हिं)
       - SegmentedControl: Theme (Light / Dark)
       - Share button
   ───────────────────────────────────────────────────────────────────────── */
function ChatHeader({
  currentSession,
  activeSpec,
  activeTheme,
  isSidebarCollapsed,
  onToggleSidebar,
  onHome,
  onShare,
  onOpenCalculators,
  isDarkMode,
  onToggleTheme,
  language,
  onChangeLanguage,
  modules,
  pinnedModule,
  onPinModule,
  isSavedView,
}) {
  const accent = activeTheme?.accent || 'var(--color-brand-primary)';

  return (
    <header
      className="flex-shrink-0 backdrop-blur-md border-b z-20 transition-all duration-300"
      style={{
        backgroundColor: 'color-mix(in srgb, var(--color-bg-elevated) 85%, transparent)',
        borderBottomColor: 'var(--color-border)',
        backgroundImage: activeSpec ? activeTheme.headerGradient : 'none',
      }}
    >
      <div className="flex items-center justify-between gap-3 px-4 md:px-6 h-16">
        {/* ── LEFT: nav buttons + specialist banner ─────────────── */}
        <div className="flex items-center gap-2 min-w-0 flex-1">
          {/* Sidebar collapse */}
          <button
            onClick={onToggleSidebar}
            className="btn-v2 variant-icon"
            title={isSidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            aria-label={isSidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            <span className="material-symbols-outlined text-[20px]">
              {isSidebarCollapsed ? 'menu' : 'menu_open'}
            </span>
          </button>

          {/* Home */}
          <button
            onClick={onHome}
            className="btn-v2 variant-icon"
            title="Back to home"
            aria-label="Back to home"
          >
            <span className="material-symbols-outlined text-[20px]">home</span>
          </button>

          <div className="hidden md:block h-6 w-px mx-1" style={{ backgroundColor: 'var(--color-border)' }} />

          {/* Specialist banner / pinned-module summary */}
          <div className="flex items-center gap-3 min-w-0">
            {activeSpec ? (
              <div
                className="w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0"
                style={{
                  backgroundColor: `color-mix(in srgb, ${accent} 18%, transparent)`,
                  color: accent,
                }}
              >
                <span className="material-symbols-outlined text-[22px]">{activeSpec.icon}</span>
              </div>
            ) : (
              <div
                className="w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0"
                style={{
                  backgroundColor: 'var(--color-brand-soft)',
                  color: 'var(--color-brand-primary)',
                }}
              >
                <span className="material-symbols-outlined text-[22px]">route</span>
              </div>
            )}
            <div className="flex flex-col min-w-0">
              <h2
                className="font-semibold text-sm md:text-base truncate"
                style={{
                  fontFamily: 'var(--font-display)',
                  color: 'var(--color-ink-primary)',
                }}
              >
                {activeSpec ? activeSpec.display_name : (currentSession?.title || 'Lactara · Auto-route')}
              </h2>
              <p
                className="text-[10px] md:text-xs truncate"
                style={{ color: 'var(--color-ink-muted)' }}
              >
                {activeSpec ? activeSpec.one_liner : 'Router will pick the right specialist'}
              </p>
            </div>
          </div>
        </div>

        {/* ── RIGHT: controls ──────────────────────────── */}
        <div className="flex items-center gap-2 flex-shrink-0">
          {/* Specialist switcher (popover) */}
          {modules.length > 0 && (
            <SpecialistSwitcher
              modules={modules}
              pinnedModule={pinnedModule}
              onPin={onPinModule}
            />
          )}

          {/* Language segmented control */}
          <div className="hidden sm:block">
            <SegmentedControl
              ariaLabel="Language"
              size="sm"
              accent={accent}
              value={language}
              onChange={onChangeLanguage}
              options={[
                { value: 'english', label: 'EN',  ariaLabel: 'English' },
                { value: 'hindi',   label: 'हिं', ariaLabel: 'Hindi'   },
              ]}
            />
          </div>

          {/* Theme segmented control */}
          <SegmentedControl
            ariaLabel="Theme"
            size="sm"
            accent={accent}
            value={isDarkMode ? 'dark' : 'light'}
            onChange={(v) => { if ((v === 'dark') !== isDarkMode) onToggleTheme(); }}
            options={[
              { value: 'light', icon: 'light_mode', ariaLabel: 'Light mode' },
              { value: 'dark',  icon: 'dark_mode',  ariaLabel: 'Dark mode'  },
            ]}
          />

          {/* Tools — opens the Calculators popup. The bot itself
              advertises this button when users ask about its tools. */}
          <button
            onClick={onOpenCalculators}
            className="btn-v2 variant-ghost size-sm"
            title="Open calculators"
            aria-label="Open calculators"
          >
            <span className="material-symbols-outlined text-[18px]">calculate</span>
            <span className="hidden lg:inline">Tools</span>
          </button>

          {/* Share */}
          <button
            onClick={onShare}
            className="btn-v2 variant-ghost size-sm hidden md:inline-flex"
            title="Share chat"
            aria-label="Share chat"
          >
            <span className="material-symbols-outlined text-[16px]">share</span>
            <span className="hidden lg:inline">Share</span>
          </button>
        </div>
      </div>
    </header>
  );
}
