"""CIP (Cleaning-In-Place) cycle planner.

Standard 5-step CIP for a dairy plate heat exchanger / pasteuriser line.
Defaults reflect IDF / EHEDG guidance:

  1. Pre-rinse (water)              5–10 min, 40–50 °C
  2. Caustic wash (NaOH 1–2 % w/v)  20–30 min, 75–85 °C
  3. Intermediate rinse (water)      5–10 min, 50–60 °C
  4. Acid wash (HNO3 0.5–1.0 %)    10–20 min, 60–70 °C
  5. Final rinse (potable water)    5–10 min, ambient
  (Optional sanitiser flush)

The calculator scales caustic / acid contact time with line size and soil
load and returns a printable cycle.
"""
from __future__ import annotations

_SOIL_FACTORS = {"light": 0.8, "normal": 1.0, "heavy": 1.4, "burn-on": 1.7}
_LINE_FACTORS = {"small": 0.9, "medium": 1.0, "large": 1.2}


def run(payload: dict) -> dict:
    soil = (payload.get("soil_load") or "normal").lower()
    line = (payload.get("line_size") or "medium").lower()
    surface = (payload.get("surface") or "stainless_steel").lower()

    if soil not in _SOIL_FACTORS:
        return {"error": f"soil_load must be one of {list(_SOIL_FACTORS)}"}
    if line not in _LINE_FACTORS:
        return {"error": f"line_size must be one of {list(_LINE_FACTORS)}"}

    f = _SOIL_FACTORS[soil] * _LINE_FACTORS[line]

    cycle = [
        {
            "step": 1, "name": "Pre-rinse",
            "agent": "Potable water",
            "concentration": "—",
            "temperature_c": "40–50",
            "duration_min": round(7 * f),
            "purpose": "Flush gross soil before chemicals.",
        },
        {
            "step": 2, "name": "Caustic wash",
            "agent": "Sodium hydroxide (NaOH)",
            "concentration": "1.0–2.0 % w/v",
            "temperature_c": "75–85",
            "duration_min": round(25 * f),
            "purpose": "Saponify fat, dissolve protein soils.",
        },
        {
            "step": 3, "name": "Intermediate rinse",
            "agent": "Potable water",
            "concentration": "—",
            "temperature_c": "50–60",
            "duration_min": round(7 * f),
            "purpose": "Flush caustic residues before acid; prevents salt formation.",
        },
        {
            "step": 4, "name": "Acid wash",
            "agent": "Nitric acid (HNO3)" if surface == "stainless_steel" else "Phosphoric acid (H3PO4)",
            "concentration": "0.5–1.0 % v/v",
            "temperature_c": "60–70",
            "duration_min": round(15 * f),
            "purpose": "Dissolve mineral / scale deposits; passivate stainless steel.",
        },
        {
            "step": 5, "name": "Final rinse",
            "agent": "Potable water (verified pH ~7)",
            "concentration": "—",
            "temperature_c": "Ambient",
            "duration_min": round(8 * f),
            "purpose": "Remove all chemical residues. Verify with conductivity sensor.",
        },
    ]

    sanitiser = {
        "step": 6, "name": "Sanitiser flush (optional, before next batch)",
        "agent": "Peracetic acid OR hot water (>85 °C, 10 min)",
        "concentration": "150–200 ppm peracetic",
        "temperature_c": "Ambient (chemical) / >85 (thermal)",
        "duration_min": 10,
        "purpose": "Reduce vegetative bacteria to safe levels.",
    }

    total_min = sum(s["duration_min"] for s in cycle)

    return {
        "inputs": {
            "soil_load": soil,
            "line_size": line,
            "surface": surface,
            "scaling_factor": round(f, 2),
        },
        "cycle": cycle,
        "optional_sanitiser_step": sanitiser,
        "total_active_minutes": total_min,
        "verification": [
            "Check final-rinse conductivity is ≤ 5 µS/cm above feed water.",
            "Swab a critical control point (e.g., regenerator section) and culture for TPC monthly.",
            "Log caustic/acid concentration at the start of each CIP — drift > 10% means top-up or fresh batch.",
        ],
        "safety_note": (
            "Caustic and acid solutions are corrosive. Operators must wear "
            "splash goggles, face shield, and chemical-resistant gloves. "
            "Never mix caustic and acid streams — exothermic reaction."
        ),
    }
