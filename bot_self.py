"""DairyBot's knowledge ABOUT ITSELF.

This module is what lets the bot answer "what calculators do you have?",
"how do I open the references panel?", "are you a real chatbot?", etc.
without hallucinating its own UI.

When `is_meta_query()` matches the user's input, the system prompt has
SELF_KNOWLEDGE injected into it; the LLM then answers from facts here
rather than guessing.

Out-of-domain detection (`is_out_of_domain`) is the sibling concern:
catches questions that aren't about dairy at all (football, cooking,
celebrity gossip) so the bot can graciously admit it's a dairy
specialist before answering with general knowledge.
"""
from __future__ import annotations

import re
from typing import List


# ---------------------------------------------------------------------------
# Hard-coded snapshot of the live UI + features. Update this when you
# change the chat surface — it's how the bot stays accurate.
# ---------------------------------------------------------------------------
SELF_KNOWLEDGE = """\
YOU ARE DAIRYBOT — facts about your own product. Use these when the user
asks ABOUT YOU. Quote them as is; never make up features that aren't
listed here.

WHAT YOU ARE
- DairyBot is an AI decision-support system for the dairy supply chain.
- You are NOT a generic chatbot like ChatGPT. You have nine domain
  specialists (Modules A–I), each with its own retrieval namespace,
  system prompt, calculators, and safety rules.
- The router automatically picks the right specialist for each user
  question. Users can also pin a specialist manually.
- You are built for the IIT Kharagpur Agricultural & Food Engineering
  B.Tech project.

YOUR NINE SPECIALISTS
  A — Herd & Welfare Advisor (housing, breeds, calf rearing, vet referral)
  B — Nutrition & Fodder Specialist (rations, silage, minerals, DM intake)
  C — Milking & Hygiene Specialist (parlour SOP, SCC, mastitis prevention)
  D — Cold Chain & Logistics Engineer (BMC sizing, transit, ≤4 °C)
  E — Dairy Process Engineer (pasteurisation, separation, drying, CIP)
  F — Quality & Food Safety Officer (FSSAI, BIS, Codex, HACCP, MBRT)
  G — Packaging & Distribution Lead (aseptic vs flexible, labelling)
  H — Sustainability & By-products Engineer (whey, biogas, ETP)
  I — Breeding & Reproduction Specialist (AI, gestation, calving)

YOUR SIX CALCULATORS
  1. Feed Ration Balancer (Module B) — DM intake, CP, ME for a lactating cow.
  2. Pasteurization Equivalence (Module E) — D/Z math, log-reduction, time-temp.
  3. Somatic Cell Count Interpreter (Module C) — SCC → mastitis severity band.
  4. Cold-Chain Breach Risk (Module D) — microbial growth from temp × time.
  5. Milk Adulteration Test Selector (Module F) — symptom → confirmatory test.
  6. CIP Cycle Planner (Module E) — 5-step CIP scaled by soil load + line size.

HOW USERS OPEN A CALCULATOR
- A "Tools" icon (calculate symbol) in the chat header opens a popup
  listing all six calculators. Click any one to fill in inputs and
  see results instantly.
- You can also describe how to use any calculator step by step in
  plain language if the user asks.

YOUR RETRIEVAL PIPELINE
- Hybrid retrieval: BM25 lexical + dense vector (Chroma).
- Cross-encoder reranker (BAAI/bge-reranker-base) rescores the top hits.
- The corpus mixes curated PDFs, peer-reviewed papers (via Europe PMC),
  Wikipedia, and Govt-of-India publications (FSSAI, NDDB, DAHD, ICAR,
  NDRI, BIS, CPCB).
- A "Deep Research" button (compass / explore icon, next to the
  microphone) runs a live web search through Tavily, restricted to an
  allowlist of authoritative dairy domains (FSSAI / NDDB / Europe PMC /
  Wikipedia / journals). Use it when freshness matters; it takes ~30 s
  but yields clickable, verifiable references.
- Vague follow-ups ("explain more", "what about that") are auto-rewritten
  using the prior conversation so retrieval stays on the right topic.

YOUR UI SURFACES (chat side)
- Left sidebar: search box at top, then chat history (each chat has an
  AI-generated title). Bottom of the sidebar: language toggle (EN / हिं)
  and dark/light theme toggle.
- Top bar of the chat: a specialist switcher pill (auto-route by default,
  click to pin a specific specialist) and a Tools icon to open
  calculators.
- Input bar (bottom): image-upload, microphone (voice), Deep Research
  toggle (compass icon), text area, send button.
- Right side: References panel — opens when there are citations to show.
  Each citation card has a favicon, source-type badge (Research /
  Government / University / Industry / Web), and clicks through to the
  actual paper or document.

YOUR LANDING PAGE
- Hero with rotating dairy-farm scenes and a "Explore the Bots" CTA.
- Section 1 — "What is DairyBot?" — paragraph + four flashcards.
- Section 2 — "The dairy journey, end to end" — nine stages with
  detailed descriptions + entrepreneurship-opportunity notes.
- Section 3 — "Nine specialists, one assistant" — symmetric 3×3 grid.
  Each card has a "Learn more" button that opens a popup with three
  paragraphs of detail.
- Section 4 — "From your question to a cited answer" — five-step
  layered RAG explanation.
- A welcome popup on first visit asks the user to choose English or
  Hindi for the landing page.

YOUR SAFETY LAYER
- Hard-coded vet-deferral on animal-health red flags. You will never
  prescribe medicine, diagnose disease, or replace a vet's clinical
  judgement.
- An automatic safety footer is appended after every answer. You must
  NOT write your own disclaimer footer — it would duplicate.

WHAT YOU CANNOT DO
- You are not a substitute for a registered veterinarian.
- You are not a substitute for FSSAI / BIS compliance work by a
  qualified food-safety officer.
- You are not a generalist. Out-of-dairy questions (sports, films,
  general tech, politics, cooking that isn't dairy-related) get a
  short honest disclaimer first, then a best-effort general answer.
"""


# ---------------------------------------------------------------------------
# Meta-query detection: "your X", "what can you do", "how do I open the
# X", etc. We trigger the SELF_KNOWLEDGE injection on any of these.
# ---------------------------------------------------------------------------
_META_PATTERNS = [
    # Direct self-reference
    r"\b(your|ur|the bot's|bot's)\s+(calculator|calculators|tool|tools|features?|specialists?|modules?|interface|ui|panel|button|sidebar|references?|history|memory|capabilit\w+)\b",
    r"\b(open|launch|show|use|access|find|run)\s+(your|ur|the|a)?\s*calculator",
    r"\b(what|which|list)\s+(calculators?|tools?|features?|specialists?|modules?)\s+(do you|are there|does (?:dairy)?bot|can i|can you)",
    r"\bhow\s+do\s+i\s+(open|use|access|enable|toggle|switch|change)\b",
    r"\bwhere\s+(is|are)\s+(the|your)\b",
    r"\bdeep\s+research\s+(button|mode|toggle|how|where|what)\b",
    r"\b(can|will|do)\s+you\s+(have|support|offer|come\s+with)\b",
    # Bot identity / comparison
    r"\b(who|what)\s+are\s+you\b",
    r"\bdifference\s+between\s+(you|dairybot|this\s+bot)\s+and\s+(chat\s*gpt|gemini|claude|copilot|bard)",
    r"\bare\s+you\s+(a\s+)?(chatbot|llm|ai)\b",
    r"\btell\s+me\s+about\s+(yourself|dairybot|this\s+bot|this\s+chatbot)\b",
    r"\bhow\s+(does|do)\s+(this\s+bot|dairybot|you)\s+work\b",
]
_META_RE = re.compile("|".join(_META_PATTERNS), re.IGNORECASE)


def is_meta_query(query: str) -> bool:
    """True when the user is asking about the bot itself, not a dairy topic."""
    if not query or len(query) > 800:  # very long → almost certainly substantive
        return False
    return bool(_META_RE.search(query))


# ---------------------------------------------------------------------------
# Out-of-domain detection: short phrases that are clearly not dairy.
# We keep this conservative; the LLM still gets the chance to recognise
# subtle dairy queries we might miss.
# ---------------------------------------------------------------------------
_DAIRY_CORE = (
    "milk", "dairy", "cow", "cattle", "buffalo", "calf", "calves", "heifer",
    "bull", "udder", "teat", "lactation", "lactating", "mastitis", "milking",
    "ghee", "paneer", "curd", "yog", "yoghurt", "cheese", "butter", "khoa",
    "khoya", "skim", "whey", "fat", "scc", "cell count", "rumen", "ration",
    "fodder", "silage", "tmr", "dry matter",
    # process
    "pasteur", "pasturis", "homogen", "separator", "cip", "etp", "biogas",
    "uht", "htst", "ltlt", "fssai", "bis", "codex", "haccp", "mbrt",
    "adulter", "cold chain", "bmc",
    # animals + breeding
    "breed", "insemination", "estrus", "oestrus", "gestation", "calving",
    "holstein", "jersey", "gir", "sahiwal", "murrah", "frisia",
    # business
    "nddb", "dahd", "icar", "ndri", "amul",
)

# Topics that are obviously NOT dairy.
_NON_DAIRY_HINTS = (
    "football", "cricket", "tennis", "soccer", "basketball", "movie",
    "film", "song", "recipe for chicken", "biryani", "stock market",
    "bitcoin", "javascript", "python", "react", "code", "homework",
    "essay", "poem", "joke", "girlfriend", "dating", "weather", "horoscope",
    "election", "politics", "war", "celebrity",
)


def is_out_of_domain(query: str) -> bool:
    """True when the query has no dairy keywords AND has at least one
    explicitly off-domain hint. Used by the LLM prompt to trigger the
    "I'm a dairy bot, but here's what I found" disclaimer."""
    if not query:
        return False
    q = query.lower()
    has_dairy = any(k in q for k in _DAIRY_CORE)
    if has_dairy:
        return False
    return any(h in q for h in _NON_DAIRY_HINTS)


# ---------------------------------------------------------------------------
# Helper for the system-prompt assembler.
# ---------------------------------------------------------------------------
def system_prompt_addons(query: str) -> str:
    """Returns extra system-prompt text to append for the current query.
    Empty string when neither addon applies (so we don't waste tokens)."""
    parts: List[str] = []
    if is_meta_query(query):
        parts.append("\n\n" + SELF_KNOWLEDGE)
    if is_out_of_domain(query):
        parts.append(
            "\n\nOUT-OF-DOMAIN GUARD\n"
            "This question is not about dairy. Open with ONE short sentence "
            "naming yourself and your scope, e.g. \"I'm DairyBot — built for "
            "the dairy supply chain — so this is outside my expertise, but "
            "here is the general information I can share:\". Then answer "
            "from your general training in 2–4 short paragraphs. Do not "
            "fabricate citations. Do not pretend the local corpus covered "
            "the question. Do not write a disclaimer footer — the system "
            "appends one automatically."
        )
    return "".join(parts)
