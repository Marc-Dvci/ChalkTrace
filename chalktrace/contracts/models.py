from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class CheckStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    INDETERMINATE = "indeterminate"


class SourceSpan(StrictModel):
    span_id: str
    document_title: str
    locator: str
    text: str
    media_type: str = "text/markdown"
    confidence: float = Field(ge=0, le=1)
    content_hash: str
    preview_url: str | None = None
    license: str | None = None
    attribution_url: str | None = None


class Concept(StrictModel):
    concept_id: str
    title: str
    description: str
    mastery: float = Field(ge=0, le=1)
    importance: float = Field(ge=0, le=1)
    x: float
    y: float
    source_span_ids: tuple[str, ...]
    prerequisite_ids: tuple[str, ...] = ()
    state: Literal["mastered", "learning", "ready", "locked"]
    lesson_id: str | None = None


class Choice(StrictModel):
    choice_id: str
    text: str


class ItemPublic(StrictModel):
    item_id: str
    objective_id: str
    prompt: str
    choices: tuple[Choice, ...]
    source_span_ids: tuple[str, ...]
    hint_stage: str = "none"


class CheckResult(StrictModel):
    name: str
    status: CheckStatus
    code: str
    summary: str
    evidence_refs: tuple[str, ...] = ()
    candidate_hash: str | None = Field(default=None, pattern=r"^sha256:[a-f0-9]{64}$")
    verification_policy: str | None = None
    verifier_id: str | None = None
    verifier_version: str | None = None
    evidence_hash: str | None = Field(default=None, pattern=r"^sha256:[a-f0-9]{64}$")


class SourceBinding(StrictModel):
    span_id: str
    content_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")


class Attestation(StrictModel):
    algorithm: Literal["ed25519"] = "ed25519"
    key_id: str
    public_key: str
    signature: str


class ProofCard(StrictModel):
    schema_version: Literal["proof-card.v1"] = "proof-card.v1"
    proof_id: str
    object_hash: str
    object_type: str
    source_span_ids: tuple[str, ...]
    source_bindings: tuple[SourceBinding, ...]
    claim_ids: tuple[str, ...]
    verification_policy: str
    checks: tuple[CheckResult, ...]
    model_ids: tuple[str, ...]
    prompt_hashes: tuple[str, ...]
    model_lineage_status: Literal["declared_fixture", "provider_verified"]
    provider_response_ids: tuple[str, ...] = ()
    created_at: datetime
    attestation: Attestation | None = None

    @model_validator(mode="after")
    def unique_checks(self) -> ProofCard:
        names = [check.name for check in self.checks]
        if len(names) != len(set(names)):
            raise ValueError("ProofCard check names must be unique")
        binding_ids = [binding.span_id for binding in self.source_bindings]
        if len(binding_ids) != len(set(binding_ids)):
            raise ValueError("ProofCard source bindings must be unique")
        if tuple(binding_ids) != self.source_span_ids:
            raise ValueError("ProofCard source IDs and content-hash bindings must match")
        for check in self.checks:
            if check.candidate_hash != self.object_hash:
                raise ValueError("Every ProofCard check must bind the exact object hash")
            if check.verification_policy != self.verification_policy:
                raise ValueError("Every ProofCard check must bind the verification policy")
            if not check.verifier_id or not check.verifier_version or not check.evidence_hash:
                raise ValueError("Every ProofCard check needs attributable verifier evidence")
        if self.model_lineage_status == "provider_verified" and not self.provider_response_ids:
            raise ValueError("Provider-verified lineage requires provider response IDs")
        if self.model_lineage_status == "declared_fixture" and self.provider_response_ids:
            raise ValueError("Declared fixtures cannot claim provider response IDs")
        return self


class Activity(StrictModel):
    activity_id: str
    title: str
    reason: str
    representation: str
    target_p_correct: float = Field(ge=0, le=1)
    verified: bool


class AssessmentClaim(StrictModel):
    claim_id: str
    text: str
    status: Literal["provisional", "withdrawn"]
    source_span_ids: tuple[str, ...]
    planning_weight: float = Field(ge=0, le=1)
    withdrawn_by: str | None = None


class Rejection(StrictModel):
    candidate_id: str
    version: int
    stage: str
    code: str
    summary: str
    candidate_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    evidence_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    evidence_refs: tuple[str, ...]
    public_excerpt: str
    redaction_reason: str
    replacement_id: str | None = None
    candidate_manifest: dict[str, Any]
    manifest_scope: Literal["exact_public_candidate", "answer_redacted_projection"]
    blocking_check: CheckResult
    counterexample_id: str
    counterexample_summary: str

    @model_validator(mode="after")
    def verifier_evidence_binds_candidate(self) -> Rejection:
        if self.blocking_check.status is CheckStatus.PASS:
            raise ValueError("A rejection must contain a blocking verifier result")
        if self.blocking_check.name != self.stage:
            raise ValueError("The blocking check must match the rejected pipeline stage")
        if self.blocking_check.code != self.code:
            raise ValueError("The blocking check code must match the rejection code")
        if self.blocking_check.candidate_hash != self.candidate_hash:
            raise ValueError("The blocking check must bind the rejected candidate")
        if self.blocking_check.evidence_hash != self.evidence_hash:
            raise ValueError("The rejection evidence hash must come from its blocking check")
        return self


class LessonRelease(StrictModel):
    lesson_id: str
    activity_id: str
    title: str
    subtitle: str
    duration_min: int = Field(ge=1)
    concept_id: str
    item: ItemPublic
    artifact: dict[str, Any]
    proof_card: ProofCard

    @model_validator(mode="after")
    def proof_binds_item_sources(self) -> LessonRelease:
        if not set(self.item.source_span_ids) <= set(self.proof_card.source_span_ids):
            raise ValueError("A released lesson's ProofCard must bind every cited item source")
        return self


class DemoPayload(StrictModel):
    release_hash: str
    workspace_id: str
    course_title: str
    learner_name: str
    assessment_label: str
    days_to_assessment: int
    due_reviews: int
    sources: tuple[SourceSpan, ...]
    concepts: tuple[Concept, ...]
    lessons: tuple[LessonRelease, ...] = ()
    current_item: ItemPublic
    next_activity: Activity
    assessment_claims: tuple[AssessmentClaim, ...]
    withdrawn_target_ids: tuple[str, ...] = ()
    plan_revision: int = Field(default=1, ge=1)
    proof_card: ProofCard
    rejections: tuple[Rejection, ...]
    artifact: dict[str, Any]


class ChallengeOutcome(StrictModel):
    challenge_id: str
    target_id: str
    status: Literal["upheld", "corrected", "withdrawn", "escalated"]
    headline: str
    explanation: str
    checks_run: tuple[str, ...]
    check_results: tuple[CheckResult, ...] = ()
    affected_objects: tuple[str, ...]
    cache_revoked: bool
    reason_digest: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    frozen_object_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    state_version: int = Field(ge=1)
    revoked_cache_paths: tuple[str, ...] = ()
    dependency_changes: tuple[str, ...] = ()
    execution_mode: Literal["deterministic_demo", "live_gpt_5_6"] = "deterministic_demo"
    model_used: bool = False
