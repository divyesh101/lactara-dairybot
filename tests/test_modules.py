"""Tests for modules/registry.py."""
from modules import MODULES, get_module, module_choices
from config import Config


def test_all_nine_modules_registered():
    ids = [m.id for m in MODULES]
    assert ids == ["A", "B", "C", "D", "E", "F", "G", "H", "I"]
    assert sorted(ids) == Config.MODULE_IDS


def test_every_module_has_four_starter_prompts():
    for m in MODULES:
        assert len(m.starter_prompts) == 4, f"{m.id} has {len(m.starter_prompts)} starter prompts"
        for p in m.starter_prompts:
            assert p and isinstance(p, str)


def test_each_module_has_a_system_prompt_and_keywords():
    for m in MODULES:
        assert m.system_prompt and len(m.system_prompt) > 100
        assert m.keywords and len(m.keywords) >= 5
        assert m.title
        assert m.disclaimer_tier in {"informational", "caution", "veterinary_urgent"}


def test_animal_modules_default_to_caution_tier():
    assert get_module("A").disclaimer_tier == "caution"
    assert get_module("C").disclaimer_tier == "caution"


def test_get_module_unknown_id_falls_back_to_A():
    assert get_module("ZZ").id == "A"
    assert get_module("").id == "A"


def test_module_choices_serialises_cleanly():
    rows = module_choices()
    assert len(rows) == 9
    required = {"id", "title", "display_name", "icon", "accent",
                "one_liner", "calculators", "vision_focus", "starter_prompts"}
    for r in rows:
        assert required.issubset(r.keys())
        # No unserialisable values
        import json
        json.dumps(r)


def test_calculator_ids_in_modules_are_real():
    """Every calculator id named in a module must exist in the registry."""
    from calculators import CALCULATORS
    for m in MODULES:
        for cid in m.calculators:
            assert cid in CALCULATORS, f"Module {m.id} references missing calculator {cid}"
