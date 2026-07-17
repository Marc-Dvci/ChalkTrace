from __future__ import annotations

from chalktrace.retrieval import RetrievalInput, fuse_evidence
from chalktrace.sample import sample_sources


def test_exact_and_lexical_search_selects_minimal_grounding_set() -> None:
    result = fuse_evidence(
        RetrievalInput(
            query="velocity acceleration signed changes",
            sources=sample_sources(),
            dense_scores={"src_lecture_03_p4": 0.92},
            reranker_scores={"src_lecture_03_p4": 0.96},
        )
    )
    assert result.abstain is False
    assert result.selected[0].source_span_id == "src_lecture_03_p4"
    assert result.query_term_coverage == 1
    assert "cross_encoder_score" in result.candidates[0].stage_lineage
    assert result.model_scores_authoritative is False


def test_contradictory_selected_source_forces_abstention() -> None:
    result = fuse_evidence(
        RetrievalInput(
            query="velocity acceleration signed speed",
            sources=sample_sources(),
            contradiction_source_ids=frozenset({"src_lecture_03_p4"}),
        )
    )
    assert result.abstain is True
    assert "selected_evidence_has_contradiction" in result.reason_codes


def test_rights_restricted_source_is_never_selected() -> None:
    result = fuse_evidence(
        RetrievalInput(
            query="magnitude velocity grows object moves left",
            sources=sample_sources(),
            reranker_scores={"src_notes_sign_table": 1.0},
            disallowed_source_ids=frozenset({"src_notes_sign_table"}),
        )
    )
    assert all(item.source_span_id != "src_notes_sign_table" for item in result.selected)
    restricted = next(
        item for item in result.candidates if item.source_span_id == "src_notes_sign_table"
    )
    assert restricted.rights_allowed is False
    assert "rights_restricted_sources_excluded" in result.reason_codes


def test_unknown_model_score_reference_is_rejected() -> None:
    try:
        RetrievalInput(
            query="signed velocity",
            sources=sample_sources(),
            dense_scores={"forged": 0.9},
        )
    except ValueError as exc:
        assert "unknown sources" in str(exc)
    else:
        raise AssertionError("Unknown score references must fail closed")
