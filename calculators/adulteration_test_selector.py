"""Adulteration test selector — symptom -> recommended test(s).

Each rule maps a free-text symptom to one or more confirmatory tests with
a procedure outline. Lookup is keyword-based so the user can describe the
symptom naturally.
"""
from __future__ import annotations

_RULES = [
    {
        "symptoms": ["lower fat", "low fat", "watery", "thin", "diluted",
                     "added water", "more volume"],
        "tests": [
            {
                "name": "Lactometer reading",
                "principle": "Density of milk is reduced when water is added.",
                "procedure": "Measure milk at 27 °C. Reading < 26 (CLR) suggests dilution.",
            },
            {
                "name": "Freezing point depression",
                "principle": "Pure milk freezes at -0.530 to -0.575 °C; water raises it.",
                "procedure": "Cryoscope test. Reading > -0.525 °C indicates added water.",
            },
        ],
        "explanation": "Most common adulteration in India. Confirm with both density and cryoscope to avoid false positives from breed/season variation.",
    },
    {
        "symptoms": ["urea", "synthetic milk", "increased snf", "high snf",
                     "false snf"],
        "tests": [
            {
                "name": "DMAB (para-dimethylaminobenzaldehyde) test",
                "principle": "Forms yellow complex with urea.",
                "procedure": "5 mL milk + 5 mL DMAB reagent. Distinct yellow = urea positive.",
            },
            {
                "name": "Urease strip test",
                "principle": "Urease hydrolyses urea -> ammonia (pH change).",
                "procedure": "Dip strip; colour shift to blue indicates urea.",
            },
        ],
        "explanation": "Urea is added to mask water dilution by inflating the SNF reading.",
    },
    {
        "symptoms": ["starch", "thicken", "thickened", "increased viscosity",
                     "fake cream"],
        "tests": [
            {
                "name": "Iodine test for starch",
                "principle": "Starch + iodine -> blue-black complex.",
                "procedure": "Boil 5 mL milk, cool, add 2 drops Lugol's iodine. Blue-black = starch.",
            },
        ],
        "explanation": "Starch is sometimes added to thicken watered milk.",
    },
    {
        "symptoms": ["detergent", "soap", "foaming", "froth", "lather"],
        "tests": [
            {
                "name": "Detergent test (Methylene blue)",
                "principle": "Detergents alter dye partition behaviour.",
                "procedure": "5 mL milk + 0.1 mL of 0.1% bromocresol purple. Violet colour = detergent positive.",
            },
        ],
        "explanation": "Detergent is added to emulsify added oil/fat in synthetic milk.",
    },
    {
        "symptoms": ["sour", "spoiling fast", "curdles on boiling", "high acidity",
                     "neutralised", "neutralizer", "neutraliser", "soda",
                     "bicarbonate"],
        "tests": [
            {
                "name": "Rosalic acid test (for soda / neutralisers)",
                "principle": "Rosalic acid turns red in alkaline milk.",
                "procedure": "5 mL milk + 5 mL ethanol + few drops rosalic acid. Pink-red = neutraliser added.",
            },
            {
                "name": "Titratable acidity",
                "principle": "Lactic acid > 0.18% suggests bacterial spoilage.",
                "procedure": "Titrate 10 mL milk with 0.1 N NaOH using phenolphthalein.",
            },
            {
                "name": "Alcohol stability test",
                "principle": "Unstable proteins coagulate when mixed with 68% ethanol.",
                "procedure": "Mix equal parts milk and 68% alcohol; flocculation = unstable.",
            },
        ],
        "explanation": "Sour milk that does NOT clot with alcohol but tests pink with rosalic acid is a giveaway for bicarbonate adulteration.",
    },
    {
        "symptoms": ["preservative", "formalin", "formaldehyde",
                     "hydrogen peroxide", "h2o2", "long shelf"],
        "tests": [
            {
                "name": "Formalin (Hehner's test)",
                "principle": "Formaldehyde + sulphuric acid + Fe(III) -> violet ring.",
                "procedure": "Layer 1 mL conc. H2SO4 (with trace FeCl3) under 5 mL milk. Violet ring = formalin.",
            },
            {
                "name": "Hydrogen peroxide (paraphenylenediamine)",
                "principle": "H2O2 oxidises the indicator to a blue compound.",
                "procedure": "Add 2 drops paraphenylenediamine to 5 mL milk. Blue = H2O2 positive.",
            },
        ],
        "explanation": "Both are illegal preservatives under FSSAI.",
    },
    {
        "symptoms": ["microbial", "spoilage", "mbrt", "shelf life", "quality grade",
                     "raw milk grade", "platform test"],
        "tests": [
            {
                "name": "Methylene Blue Reduction Test (MBRT)",
                "principle": "Bacterial respiration reduces methylene blue to colourless.",
                "procedure": "10 mL milk + 1 mL methylene blue solution; incubate at 37 °C; record decolourisation time. < 30 min = poor.",
            },
            {
                "name": "Resazurin test",
                "principle": "Faster screening dye than methylene blue.",
                "procedure": "10 mL milk + 1 mL resazurin; observe colour at 10 min and 1 h.",
            },
        ],
        "explanation": "MBRT is the standard platform test at Indian co-operative collection centres.",
    },
]


def run(payload: dict) -> dict:
    symptom = (payload.get("symptom") or "").lower().strip()
    if not symptom:
        return {"error": "symptom is required"}

    matches = []
    for rule in _RULES:
        if any(kw in symptom for kw in rule["symptoms"]):
            matches.append({
                "explanation": rule["explanation"],
                "tests": rule["tests"],
            })

    if not matches:
        return {
            "inputs": {"symptom": symptom},
            "matches": [],
            "fallback_advice": (
                "No specific adulteration matched the description. Run a "
                "platform-test panel: lactometer + alcohol stability + MBRT, "
                "and a Gerber test for fat. Send a sample to a FSSAI-NABL "
                "accredited lab if any of these are abnormal."
            ),
        }

    return {
        "inputs": {"symptom": symptom},
        "matches": matches,
        "regulatory_note": (
            "All adulterants listed above are prohibited under the FSSAI "
            "Food Safety and Standards (Contaminants, Toxins and Residues) "
            "Regulations, 2011."
        ),
    }
