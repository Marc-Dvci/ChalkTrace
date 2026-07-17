from __future__ import annotations

from chalktrace.multimodal import (
    ClaimStatus,
    MediaKind,
    MisconceptionRule,
    ProcessorEvidence,
    TeachBackInput,
    analyze_teach_back,
)
from chalktrace.sample import sample_sources


def processor() -> ProcessorEvidence:
    return ProcessorEvidence(
        processor_id="deterministic-claim-baseline",
        processor_version="1.0.0",
        local=True,
        confidence=1,
    )


def negative_rule() -> MisconceptionRule:
    return MisconceptionRule(
        misconception_id="mis_negative_accel_means_slower",
        required_terms=frozenset({"negative", "acceleration", "slowing"}),
        socratic_question="What is the velocity direction, and how does it compare with acceleration?",
    )


def test_misconception_produces_one_inspectable_socratic_question() -> None:
    result = analyze_teach_back(
        TeachBackInput(
            submission_id="teach_1",
            media_kind=MediaKind.VOICE,
            derived_text="Negative acceleration always means slowing down.",
            derived_at="2026-07-14T12:00:00Z",
            processor=processor(),
            raw_media_received=True,
        ),
        sources=sample_sources(),
        misconception_rules=(negative_rule(),),
    )
    assert result.claims[0].status is ClaimStatus.MISCONCEPTION
    assert result.claims[0].misconception_id == "mis_negative_accel_means_slower"
    assert result.raw_retention == "ephemeral_deleted_after_derivation"
    assert "velocity direction" in result.diagnostic_question
    assert "emotion" in result.forbidden_inferences


def test_negated_misconception_is_not_mislabeled() -> None:
    result = analyze_teach_back(
        TeachBackInput(
            submission_id="teach_negated",
            media_kind=MediaKind.TEXT,
            derived_text="Negative acceleration does not always mean slowing down.",
            derived_at="2026-07-14T12:00:00Z",
            processor=processor(),
        ),
        sources=sample_sources(),
        misconception_rules=(negative_rule(),),
    )
    assert result.claims[0].status is not ClaimStatus.MISCONCEPTION
    assert result.claims[0].misconception_id is None


def test_conditional_or_explicitly_corrected_claim_is_not_mislabeled() -> None:
    for index, explanation in enumerate(
        (
            "Negative acceleration can mean slowing when velocity is positive.",
            "The claim that negative acceleration always means slowing down is false.",
        )
    ):
        result = analyze_teach_back(
            TeachBackInput(
                submission_id=f"teach_qualified_{index}",
                media_kind=MediaKind.TEXT,
                derived_text=explanation,
                derived_at="2026-07-14T12:00:00Z",
                processor=processor(),
            ),
            sources=sample_sources(),
            misconception_rules=(negative_rule(),),
        )
        assert result.claims[0].status is not ClaimStatus.MISCONCEPTION
        assert result.claims[0].misconception_id is None


def test_supported_explanation_is_grounded_to_exact_locators() -> None:
    result = analyze_teach_back(
        TeachBackInput(
            submission_id="teach_2",
            media_kind=MediaKind.TEXT,
            derived_text="Velocity and acceleration are signed.",
            derived_at="2026-07-14T12:00:00Z",
            processor=processor(),
        ),
        sources=sample_sources(),
    )
    assert result.claims[0].status is ClaimStatus.SUPPORTED
    assert result.claims[0].source_span_ids == ("src_lecture_03_p4",)
    assert result.claims[0].source_locators


def test_unrelated_claim_abstains_instead_of_inventing_feedback() -> None:
    result = analyze_teach_back(
        TeachBackInput(
            submission_id="teach_3",
            media_kind=MediaKind.IMAGE,
            derived_text="Mitochondria synthesize proteins in medieval castles.",
            derived_at="2026-07-14T12:00:00Z",
            processor=processor(),
            raw_media_received=True,
        ),
        sources=sample_sources(),
    )
    assert result.abstain is True
    assert result.claims[0].status is ClaimStatus.INSUFFICIENT_EVIDENCE


def test_raw_save_requires_actual_media() -> None:
    try:
        TeachBackInput(
            submission_id="teach_4",
            media_kind=MediaKind.TEXT,
            derived_text="Velocity is signed.",
            derived_at="2026-07-14T12:00:00Z",
            processor=processor(),
            save_raw_with_consent=True,
        )
    except ValueError as exc:
        assert "none was received" in str(exc)
    else:
        raise AssertionError("Impossible raw-media retention must be rejected")
