"""Feed ration balancer.

Targets are computed using simplified NRC-2001 / ICAR factorial method:

  Maintenance DMI       (kg DM/d) ~= 2.0 % of body weight
  Lactation DMI         (kg DM/d) ~= 0.4  per kg of milk (3.5% fat)

  CP target (g/d)       = (CP_maintenance) + 90 * milk_yield_kg
                        ~= 0.6 g CP / kg BW (maint) + 90 g CP / kg milk

  ME target (Mcal/d)    = 0.0808 * BW^0.75   (NRC maintenance)
                        + 1.10  * milk_yield_kg   (Mcal ME / kg of 4% FCM)

This is intentionally simple — the bot will recommend a vet/nutritionist
for high-yielding herds (>25 kg/d).
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class FeedRationInput:
    body_weight_kg: float
    milk_yield_kg: float
    fat_pct: float = 4.0
    days_in_milk: int = 100


def run(payload: dict) -> dict:
    inp = FeedRationInput(
        body_weight_kg=float(payload.get("body_weight_kg", 400)),
        milk_yield_kg=float(payload.get("milk_yield_kg", 10)),
        fat_pct=float(payload.get("fat_pct", 4.0)),
        days_in_milk=int(payload.get("days_in_milk", 100)),
    )
    bw, my, fat = inp.body_weight_kg, inp.milk_yield_kg, inp.fat_pct
    if bw <= 0 or my < 0:
        return {"error": "body_weight_kg must be > 0 and milk_yield_kg >= 0"}

    # 4% fat-corrected milk
    fcm = my * (0.4 + 0.15 * fat)

    dmi_maint = 0.02 * bw                              # 2% of BW
    dmi_lact = 0.4 * my                                # 0.4 kg DM per kg milk
    dmi_total = round(dmi_maint + dmi_lact, 2)

    cp_maint_g = 0.6 * bw                              # g CP per kg BW
    cp_lact_g = 90.0 * my                              # g CP per kg milk
    cp_total_g = round(cp_maint_g + cp_lact_g, 0)
    cp_pct_dm = round(100.0 * cp_total_g / 1000.0 / dmi_total, 1) if dmi_total else 0.0

    me_maint_mcal = 0.0808 * (bw ** 0.75)
    me_lact_mcal = 1.10 * fcm
    me_total_mcal = round(me_maint_mcal + me_lact_mcal, 2)
    me_density_mcal_kg = round(me_total_mcal / dmi_total, 2) if dmi_total else 0.0

    # Suggested ration mix (educational starting point only)
    if my < 8:
        mix = {
            "green_fodder_kg": round(0.05 * bw, 1),
            "dry_fodder_kg": round(0.01 * bw, 1),
            "concentrate_kg": round(my * 0.4 + 1, 1),
        }
    elif my < 15:
        mix = {
            "green_fodder_kg": round(0.06 * bw, 1),
            "dry_fodder_kg": round(0.012 * bw, 1),
            "concentrate_kg": round(my * 0.45 + 1, 1),
        }
    else:
        mix = {
            "green_fodder_kg": round(0.07 * bw, 1),
            "dry_fodder_kg": round(0.015 * bw, 1),
            "concentrate_kg": round(my * 0.5 + 1.5, 1),
            "bypass_protein_kg": round(0.05 * my, 2),
        }

    flags = []
    if my > 25:
        flags.append("High-yielding cow — please cross-check with a "
                     "qualified dairy nutritionist or vet.")
    if fat > 5.5 or fat < 2.5:
        flags.append("Unusual fat percentage — verify lab result before "
                     "acting on this ration.")

    return {
        "inputs": {
            "body_weight_kg": bw, "milk_yield_kg": my,
            "fat_pct": fat, "days_in_milk": inp.days_in_milk,
        },
        "targets": {
            "dmi_kg": dmi_total,
            "cp_g_per_day": cp_total_g,
            "cp_pct_dm": cp_pct_dm,
            "me_mcal_per_day": me_total_mcal,
            "me_density_mcal_per_kg_dm": me_density_mcal_kg,
            "fcm_4pct_kg": round(fcm, 2),
        },
        "suggested_mix_kg_as_fed": mix,
        "notes": [
            "Targets follow NRC-2001 simplified factorial method.",
            "Provide free access to mineral mixture (50–100 g/d) and clean water.",
            "Recheck body condition score every 30 days.",
        ],
        "warnings": flags,
    }
