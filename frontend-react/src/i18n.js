/**
 * Tiny i18n helper for the LANDING PAGE only.
 *
 * The chat side already has its own English / Hindi switch (translates
 * queries and responses through Groq). This module is just the static
 * landing-page strings — translated up-front so a Hindi-speaking
 * visitor sees the page in Hindi from the moment they land.
 *
 * Usage:
 *   import { useT, getLang, setLang } from '../i18n';
 *   function X() { const t = useT(); return <h1>{t('hero.title')}</h1>; }
 *
 * Adding a string:
 *   1. Add the key to BOTH `en` and `hi` below.
 *   2. Reference it as `t('section.key')`.
 *
 * Persistence: language preference is stored in localStorage key
 * `dairybot_lang`. The IntroPopup writes it on first visit; the sidebar
 * dark-mode-style toggle (TBD) flips it later.
 */
import { useEffect, useState } from 'react';

const STORAGE_KEY = 'dairybot_lang';
const DEFAULT_LANG = 'en';

const en = {
  // Intro popup
  'intro.welcome':        'Welcome to DairyBot',
  'intro.tagline':        'Your AI partner for the dairy supply chain — from the calf shed to the retail freezer.',
  'intro.lang_q':         'Choose your language',
  'intro.start':          'Get started',
  'intro.lang.en':        'English',
  'intro.lang.hi':        'हिंदी',

  // Nav
  'nav.about':            'About',
  'nav.journey':          'Dairy Journey',
  'nav.specialists':      'Specialists',
  'nav.how':              'How it works',
  'nav.cta':              'Open DairyBot',

  // Hero
  'hero.line1':           'From the calf shed to the packet,',
  'hero.line2':           'a dairy expert on call.',
  'hero.body':            'DairyBot routes every dairy question to a domain specialist grounded in research, government standards, and curated extension publications — with citations, a confidence score, and a built-in safety layer.',
  'hero.cta_primary':     'Explore the Bots',
  'hero.cta_secondary':   'See how it works',
  'hero.stat.indexed':    'indexed sources',
  'hero.stat.specialists':'specialists',
  'hero.stat.calc':       'calculators',

  // Section 1 — What is DairyBot
  'sec1.eyebrow':         'Section 1',
  'sec1.title':           'What is DairyBot?',
  'sec1.body': (
    'DairyBot is more than a chatbot. It is an AI-powered decision-support system purpose-built for India\'s dairy ecosystem — uniting nine domain specialists who each cover one slice of the dairy supply chain. Ask a question and a smart router decides which specialist should answer; the specialist then pulls evidence from a curated, version-controlled knowledge base of FSSAI / BIS / Codex standards, peer-reviewed research, and trusted extension publications. Every answer ships with numbered citations, a confidence indicator, and an automatic safety footer. Where corpus data is thin, DairyBot can call out to live web sources from Indian regulators (FSSAI, NDDB, DAHD, ICAR, NDRI), Wikipedia, and global research repositories — all surfaced as clickable references you can show to a professor, a vet, or an auditor.'
  ),
  'sec1.card1.title':     'Beyond a chatbot',
  'sec1.card1.body':      'Hybrid retrieval, cross-encoder reranking, and live-web Deep Research mode — not just one LLM call.',
  'sec1.card2.title':     'Built for India',
  'sec1.card2.body':      'Allowlisted Govt-of-India sources (FSSAI, NDDB, DAHD, ICAR, NDRI, BIS) sit at the heart of every answer.',
  'sec1.card3.title':     'Always cited',
  'sec1.card3.body':      'Every claim points to a real source — DOI, Europe PMC, government PDF — that you can open in one click.',
  'sec1.card4.title':     'Vet-safe by design',
  'sec1.card4.body':      'A hard-coded safety layer flags red-flag clinical cases and defers to a registered veterinarian.',

  // Section 2 — Dairy Journey
  'sec2.eyebrow':         'Section 2',
  'sec2.title':           'The dairy journey, end to end',
  'sec2.body':            'India\'s dairy chain runs from the calf in the shed to the carton in a city fridge — nine connected stages, each with its own science, regulations, and bottlenecks. DairyBot is built around exactly those stages, so every question lands in the right hands. Each stage below is also a real entrepreneurship opportunity — small operators win when they understand the full chain.',
  'sec2.scope':           'Entrepreneur opportunity',
  'sec2.click_help':      'Click any stage to talk to its specialist.',

  // Section 3 — Feature grid
  'sec3.eyebrow':         'Section 3',
  'sec3.title':           'Nine specialists, one assistant',
  'sec3.body':            'Each specialist has its own retrieval namespace, system prompt, calculators, and safety rules. Click "Learn more" for a full description of what the stage involves and how the bot helps. Click "Start chat" to jump in.',

  // Modal labels
  'modal.what':           'What this stage is',
  'modal.why':            'Why it matters',
  'modal.does':           'How DairyBot helps you',
  'modal.who':            'Who should use it',
  'modal.try':            'Try asking',
  'modal.start':          'Start chat',
  'modal.close':          'Close',

  // Section 4 — How it works
  'sec4.eyebrow':         'Section 4',
  'sec4.title':           'From your question to a cited answer',
  'sec4.body':            'DairyBot is not a single LLM call wrapped in a UI. It is a layered, agentic pipeline — query routing, hybrid retrieval, cross-encoder reranking, opt-in live web research, and a safety-checked synthesis step — designed so every claim is grounded and every source is one click away.',
  'sec4.s1.title':        'Ask & route',
  'sec4.s1.body':         'Type, upload, or speak your question. A smart router maps it to one of nine specialist agents. Vague follow-ups (“explain more”) are auto-rephrased using your chat history so retrieval stays on the actual topic.',
  'sec4.s2.title':        'Hybrid retrieval',
  'sec4.s2.body':         'BM25 lexical search runs in parallel with dense vector search (Chroma + bge-large-en-v1.5) over a curated corpus mixing extension PDFs, peer-reviewed Europe PMC papers, Wikipedia, and Govt-of-India publications. Results are fused with reciprocal rank fusion.',
  'sec4.s3.title':        'Cross-encoder rerank',
  'sec4.s3.body':         'A BAAI/bge-reranker-base cross-encoder rescores the top fused candidates against your exact question. Only the genuinely most relevant six chunks reach the LLM — not just the most semantically similar.',
  'sec4.s4.title':        'Agentic web research',
  'sec4.s4.body':         'When the corpus is thin, or when you click Deep Research, an agent searches the live web through Tavily — restricted to an allowlist of authoritative dairy domains (FSSAI, NDDB, DAHD, Europe PMC, Wikipedia, journals). Live citations bubble to the top of the references panel.',
  'sec4.s5.title':        'Synthesise & verify',
  'sec4.s5.body':         'A specialist-tuned LLM (with an automatic fallback model) writes a cited answer. A hard-coded vet-deferral safety layer catches clinical questions. Numbered citations open the actual source PDF, journal page, or government notification — every claim is traceable.',
};

// Hindi translations. Keep IDs identical to the English keys above.
const hi = {
  'intro.welcome':        'डेयरीबॉट में आपका स्वागत है',
  'intro.tagline':        'डेयरी आपूर्ति श्रृंखला के लिए आपका AI साथी — बछड़े के बाड़े से रिटेल फ्रीज़र तक।',
  'intro.lang_q':         'अपनी भाषा चुनें',
  'intro.start':          'शुरू करें',
  'intro.lang.en':        'English',
  'intro.lang.hi':        'हिंदी',

  'nav.about':            'परिचय',
  'nav.journey':          'डेयरी यात्रा',
  'nav.specialists':      'विशेषज्ञ',
  'nav.how':              'कैसे काम करता है',
  'nav.cta':              'डेयरीबॉट खोलें',

  'hero.line1':           'बछड़े के बाड़े से पैकेट तक,',
  'hero.line2':           'एक डेयरी विशेषज्ञ हमेशा साथ।',
  'hero.body':            'डेयरीबॉट हर डेयरी प्रश्न को सही डोमेन विशेषज्ञ तक पहुँचाता है — शोध, सरकारी मानकों और भरोसेमंद विस्तार प्रकाशनों पर आधारित। हर उत्तर के साथ संदर्भ, विश्वास सूचक और सुरक्षा परत जुड़ी होती है।',
  'hero.cta_primary':     'विशेषज्ञ देखें',
  'hero.cta_secondary':   'कैसे काम करता है',
  'hero.stat.indexed':    'अनुक्रमित स्रोत',
  'hero.stat.specialists':'विशेषज्ञ',
  'hero.stat.calc':       'कैलकुलेटर',

  'sec1.eyebrow':         'खंड 1',
  'sec1.title':           'डेयरीबॉट क्या है?',
  'sec1.body': (
    'डेयरीबॉट केवल एक चैटबॉट नहीं है। यह भारत के डेयरी पारिस्थितिकी तंत्र के लिए विशेष रूप से बनाया गया एक AI निर्णय-समर्थन प्रणाली है, जो नौ डोमेन विशेषज्ञों को एक साथ लाता है — हर एक डेयरी आपूर्ति श्रृंखला के एक हिस्से को कवर करता है। जब आप प्रश्न पूछते हैं, एक स्मार्ट राउटर तय करता है कि कौन सा विशेषज्ञ उत्तर देगा; विशेषज्ञ FSSAI / BIS / Codex मानकों, समीक्षित शोध और भरोसेमंद विस्तार प्रकाशनों के एक सावधानी से क्यूरेट किए गए ज्ञान आधार से प्रमाण निकालता है। हर उत्तर के साथ क्रमांकित संदर्भ, विश्वास सूचक और एक स्वचालित सुरक्षा फ़ुटर मिलता है। जहाँ कॉर्पस डेटा कम पड़ता है, डेयरीबॉट भारतीय नियामकों (FSSAI, NDDB, DAHD, ICAR, NDRI), विकिपीडिया और वैश्विक शोध भंडारों से लाइव वेब स्रोतों को बुला सकता है — सभी क्लिक करने योग्य संदर्भों के रूप में दिखाए जाते हैं जिन्हें आप प्रोफ़ेसर, पशु-चिकित्सक या ऑडिटर को दिखा सकते हैं।'
  ),
  'sec1.card1.title':     'चैटबॉट से कहीं अधिक',
  'sec1.card1.body':      'हाइब्रिड पुनःप्राप्ति, क्रॉस-एनकोडर पुनर्मूल्यांकन, और लाइव-वेब डीप रिसर्च मोड — सिर्फ एक LLM कॉल नहीं।',
  'sec1.card2.title':     'भारत के लिए निर्मित',
  'sec1.card2.body':      'भारत सरकार के भरोसेमंद स्रोत (FSSAI, NDDB, DAHD, ICAR, NDRI, BIS) हर उत्तर के केंद्र में हैं।',
  'sec1.card3.title':     'सदैव संदर्भित',
  'sec1.card3.body':      'हर दावा एक वास्तविक स्रोत — DOI, Europe PMC, सरकारी PDF — पर इंगित करता है, एक क्लिक में खुल जाता है।',
  'sec1.card4.title':     'पशु-चिकित्सक-सुरक्षित',
  'sec1.card4.body':      'एक हार्ड-कोडेड सुरक्षा परत जोखिम वाले नैदानिक मामलों को चिह्नित करती है और पंजीकृत पशु-चिकित्सक की ओर निर्देशित करती है।',

  'sec2.eyebrow':         'खंड 2',
  'sec2.title':           'डेयरी यात्रा, आरंभ से अंत तक',
  'sec2.body':            'भारत की डेयरी श्रृंखला बछड़े के बाड़े से शहर के फ्रिज में रखे कार्टन तक चलती है — नौ जुड़े हुए चरण, हर एक का अपना विज्ञान, नियम और बाधाएँ। डेयरीबॉट इन्हीं चरणों के चारों ओर बना है। हर चरण एक वास्तविक उद्यमिता अवसर भी है — छोटे संचालक तब जीतते हैं जब उन्हें पूरी श्रृंखला समझ आती है।',
  'sec2.scope':           'उद्यमिता अवसर',
  'sec2.click_help':      'विशेषज्ञ से बात करने के लिए किसी भी चरण पर क्लिक करें।',

  'sec3.eyebrow':         'खंड 3',
  'sec3.title':           'नौ विशेषज्ञ, एक सहायक',
  'sec3.body':            'हर विशेषज्ञ का अपना पुनःप्राप्ति नेमस्पेस, सिस्टम प्रॉम्प्ट, कैलकुलेटर और सुरक्षा नियम हैं। पूरा विवरण देखने के लिए "अधिक जानें" पर क्लिक करें।',

  'modal.what':           'यह चरण क्या है',
  'modal.why':            'यह क्यों मायने रखता है',
  'modal.does':           'डेयरीबॉट आपकी सहायता कैसे करता है',
  'modal.who':            'इसका उपयोग किसे करना चाहिए',
  'modal.try':            'पूछ कर देखें',
  'modal.start':          'चैट शुरू करें',
  'modal.close':          'बंद करें',

  'sec4.eyebrow':         'खंड 4',
  'sec4.title':           'आपके प्रश्न से उद्धृत उत्तर तक',
  'sec4.body':            'डेयरीबॉट केवल एक LLM कॉल नहीं है। यह एक स्तरित, एजेंटिक पाइपलाइन है — क्वेरी रूटिंग, हाइब्रिड पुनःप्राप्ति, क्रॉस-एनकोडर पुनर्मूल्यांकन, वैकल्पिक लाइव वेब अनुसंधान, और सुरक्षा-जाँच के साथ संश्लेषण — ताकि हर दावा आधारित हो और हर स्रोत एक क्लिक दूर हो।',
  'sec4.s1.title':        'पूछें और रूट करें',
  'sec4.s1.body':         'अपना प्रश्न लिखें, अपलोड करें या बोलें। एक स्मार्ट राउटर इसे नौ विशेषज्ञ एजेंटों में से एक को सौंपता है। अस्पष्ट फ़ॉलो-अप ("और बताओ") को आपकी चैट के आधार पर स्वतः फिर से लिखा जाता है।',
  'sec4.s2.title':        'हाइब्रिड पुनःप्राप्ति',
  'sec4.s2.body':         'BM25 लेक्सिकल खोज और dense वेक्टर खोज (Chroma + bge-large-en-v1.5) क्यूरेट कॉर्पस पर समानांतर चलते हैं — एक्सटेंशन PDF, समीक्षित Europe PMC पेपर, विकिपीडिया और भारत-सरकार प्रकाशनों का मिश्रण। RRF से परिणाम मिलाए जाते हैं।',
  'sec4.s3.title':        'क्रॉस-एनकोडर पुनर्मूल्यांकन',
  'sec4.s3.body':         'BAAI/bge-reranker-base क्रॉस-एनकोडर शीर्ष उम्मीदवारों को आपके सटीक प्रश्न के विरुद्ध फिर से स्कोर करता है। केवल वास्तव में सबसे प्रासंगिक छह अंश LLM तक पहुँचते हैं।',
  'sec4.s4.title':        'एजेंटिक वेब अनुसंधान',
  'sec4.s4.body':         'जब कॉर्पस कम पड़ता है, या जब आप Deep Research पर क्लिक करते हैं, एक एजेंट Tavily के माध्यम से लाइव वेब खोजता है — भरोसेमंद डेयरी डोमेन (FSSAI, NDDB, DAHD, Europe PMC, विकिपीडिया, जर्नल) तक सीमित।',
  'sec4.s5.title':        'संश्लेषण और सत्यापन',
  'sec4.s5.body':         'विशेषज्ञ-ट्यून्ड LLM (स्वचालित फ़ॉलबैक मॉडल के साथ) एक उद्धृत उत्तर लिखता है। हार्ड-कोडेड पशु-चिकित्सक सुरक्षा परत नैदानिक प्रश्नों को पकड़ती है। क्रमांकित संदर्भ वास्तविक स्रोत PDF, जर्नल पृष्ठ या सरकारी अधिसूचना खोलते हैं।',
};

const TABLES = { en, hi };

// ---------------------------------------------------------------------------
// Public API
// ---------------------------------------------------------------------------
export function getLang() {
  if (typeof window === 'undefined') return DEFAULT_LANG;
  const stored = window.localStorage?.getItem(STORAGE_KEY);
  return stored && TABLES[stored] ? stored : DEFAULT_LANG;
}

export function setLang(lang) {
  if (!TABLES[lang]) return;
  window.localStorage?.setItem(STORAGE_KEY, lang);
  // Notify other useT subscribers in the same tab.
  window.dispatchEvent(new CustomEvent('dairybot:lang', { detail: lang }));
}

/**
 * useT() — returns a `t(key)` function that re-renders when the language
 * changes (in this tab or another). `tArr(key)` returns an array if the
 * value is one (used by `sec2.cards.*` lists).
 */
export function useT() {
  const [lang, setLangState] = useState(getLang());
  useEffect(() => {
    const onChange = (e) => setLangState(e.detail);
    const onStorage = (e) => {
      if (e.key === STORAGE_KEY && e.newValue) setLangState(e.newValue);
    };
    window.addEventListener('dairybot:lang', onChange);
    window.addEventListener('storage', onStorage);
    return () => {
      window.removeEventListener('dairybot:lang', onChange);
      window.removeEventListener('storage', onStorage);
    };
  }, []);
  const table = TABLES[lang] || en;
  const t = (key, fallback = key) => {
    const v = table[key];
    if (v == null) return fallback;
    return v;
  };
  return t;
}
