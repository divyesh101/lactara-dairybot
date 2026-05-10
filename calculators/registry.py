"""Calculator registry: id -> (label, description, schema, runner).

Schemas are simple — each input field has a `type` (number / string / enum)
plus optional `default`, `min`, `max`, `unit`. The React frontend reads this
to auto-build forms.
"""
from __future__ import annotations

from typing import Callable

from . import (
    adulteration_test_selector,
    cip_cycle,
    cold_chain_risk,
    feed_ration,
    pasteurization_eq,
    scc_severity,
)


CALCULATORS: dict[str, dict] = {
    "feed_ration": {
        "id": "feed_ration",
        "label": "Feed Ration Balancer",
        "module": "B",
        "description": "Compute DM intake, CP, and ME targets for a lactating cow.",
        "inputs": [
            {"name": "body_weight_kg",  "type": "number", "default": 400, "min": 100, "max": 900, "unit": "kg",      "label": "Body weight"},
            {"name": "milk_yield_kg",   "type": "number", "default": 10,  "min": 0,   "max": 60,  "unit": "kg/day",  "label": "Daily milk yield"},
            {"name": "fat_pct",         "type": "number", "default": 4.0, "min": 2.0, "max": 7.0, "unit": "%",       "label": "Milk fat %"},
            {"name": "days_in_milk",    "type": "number", "default": 100, "min": 0,   "max": 365, "unit": "days",    "label": "Days in milk"},
        ],
        "runner": feed_ration.run,
    },
    "pasteurization_eq": {
        "id": "pasteurization_eq",
        "label": "Pasteurization Equivalence",
        "module": "E",
        "description": "Time-temperature equivalence and log-reduction for any thermal treatment.",
        "inputs": [
            {"name": "temperature_c",         "type": "number", "default": 72.0,  "min": 50,  "max": 160, "unit": "°C", "label": "Treatment temperature"},
            {"name": "holding_time_s",        "type": "number", "default": 15.0,  "min": 0.1, "max": 7200, "unit": "s",  "label": "Holding time"},
            {"name": "z_value_c",             "type": "number", "default": 4.6,   "min": 1,   "max": 20,  "unit": "°C", "label": "z-value"},
            {"name": "ref_temperature_c",     "type": "number", "default": 72.0,  "min": 50,  "max": 100, "unit": "°C", "label": "Reference temperature"},
            {"name": "ref_d_value_s",         "type": "number", "default": 0.5,   "min": 0.001, "max": 600, "unit": "s",  "label": "Reference D-value"},
            {"name": "target_log_reduction",  "type": "number", "default": 5,     "min": 1,   "max": 12,  "unit": "log", "label": "Target log-reduction"},
        ],
        "runner": pasteurization_eq.run,
    },
    "scc_severity": {
        "id": "scc_severity",
        "label": "Somatic Cell Count Interpreter",
        "module": "C",
        "description": "Map an SCC value to a mastitis severity band, with vet-referral logic.",
        "inputs": [
            {"name": "scc_cells_per_ml", "type": "number", "default": 250000, "min": 0, "max": 10000000, "unit": "cells/mL", "label": "Somatic Cell Count"},
        ],
        "runner": scc_severity.run,
    },
    "cold_chain_risk": {
        "id": "cold_chain_risk",
        "label": "Cold-Chain Breach Risk",
        "module": "D",
        "description": "Estimate microbial growth in raw milk after a temperature breach.",
        "inputs": [
            {"name": "ambient_temperature_c",   "type": "number", "default": 25.0, "min": -5,   "max": 50,  "unit": "°C",         "label": "Ambient temperature"},
            {"name": "hours_outside_chain",     "type": "number", "default": 4.0,  "min": 0,    "max": 48,  "unit": "h",          "label": "Time outside chain"},
            {"name": "initial_log_cfu_per_ml",  "type": "number", "default": 4.0,  "min": 1,    "max": 8,   "unit": "log10 CFU/mL", "label": "Initial log CFU/mL"},
        ],
        "runner": cold_chain_risk.run,
    },
    "adulteration_test_selector": {
        "id": "adulteration_test_selector",
        "label": "Milk Adulteration Test Selector",
        "module": "F",
        "description": "Suggest the right confirmatory test for a suspected adulterant.",
        "inputs": [
            {"name": "symptom", "type": "string", "default": "milk seems watery", "label": "Describe the suspected adulteration"},
        ],
        "runner": adulteration_test_selector.run,
    },
    "cip_cycle": {
        "id": "cip_cycle",
        "label": "CIP Cycle Planner",
        "module": "E",
        "description": "Generate a 5-step CIP cycle scaled by soil load and line size.",
        "inputs": [
            {"name": "soil_load",  "type": "enum", "default": "normal", "options": ["light", "normal", "heavy", "burn-on"], "label": "Soil load"},
            {"name": "line_size",  "type": "enum", "default": "medium", "options": ["small", "medium", "large"],            "label": "Line size"},
            {"name": "surface",    "type": "enum", "default": "stainless_steel", "options": ["stainless_steel", "aluminium"], "label": "Contact surface"},
        ],
        "runner": cip_cycle.run,
    },
}


def calculator_choices() -> list[dict]:
    """JSON-serialisable list for the React Tools menu (runner stripped)."""
    out = []
    for c in CALCULATORS.values():
        d = {k: v for k, v in c.items() if k != "runner"}
        out.append(d)
    return out


def run_calculator(calc_id: str, payload: dict) -> dict:
    if calc_id not in CALCULATORS:
        return {"error": f"Unknown calculator '{calc_id}'. Known: {sorted(CALCULATORS)}"}
    runner: Callable[[dict], dict] = CALCULATORS[calc_id]["runner"]
    try:
        result = runner(payload or {})
        result.setdefault("calculator_id", calc_id)
        result.setdefault("calculator_label", CALCULATORS[calc_id]["label"])
        return result
    except Exception as e:
        return {"error": f"Calculator '{calc_id}' failed: {e}"}
