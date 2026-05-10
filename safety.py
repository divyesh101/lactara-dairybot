"""Safety layer: risk-tier classification, red-flag detection, disclaimers.

Two passes:
  - PRE-processor: `classify_risk(query, module_id)` -> ("informational" |
    "caution" | "veterinary_urgent", red_flag_phrase | None)
  - POST-processor: `apply_disclaimer(answer, tier)` -> str

The red-flag list runs BEFORE the LLM is invoked so the urgent banner can
be prepended even if the LLM produces nothing useful.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional, Tuple

# Tier names — kept as plain strings everywhere so they're easy to JSON-serialise.
TIER_INFORMATIONAL = "informational"
TIER_CAUTION = "caution"
TIER_VET_URGENT = "veterinary_urgent"

# ---------------------------------------------------------------------------
# Red-flag keyword list. Each entry is (compiled regex, human description).
# Match is case-insensitive, word-boundary aware. These trigger the urgent
# banner regardless of which module the router picks.
# ---------------------------------------------------------------------------
_RED_FLAGS_RAW = [
    (r"\bblood\s+in\s+(milk|udder|teat|stool|urine|nose|nostril)", "blood in milk or other body fluids"),
    (r"\bblood(y|ied)?\s+milk\b", "bloody milk"),
    (r"\bsudden\s+drop\b.*\b(yield|milk|production)", "sudden drop in milk yield"),
    (r"\b(yield|milk|production)\b.*\bsudden(ly)?\s+(drop|fell|fall)", "sudden drop in milk yield"),
    (r"\brecumbent\b", "cow unable to stand (recumbent)"),
    (r"\bdown(er)?\s+cow\b", "downer cow / cow that cannot rise"),
    (r"\b(can(not|'?t)|unable\s+to)\s+(stand|get\s+up|rise)", "cow unable to stand"),
    (r"\b(swollen|hard|hot)\s+quarter\b", "swollen / hard / hot quarter (severe mastitis sign)"),
    (r"\bgangrenous\s+mastitis\b", "gangrenous mastitis"),
    (r"\bhigh\s+fever\b", "high fever in animal"),
    (r"\b(temperature|temp)\b.*?(40\.5|41|42)\s*(°|degrees?)?\s*c\b", "very high body temperature (>40.5 °C)"),
    (r"\bbloat\b", "bloat — potentially fatal in hours"),
    (r"\bmilk\s+fever\b", "milk fever (hypocalcemia) — emergency"),
    (r"\bketosis\b", "ketosis — needs vet"),
    (r"\bbrucellosis\b", "suspected brucellosis (zoonotic)"),
    (r"\bbang'?s\s+disease\b", "Bang's disease (brucellosis, zoonotic)"),
    (r"\b(bovine\s+)?tb\b|\btuberculosis\b", "suspected bovine TB (zoonotic)"),
    (r"\banthrax\b", "suspected anthrax (zoonotic, notifiable)"),
    (r"\brabies\b", "suspected rabies (zoonotic, fatal)"),
    (r"\bfoot\s+and\s+mouth\b|\bfmd\b", "suspected FMD (notifiable)"),
    (r"\babort(ed|ion|ing)\b", "abortion event — investigate Brucella, Leptospira"),
    (r"\bstillbirth\b", "stillbirth"),
    (r"\bretained\s+placenta\b", "retained placenta"),
    (r"\bdystocia\b|\bcalving\s+difficulty\b", "calving difficulty (dystocia)"),
    (r"\bbleeding\b.*\b(heavy|profuse|won'?t\s+stop)", "uncontrolled bleeding"),
    (r"\b(seizure|convulsion|fit)s?\b", "seizures"),
    (r"\bfoaming\s+at\s+(the\s+)?mouth\b", "foaming at mouth (rabies / poisoning)"),
    (r"\bcollapsed\b", "collapsed animal"),
    (r"\bnot\s+eating\b.*\b(2|3|two|three|several|many)\s+days?\b", "off-feed for multiple days"),
    (r"\babnormal\s+(milk|colour|color|smell)", "abnormal milk appearance / smell"),
]

_RED_FLAGS = [(re.compile(pat, re.IGNORECASE), desc) for pat, desc in _RED_FLAGS_RAW]


# ---------------------------------------------------------------------------
# Caution-tier keywords. If a query touches these we bump informational ->
# caution even when no red flag fires. Disease/symptom modules also default
# to caution via Module.disclaimer_tier.
# ---------------------------------------------------------------------------
_CAUTION_KEYWORDS = {
    "treatment", "treat", "dose", "dosage", "antibiotic", "drug", "medicine",
    "medication", "injection", "vaccine", "vaccinate",
    "symptom", "sick", "ill", "limping", "lame", "wound", "injury",
    "discharge", "swelling", "lump", "mastitis", "scc",
    "adulteration", "spoiled", "spoilt", "contaminat",
    "temperature breach", "cold chain break",
}


@dataclass
class RiskAssessment:
    tier: str
    red_flag: Optional[str]   # human description of the matched flag, or None
    matched_pattern: Optional[str]  # the actual phrase that matched, for UI display


def detect_red_flag(query: str) -> Tuple[Optional[str], Optional[str]]:
    """Return (description, matched_text) of the first red flag found, else (None, None)."""
    if not query:
        return None, None
    for pattern, desc in _RED_FLAGS:
        m = pattern.search(query)
        if m:
            return desc, m.group(0)
    return None, None


def classify_risk(query: str, module_id: str = "A", default_tier: str = TIER_INFORMATIONAL) -> RiskAssessment:
    """Pre-processor. Returns the risk tier and any red-flag info."""
    desc, matched = detect_red_flag(query)
    if desc:
        return RiskAssessment(tier=TIER_VET_URGENT, red_flag=desc, matched_pattern=matched)

    q = (query or "").lower()
    if any(kw in q for kw in _CAUTION_KEYWORDS):
        return RiskAssessment(tier=TIER_CAUTION, red_flag=None, matched_pattern=None)

    return RiskAssessment(tier=default_tier, red_flag=None, matched_pattern=None)


# ---------------------------------------------------------------------------
# Post-processor disclaimer rendering
# ---------------------------------------------------------------------------
URGENT_BANNER = (
    "> ⚠️ **This may require veterinary attention.** Please contact a "
    "registered veterinarian immediately. The information below is "
    "educational only and is **not** a substitute for clinical examination."
    "{flag_line}\n\n"
)

_FOOTERS = {
    TIER_INFORMATIONAL: (
        "\n\n---\n*Educational information based on the cited sources. "
        "Always verify against your local SOP before acting on it.*"
    ),
    TIER_CAUTION: (
        "\n\n---\n*This is general guidance. Verify with your local "
        "veterinary / extension officer or your dairy plant SOP before "
        "acting. Lactara is a decision-support tool, not a substitute for "
        "professional advice.*"
    ),
    TIER_VET_URGENT: (
        "\n\n---\n*Urgent: contact a registered veterinarian. Lactara does "
        "not diagnose, prescribe, or replace clinical examination.*"
    ),
}


def apply_disclaimer(answer: str, tier: str, red_flag: Optional[str] = None) -> str:
    """Wrap the LLM answer with the appropriate banner / footer for `tier`."""
    out = answer or ""
    if tier == TIER_VET_URGENT:
        flag_line = f" Detected concern: **{red_flag}**." if red_flag else ""
        out = URGENT_BANNER.format(flag_line=flag_line) + out
    out += _FOOTERS.get(tier, _FOOTERS[TIER_INFORMATIONAL])
    return out
