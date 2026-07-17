from __future__ import annotations

from chalktrace.flywheel import (
    ChallengeRecord,
    TrainingEligibility,
    materialize_challenge,
)


def record(eligibility: TrainingEligibility) -> ChallengeRecord:
    return ChallengeRecord(
        challenge_id="challenge_1",
        occurred_at="2026-07-14T12:00:00Z",
        target_id="item_1",
        target_hash="sha256:" + "a" * 64,
        outcome="withdrawn",
        reason_code="unsupported_claim",
        public_summary="The claim was not supported by the cited region.",
        failing_query_hash="sha256:" + "b" * 64,
        expected_source_ids=("source_good",),
        hard_negative_source_ids=("source_bad",),
        downstream_object_ids=("lesson_2",),
        eligibility=eligibility,
    )


def test_challenge_always_becomes_regression_and_invalidation_artifacts() -> None:
    artifacts = materialize_challenge(
        record(
            TrainingEligibility(
                rights_allow_training=False,
                privacy_reviewed=False,
                contains_learner_content=True,
                consent_scope="none",
            )
        )
    )
    assert artifacts.regression_fixture.challenge_id == "challenge_1"
    assert artifacts.invalidated_object_ids == ("item_1", "lesson_2")
    assert artifacts.retrieval_hard_negative is None
    assert artifacts.training_status == "withheld_from_training"


def test_training_artifact_requires_rights_privacy_and_training_consent() -> None:
    artifacts = materialize_challenge(
        record(
            TrainingEligibility(
                rights_allow_training=True,
                privacy_reviewed=True,
                contains_learner_content=False,
                consent_scope="training",
            )
        )
    )
    assert artifacts.retrieval_hard_negative is not None
    assert artifacts.retrieval_hard_negative.negative_source_ids == ("source_bad",)
    assert artifacts.training_status == "eligible_privacy_and_rights_reviewed"
