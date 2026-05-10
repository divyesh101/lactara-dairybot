"""Tests for safety.py — risk-tier classification, red-flag detection,
disclaimer rendering."""
import safety as S


# ---------- red-flag detector ---------------------------------------------
def test_blood_in_milk_triggers_urgent():
    desc, match = S.detect_red_flag("My cow has blood in milk this morning")
    assert desc and "blood in milk" in desc.lower()
    assert match.lower().startswith("blood in milk")


def test_recumbent_cow_triggers_urgent():
    desc, _ = S.detect_red_flag("found my cow recumbent and not moving")
    assert desc and "stand" in desc.lower()


def test_zoonotic_brucellosis_triggers_urgent():
    desc, _ = S.detect_red_flag("could this be brucellosis in my herd?")
    assert desc and "brucellosis" in desc.lower()


def test_high_temperature_triggers_urgent():
    desc, _ = S.detect_red_flag("the cow's temperature is 41 degrees C")
    assert desc and "temperature" in desc.lower()


def test_routine_query_does_not_trigger_red_flag():
    desc, _ = S.detect_red_flag("how much green fodder per day for a 400 kg cow?")
    assert desc is None


# ---------- tier classifier ------------------------------------------------
def test_classify_red_flag_returns_urgent_tier():
    ra = S.classify_risk("Sudden drop in milk yield and high fever")
    assert ra.tier == S.TIER_VET_URGENT
    assert ra.red_flag is not None


def test_classify_caution_keyword_bumps_tier():
    ra = S.classify_risk("What antibiotic should I use?", default_tier=S.TIER_INFORMATIONAL)
    assert ra.tier == S.TIER_CAUTION
    assert ra.red_flag is None


def test_classify_informational_stays_informational():
    ra = S.classify_risk("What is the LTLT pasteurization temperature?",
                         module_id="E", default_tier=S.TIER_INFORMATIONAL)
    assert ra.tier == S.TIER_INFORMATIONAL


# ---------- disclaimer post-processor --------------------------------------
def test_urgent_disclaimer_prepends_banner_and_appends_footer():
    out = S.apply_disclaimer("Educational text.", S.TIER_VET_URGENT, red_flag="blood in milk")
    assert "veterinary attention" in out.lower()
    assert "blood in milk" in out
    # footer also present
    assert "registered veterinarian" in out.lower()
    # original content survives
    assert "Educational text." in out


def test_informational_disclaimer_only_appends_footer():
    out = S.apply_disclaimer("Body.", S.TIER_INFORMATIONAL)
    assert out.startswith("Body.")
    assert "Educational information" in out


def test_caution_disclaimer_appends_caution_footer():
    out = S.apply_disclaimer("Advice.", S.TIER_CAUTION)
    assert "verify" in out.lower()
