from __future__ import annotations

from chalktrace.pedagogy import (
    DOCUMENTED_MISCONCEPTIONS,
    documented_misconception,
    misconception_evidence,
)
from chalktrace.sample import PRIVATE_GRADER


def test_every_diagnosable_misconception_names_published_research() -> None:
    diagnosable = {
        misconception_id
        for grader in PRIVATE_GRADER.values()
        for misconception_id in grader["misconceptions"].values()
    }
    assert diagnosable
    undocumented = [
        misconception_id
        for misconception_id in diagnosable
        if documented_misconception(misconception_id) is None
    ]
    assert undocumented == []


def test_citations_resolve_to_real_dois_and_declare_their_scope() -> None:
    for entry in DOCUMENTED_MISCONCEPTIONS.values():
        citation = entry.citation
        assert citation.doi.startswith("10.1119/"), entry.misconception_id
        assert citation.url == f"https://doi.org/{citation.doi}"
        assert citation.year < 2026
        assert citation.publication == "American Journal of Physics"

    evidence = misconception_evidence("mis_graph_read_as_position")
    assert evidence is not None
    assert evidence["documented_family"] == "Graph as picture"
    assert evidence["evidence_scope"] == "documents_the_misconception_family_not_this_item"
    assert evidence["citation"]["doi"] == "10.1119/1.17449"


def test_graph_misconceptions_cite_the_kinematics_graph_study() -> None:
    for misconception_id in ("mis_graph_read_as_position", "mis_slope_confused_with_value"):
        entry = documented_misconception(misconception_id)
        assert entry is not None
        assert entry.citation.citation_id == "beichner_1994"


def test_acceleration_misconceptions_cite_the_acceleration_study() -> None:
    for misconception_id in (
        "mis_negative_accel_means_slower",
        "mis_final_velocity_over_time",
        "mis_speeding_up_means_positive_accel",
    ):
        entry = documented_misconception(misconception_id)
        assert entry is not None
        assert entry.citation.citation_id == "trowbridge_mcdermott_1981"


def test_unknown_misconception_has_no_fabricated_evidence() -> None:
    assert documented_misconception("mis_invented_by_us") is None
    assert misconception_evidence("mis_invented_by_us") is None
