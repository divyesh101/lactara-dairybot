"""Tests for the calculator tools."""
from calculators import run_calculator


def test_unknown_calculator_returns_error():
    out = run_calculator("does_not_exist", {})
    assert out.get("error")


# ---------- feed ration ----------------------------------------------------
def test_feed_ration_basic():
    out = run_calculator("feed_ration", {
        "body_weight_kg": 400, "milk_yield_kg": 10, "fat_pct": 4.0,
    })
    t = out["targets"]
    # DMI ~= 2% BW + 0.4 * yield = 8 + 4 = 12 kg
    assert 11 < t["dmi_kg"] < 13
    # CP target = 0.6 * 400 + 90 * 10 = 240 + 900 = 1140 g
    assert 1100 < t["cp_g_per_day"] < 1200


def test_feed_ration_high_yield_warns():
    out = run_calculator("feed_ration", {
        "body_weight_kg": 600, "milk_yield_kg": 30,
    })
    assert any("nutritionist" in w.lower() or "vet" in w.lower() for w in out["warnings"])


def test_feed_ration_rejects_zero_weight():
    out = run_calculator("feed_ration", {"body_weight_kg": 0, "milk_yield_kg": 10})
    assert out.get("error")


# ---------- pasteurization equivalence ------------------------------------
def test_pasteurization_htst_passes_5_log():
    out = run_calculator("pasteurization_eq", {
        "temperature_c": 72, "holding_time_s": 15,
    })
    assert out["results"]["passes_target"] is True
    assert out["results"]["log_reduction_achieved"] >= 5


def test_pasteurization_too_cold_fails():
    out = run_calculator("pasteurization_eq", {
        "temperature_c": 55, "holding_time_s": 1,
    })
    # At 55 °C / 1s the log-reduction should be far below 5
    assert out["results"]["log_reduction_achieved"] < 1


def test_pasteurization_canonical_block_present():
    out = run_calculator("pasteurization_eq", {
        "temperature_c": 72, "holding_time_s": 15,
    })
    canon = out["canonical_treatments"]
    assert "LTLT_63C" in canon
    assert "HTST_72C" in canon
    assert "UHT_138C" in canon


# ---------- SCC severity --------------------------------------------------
def test_scc_normal_no_vet_referral():
    out = run_calculator("scc_severity", {"scc_cells_per_ml": 80_000})
    assert out["band"] == "normal"
    assert out["vet_referral_required"] is False


def test_scc_subclinical_triggers_vet():
    out = run_calculator("scc_severity", {"scc_cells_per_ml": 350_000})
    assert out["vet_referral_required"] is True


def test_scc_clinical_band_is_clinical():
    out = run_calculator("scc_severity", {"scc_cells_per_ml": 1_500_000})
    assert out["band"] == "clinical"
    assert out["vet_referral_required"] is True


def test_scc_negative_value_rejected():
    out = run_calculator("scc_severity", {"scc_cells_per_ml": -1})
    assert out.get("error")


# ---------- cold chain risk -----------------------------------------------
def test_cold_chain_4c_4h_is_low_risk():
    out = run_calculator("cold_chain_risk", {
        "ambient_temperature_c": 4, "hours_outside_chain": 4,
        "initial_log_cfu_per_ml": 4.0,
    })
    assert out["risk_band"] == "low"


def test_cold_chain_30c_8h_is_high_or_spoiled():
    out = run_calculator("cold_chain_risk", {
        "ambient_temperature_c": 30, "hours_outside_chain": 8,
        "initial_log_cfu_per_ml": 4.0,
    })
    assert out["risk_band"] in {"high", "spoiled"}


def test_cold_chain_negative_hours_rejected():
    out = run_calculator("cold_chain_risk", {
        "ambient_temperature_c": 25, "hours_outside_chain": -1,
        "initial_log_cfu_per_ml": 4.0,
    })
    assert out.get("error")


# ---------- adulteration test selector ------------------------------------
def test_adulteration_water_recommends_lactometer():
    out = run_calculator("adulteration_test_selector", {"symptom": "milk seems watery"})
    names = [t["name"] for m in out["matches"] for t in m["tests"]]
    assert any("Lactometer" in n for n in names)


def test_adulteration_urea_recommends_dmab():
    out = run_calculator("adulteration_test_selector", {"symptom": "suspect urea added"})
    names = [t["name"] for m in out["matches"] for t in m["tests"]]
    assert any("DMAB" in n for n in names)


def test_adulteration_no_match_returns_fallback_advice():
    out = run_calculator("adulteration_test_selector", {"symptom": "rainbow colour"})
    assert out["matches"] == []
    assert "fallback_advice" in out


# ---------- CIP cycle -----------------------------------------------------
def test_cip_cycle_returns_5_steps_plus_optional():
    out = run_calculator("cip_cycle", {"soil_load": "normal", "line_size": "medium"})
    assert len(out["cycle"]) == 5
    assert out["optional_sanitiser_step"]["step"] == 6
    assert out["total_active_minutes"] > 0


def test_cip_cycle_invalid_soil_load_errors():
    out = run_calculator("cip_cycle", {"soil_load": "extreme"})
    assert out.get("error")
