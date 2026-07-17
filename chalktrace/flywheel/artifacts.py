from __future__ import annotations

import hashlib
from typing import Literal

from pydantic import Field

from chalktrace.contracts.models import StrictModel
from chalktrace.verification.gate import canonical_json


class TrainingEligibility(StrictModel):
    rights_allow_training: bool
    privacy_reviewed: bool
    contains_learner_content: bool
    consent_scope: Literal["none", "evaluation", "training"]


class ChallengeRecord(StrictModel):
    challenge_id: str
    occurred_at: str
    target_id: str
    target_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    outcome: Literal["upheld", "corrected", "withdrawn", "escalated"]
    reason_code: str
    public_summary: str
    failing_query_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    expected_source_ids: tuple[str, ...]
    hard_negative_source_ids: tuple[str, ...] = ()
    downstream_object_ids: tuple[str, ...] = ()
    eligibility: TrainingEligibility


class RegressionFixture(StrictModel):
    fixture_id: str
    challenge_id: str
    target_hash: str
    expected_outcome: str
    reason_code: str
    content_hash: str


class RetrievalHardNegative(StrictModel):
    example_id: str
    query_hash: str
    positive_source_ids: tuple[str, ...]
    negative_source_ids: tuple[str, ...]
    origin_challenge_id: str


class FlywheelArtifacts(StrictModel):
    schema_version: str = "challenge-flywheel.v1"
    regression_fixture: RegressionFixture
    retrieval_hard_negative: RetrievalHardNegative | None
    training_status: str
    invalidated_object_ids: tuple[str, ...]
    prompt_evaluation_case_id: str


def materialize_challenge(record: ChallengeRecord) -> FlywheelArtifacts:
    fixture_payload = {
        "challenge_id": record.challenge_id,
        "target_hash": record.target_hash,
        "expected_outcome": record.outcome,
        "reason_code": record.reason_code,
    }
    fixture_hash = "sha256:" + hashlib.sha256(canonical_json(fixture_payload)).hexdigest()
    regression = RegressionFixture(
        fixture_id=f"regression_{record.challenge_id}",
        challenge_id=record.challenge_id,
        target_hash=record.target_hash,
        expected_outcome=record.outcome,
        reason_code=record.reason_code,
        content_hash=fixture_hash,
    )
    eligible = (
        record.eligibility.rights_allow_training
        and record.eligibility.privacy_reviewed
        and not record.eligibility.contains_learner_content
        and record.eligibility.consent_scope == "training"
    )
    hard_negative = None
    if eligible and record.hard_negative_source_ids:
        hard_negative = RetrievalHardNegative(
            example_id=f"hard_negative_{record.challenge_id}",
            query_hash=record.failing_query_hash,
            positive_source_ids=tuple(sorted(set(record.expected_source_ids))),
            negative_source_ids=tuple(sorted(set(record.hard_negative_source_ids))),
            origin_challenge_id=record.challenge_id,
        )
        training_status = "eligible_privacy_and_rights_reviewed"
    elif not eligible:
        training_status = "withheld_from_training"
    else:
        training_status = "no_hard_negative_supplied"
    return FlywheelArtifacts(
        regression_fixture=regression,
        retrieval_hard_negative=hard_negative,
        training_status=training_status,
        invalidated_object_ids=tuple(sorted({record.target_id, *record.downstream_object_ids})),
        prompt_evaluation_case_id=f"proofbench_{record.challenge_id}",
    )
