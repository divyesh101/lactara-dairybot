"""Pasteurization time-temperature equivalence (D-value / z-value math).

Reference: standard thermobacteriology
    D_T2 = D_T1 * 10 ** (-(T2 - T1) / z)

For Coxiella burnetii (the dairy pasteurization benchmark organism),
typical reference values:
    D_60 ~= 36 s,  z ~= 4.6 °C   (FDA / IDF)

LTLT  = 63 °C / 30 min
HTST  = 72 °C / 15 s
UHT   = 138 °C / 2 s   (commercial sterility, but for comparison)

This calculator answers two questions:
  1. Given a temperature, what holding time is equivalent to LTLT/HTST?
  2. Given a (T, t) treatment, how many log-reductions of the reference
     organism does it deliver?
"""
from __future__ import annotations

from dataclasses import dataclass


# Defaults: Coxiella burnetii in milk (the dairy reference pathogen)
DEFAULT_REF_T = 72.0       # °C (HTST reference)
DEFAULT_REF_D = 0.5        # s, ~ industry consensus at 72 °C
DEFAULT_Z = 4.6            # °C
DEFAULT_LOG_REDUCTION = 5  # 5-log target


@dataclass
class PasteurizationInput:
    temperature_c: float
    holding_time_s: float
    z_value_c: float = DEFAULT_Z
    ref_temperature_c: float = DEFAULT_REF_T
    ref_d_value_s: float = DEFAULT_REF_D
    target_log_reduction: float = DEFAULT_LOG_REDUCTION


def _d_at(temperature_c: float, ref_t: float, ref_d: float, z: float) -> float:
    """D-value at `temperature_c` given a reference D-value at `ref_t`."""
    return ref_d * 10 ** (-(temperature_c - ref_t) / z)


def run(payload: dict) -> dict:
    inp = PasteurizationInput(
        temperature_c=float(payload.get("temperature_c", 72.0)),
        holding_time_s=float(payload.get("holding_time_s", 15.0)),
        z_value_c=float(payload.get("z_value_c", DEFAULT_Z)),
        ref_temperature_c=float(payload.get("ref_temperature_c", DEFAULT_REF_T)),
        ref_d_value_s=float(payload.get("ref_d_value_s", DEFAULT_REF_D)),
        target_log_reduction=float(payload.get("target_log_reduction", DEFAULT_LOG_REDUCTION)),
    )

    if inp.z_value_c <= 0 or inp.ref_d_value_s <= 0:
        return {"error": "z_value_c and ref_d_value_s must be > 0"}

    d_at_T = _d_at(inp.temperature_c, inp.ref_temperature_c, inp.ref_d_value_s, inp.z_value_c)
    log_reduction = inp.holding_time_s / d_at_T
    time_for_target_s = inp.target_log_reduction * d_at_T

    # F0-style equivalent time at the reference temperature (HTST 72 °C)
    equiv_time_at_ref_s = inp.holding_time_s * 10 ** ((inp.temperature_c - inp.ref_temperature_c) / inp.z_value_c)

    # Equivalent treatments at the three canonical temperatures
    canonical = {}
    for label, T in [("LTLT_63C", 63.0), ("HTST_72C", 72.0), ("UHT_138C", 138.0)]:
        d = _d_at(T, inp.ref_temperature_c, inp.ref_d_value_s, inp.z_value_c)
        canonical[label] = {
            "temperature_c": T,
            "d_value_s": round(d, 4),
            "time_for_5_log_s": round(5 * d, 3),
            "time_for_5_log_human": _humanise_seconds(5 * d),
        }

    return {
        "inputs": {
            "temperature_c": inp.temperature_c,
            "holding_time_s": inp.holding_time_s,
            "z_value_c": inp.z_value_c,
            "reference": {
                "T_c": inp.ref_temperature_c,
                "D_s": inp.ref_d_value_s,
                "organism": "Coxiella burnetii (dairy pasteurization reference)",
            },
            "target_log_reduction": inp.target_log_reduction,
        },
        "results": {
            "d_value_at_T_s": round(d_at_T, 4),
            "log_reduction_achieved": round(log_reduction, 2),
            "time_for_target_log_s": round(time_for_target_s, 3),
            "time_for_target_log_human": _humanise_seconds(time_for_target_s),
            "equivalent_time_at_ref_s": round(equiv_time_at_ref_s, 3),
            "passes_target": log_reduction >= inp.target_log_reduction,
        },
        "canonical_treatments": canonical,
        "interpretation": _interpret(log_reduction, inp.target_log_reduction),
    }


def _humanise_seconds(s: float) -> str:
    if s < 1:
        return f"{s*1000:.1f} ms"
    if s < 90:
        return f"{s:.1f} s"
    if s < 5400:
        return f"{s/60:.1f} min"
    return f"{s/3600:.2f} h"


def _interpret(log_red: float, target: float) -> str:
    if log_red >= target * 2:
        return f"Strong over-processing ({log_red:.1f}-log >> {target:.0f}-log target). Cooking flavour likely."
    if log_red >= target:
        return f"Adequate ({log_red:.1f}-log) — meets {target:.0f}-log target."
    if log_red >= target * 0.6:
        return f"Marginal ({log_red:.1f}-log < {target:.0f}-log target). Increase time or temperature."
    return f"Insufficient ({log_red:.2f}-log). Product is NOT pasteurized."
