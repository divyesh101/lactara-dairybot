"""Cold-chain breach risk estimator.

Microbial growth in raw milk follows roughly Q10 ~= 2-3 above 4 °C. We use
a simplified model:

    log10(N/N0) = mu * t      where mu is a temperature-dependent growth rate

Calibrated to literature values:
    @ 4 °C  : 0.02 log/h   (well-controlled cold chain — 12 hours -> 0.24 log)
    @ 10 °C : 0.10 log/h
    @ 20 °C : 0.30 log/h
    @ 30 °C : 0.55 log/h

We linearly interpolate between these breakpoints. Output is total log
increase plus a categorical risk band (low / medium / high / spoiled).
"""
from __future__ import annotations

# (temperature_c, log10 growth per hour)
_GROWTH_BREAKPOINTS = [
    (4.0, 0.02),
    (10.0, 0.10),
    (20.0, 0.30),
    (30.0, 0.55),
    (40.0, 0.80),
]


def _growth_rate(temp_c: float) -> float:
    if temp_c <= _GROWTH_BREAKPOINTS[0][0]:
        return _GROWTH_BREAKPOINTS[0][1]
    if temp_c >= _GROWTH_BREAKPOINTS[-1][0]:
        return _GROWTH_BREAKPOINTS[-1][1]
    for (t1, r1), (t2, r2) in zip(_GROWTH_BREAKPOINTS, _GROWTH_BREAKPOINTS[1:]):
        if t1 <= temp_c <= t2:
            frac = (temp_c - t1) / (t2 - t1)
            return r1 + frac * (r2 - r1)
    return _GROWTH_BREAKPOINTS[-1][1]


def run(payload: dict) -> dict:
    try:
        temp_c = float(payload.get("ambient_temperature_c", 25.0))
        hours = float(payload.get("hours_outside_chain", 4.0))
        initial_log = float(payload.get("initial_log_cfu_per_ml", 4.0))  # typical raw-milk
    except (TypeError, ValueError):
        return {"error": "ambient_temperature_c, hours_outside_chain, initial_log_cfu_per_ml must be numbers"}

    if hours < 0:
        return {"error": "hours_outside_chain cannot be negative"}

    rate = _growth_rate(temp_c)
    log_increase = rate * hours
    final_log = initial_log + log_increase

    if final_log < 5.5:
        band = "low"
        action = "Acceptable. Resume normal cold-chain handling and chill to ≤ 4 °C."
    elif final_log < 6.5:
        band = "medium"
        action = "Borderline. Run an MBRT or alcohol stability test before mixing into the bulk tank."
    elif final_log < 7.5:
        band = "high"
        action = "High microbial load. Reject for fluid milk; route only to high-heat products (UHT, milk powder) after lab clearance."
    else:
        band = "spoiled"
        action = "Reject. Likely above the FSSAI tolerable limit; product is unsafe for human consumption."

    return {
        "inputs": {
            "ambient_temperature_c": temp_c,
            "hours_outside_chain": hours,
            "initial_log_cfu_per_ml": initial_log,
        },
        "results": {
            "growth_rate_log_per_hour": round(rate, 3),
            "log_increase": round(log_increase, 2),
            "final_log_cfu_per_ml": round(final_log, 2),
            "final_cfu_per_ml": int(10 ** final_log),
        },
        "risk_band": band,
        "recommended_action": action,
        "fssai_reference": (
            "FSSAI raw-milk specification: total bacterial count ≤ 1×10^6 "
            "CFU/mL after 5 minutes of stirring; ≤ 4 °C target storage."
        ),
    }
