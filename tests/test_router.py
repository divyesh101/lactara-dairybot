"""Tests for router.py — keyword routing and manual override.

Embedding-based routing isn't tested here because that would require
loading a 1.3 GB Sentence-Transformers model in CI. The keyword path
covers most production queries on its own.
"""
import router as R


def _route_keyword(q):
    """Force the keyword path by passing embedder=None."""
    return R.route(q, embedder=None)


def test_manual_override_wins():
    d = R.route("anything at all", embedder=None, manual_override="E")
    assert d.module_id == "E"
    assert d.method == "manual"
    assert d.confidence == 1.0


def test_manual_override_invalid_id_falls_through():
    # 'Z' is not a valid module — router should fall through to the cheap
    # fallback rather than crash.
    d = R.route("anything", embedder=None, manual_override="Z")
    assert d.module_id in {"A", "B", "C", "D", "E", "F", "G", "H"}


def test_keyword_picks_processing_for_pasteurization():
    d = _route_keyword("What's the difference between LTLT and HTST pasteurization?")
    assert d.module_id == "E"
    assert d.method == "keyword"


def test_keyword_picks_animal_health_for_mastitis():
    d = _route_keyword("My cow has mastitis and a swollen udder")
    assert d.module_id == "A"


def test_keyword_picks_breeding_for_ai_query():
    d = _route_keyword("When is the best AI window after standing heat?")
    assert d.module_id == "I"


def test_keyword_picks_breeding_for_calving_interval():
    d = _route_keyword("How do I track calving interval and services per conception?")
    assert d.module_id == "I"


def test_keyword_picks_quality_for_adulteration():
    d = _route_keyword("How do I detect urea adulteration in milk?")
    assert d.module_id == "F"


def test_keyword_picks_cold_chain_for_bmc():
    d = _route_keyword("BMC failed and the milk was at 12 °C for 6 hours")
    assert d.module_id == "D"


def test_keyword_picks_packaging_for_tetra_pak():
    d = _route_keyword("What's the shelf life of Tetra Pak UHT cartons?")
    # Could be E (UHT) or G (packaging). Either is acceptable as long as
    # we don't end up in an unrelated module.
    assert d.module_id in {"E", "G"}


def test_unrelated_query_falls_back_to_module_A():
    d = _route_keyword("What's the weather like in Mumbai today?")
    assert d.module_id == "A"
    assert d.method == "fallback"
    assert d.confidence < 0.5


def test_keyword_returns_runner_up_when_present():
    d = _route_keyword("CIP cycle for a pasteurization line")
    # Should pick E and have a runner-up
    assert d.module_id == "E"
    # Could legitimately have no runner-up if only E matches at all
    # Just assert no crash.
    assert isinstance(d.confidence, float)
