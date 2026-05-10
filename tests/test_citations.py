"""Tests for citations.py — distance->similarity, bundle building, knowledge
gap detection, references rendering, confidence scoring."""
import citations as C
from langchain_core.documents import Document


def _doc(text, meta=None):
    return Document(page_content=text, metadata=meta or {})


# ---------- l2_to_cosine_sim ------------------------------------------------
def test_l2_distance_zero_is_perfect_similarity():
    assert C.l2_to_cosine_sim(0.0) == 1.0


def test_l2_distance_sqrt2_is_zero_similarity():
    # ||a - b||^2 = 2 -> cos = 0
    import math
    assert abs(C.l2_to_cosine_sim(math.sqrt(2.0))) < 1e-6


def test_l2_distance_clamped_to_zero():
    assert C.l2_to_cosine_sim(10.0) == 0.0


# ---------- build_bundle ----------------------------------------------------
def test_build_bundle_drops_image_chunks_by_default():
    bundle = C.build_bundle([
        (_doc("text chunk 1", {"type": "text", "filename": "a.pdf", "page": 1}), 0.3),
        (_doc("image chunk",  {"type": "image", "filename": "a.pdf", "page": 1}), 0.4),
    ])
    assert len(bundle.docs) == 1
    assert len(bundle.citations) == 1


def test_build_bundle_dedups_citations_by_source_and_page():
    """Two text chunks from the same page should share one citation entry."""
    bundle = C.build_bundle([
        (_doc("first half",  {"type": "text", "filename": "a.pdf", "page": 5}), 0.3),
        (_doc("second half", {"type": "text", "filename": "a.pdf", "page": 5}), 0.4),
        (_doc("other page",  {"type": "text", "filename": "a.pdf", "page": 6}), 0.5),
    ])
    assert len(bundle.docs) == 3
    assert len(bundle.citations) == 2  # page 5 deduped


def test_build_bundle_uses_richer_metadata_when_present():
    bundle = C.build_bundle([
        (_doc("chunk", {
            "type": "text", "filename": "paper.pdf", "page": 12,
            "title": "On milk fever in dairy cows",
            "authors": "Smith J. & Patel R.",
            "year": 2021,
            "source_type": "peer_reviewed",
            "evidence_level": 2,
            "doi_or_url": "https://doi.org/10.1234/x",
        }), 0.3),
    ])
    cit = bundle.citations[0]
    assert cit.title == "On milk fever in dairy cows"
    assert cit.authors == "Smith J. & Patel R."
    assert cit.year == 2021
    assert cit.source_type == "peer_reviewed"
    assert cit.evidence_level == 2
    assert cit.url == "https://doi.org/10.1234/x"


def test_knowledge_gap_fires_when_max_similarity_below_threshold():
    # All distances are huge -> similarities ~0 -> below threshold
    bundle = C.build_bundle([
        (_doc("noise", {"type": "text", "filename": "x.pdf", "page": 1}), 1.4),
    ])
    assert bundle.is_knowledge_gap is True


def test_knowledge_gap_does_not_fire_for_strong_match():
    bundle = C.build_bundle([
        (_doc("good", {"type": "text", "filename": "x.pdf", "page": 1}), 0.2),
    ])
    assert bundle.is_knowledge_gap is False


# ---------- references rendering -------------------------------------------
def test_references_markdown_renders_numbered_block():
    bundle = C.build_bundle([
        (_doc("c1", {"type": "text", "filename": "Foo.pdf", "page": 1, "year": 2020,
                     "source_type": "peer_reviewed", "evidence_level": 2,
                     "title": "Foo", "authors": "X et al.",
                     "doi_or_url": "https://example.org"}), 0.3),
    ])
    md = bundle.references_markdown()
    assert "References" in md
    assert "[1]" in md
    assert "Foo" in md
    assert "2020" in md
    assert "https://example.org" in md
    assert "peer reviewed" in md   # display label


def test_references_markdown_empty_when_no_citations():
    assert C.build_bundle([]).references_markdown() == ""


# ---------- confidence -----------------------------------------------------
def test_confidence_high_for_strong_peer_reviewed_matches():
    bundle = C.build_bundle([
        (_doc("c", {"type": "text", "filename": "p.pdf", "page": 1,
                    "source_type": "peer_reviewed", "evidence_level": 1}), 0.2),
        (_doc("c", {"type": "text", "filename": "p.pdf", "page": 2,
                    "source_type": "peer_reviewed", "evidence_level": 1}), 0.3),
    ])
    assert bundle.confidence_label == C.CONFIDENCE_HIGH


def test_confidence_low_for_weak_grey_literature():
    bundle = C.build_bundle([
        (_doc("c", {"type": "text", "filename": "ext.pdf", "page": 1,
                    "source_type": "other", "evidence_level": 3}), 1.2),
    ])
    assert bundle.confidence_label == C.CONFIDENCE_LOW


# ---------- referenced_indices ---------------------------------------------
def test_referenced_indices_finds_all_markers():
    answer = "Foo [1]. Bar [2] and [ 3 ]. Repeat [1]."
    assert C.referenced_indices(answer) == {1, 2, 3}


def test_referenced_indices_empty_for_no_markers():
    assert C.referenced_indices("plain text without markers") == set()
