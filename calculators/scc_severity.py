"""Somatic Cell Count -> mastitis severity interpretation.

Reference bands (cells/mL of milk) — IDF / NMC consensus, often cited in
Indian extension bulletins:

  < 100,000      Normal — healthy quarter
  100k – 200k    Borderline / early subclinical
  200k – 500k    Subclinical mastitis (regulatory limit in many EU markets)
  500k – 1M      Subclinical, significant yield loss
  > 1,000,000    Clinical — strong vet referral

This is screening, not diagnosis. The output ALWAYS includes a vet-referral
note when SCC > 200,000.
"""
from __future__ import annotations


def run(payload: dict) -> dict:
    try:
        scc = float(payload.get("scc_cells_per_ml", 0))
    except (TypeError, ValueError):
        return {"error": "scc_cells_per_ml must be a number"}

    if scc < 0:
        return {"error": "SCC cannot be negative"}

    if scc < 100_000:
        band = "normal"
        severity = "Healthy quarter"
        action = "Continue routine milking hygiene; re-test monthly."
        vet_referral = False
        yield_loss_pct = 0.0
    elif scc < 200_000:
        band = "borderline"
        severity = "Early subclinical / borderline"
        action = ("Strengthen pre- and post-milking teat dipping. Re-test in "
                  "1 week and consider California Mastitis Test (CMT).")
        vet_referral = False
        yield_loss_pct = 2.5
    elif scc < 500_000:
        band = "subclinical"
        severity = "Subclinical mastitis"
        action = ("Run California Mastitis Test on each quarter. Identify "
                  "the affected quarter, segregate the milk, and consult a "
                  "registered veterinarian for culture-guided therapy.")
        vet_referral = True
        yield_loss_pct = 6.0
    elif scc < 1_000_000:
        band = "moderate-subclinical"
        severity = "Significant subclinical mastitis"
        action = ("Quarter-level CMT and milk culture. Veterinary "
                  "consultation needed. Expected yield loss ~10–15%.")
        vet_referral = True
        yield_loss_pct = 12.0
    else:
        band = "clinical"
        severity = "Likely clinical mastitis"
        action = ("URGENT: examine the cow today. Look for swollen / hot "
                  "quarters and abnormal milk. Contact a registered "
                  "veterinarian for clinical examination and prescription "
                  "treatment.")
        vet_referral = True
        yield_loss_pct = 25.0

    return {
        "inputs": {"scc_cells_per_ml": scc},
        "band": band,
        "severity": severity,
        "estimated_yield_loss_pct": yield_loss_pct,
        "action": action,
        "vet_referral_required": vet_referral,
        "regulatory_note": (
            "FSSAI does not currently set an SCC limit for raw milk in India, "
            "but the EU bulk-tank limit is 400,000 cells/mL. Most Indian "
            "co-operatives use 200,000 as a flag for action."
        ),
    }
