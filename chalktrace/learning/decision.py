from __future__ import annotations

import base64
import hashlib
import random
from enum import Enum

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from pydantic import Field, model_validator

from chalktrace.contracts.models import Attestation, StrictModel
from chalktrace.verification.gate import canonical_json


class PolicyMode(str, Enum):
    DETERMINISTIC = "deterministic"
    SHADOW = "shadow"
    BOUNDED_THOMPSON = "bounded_thompson"


class ExplorationGate(StrictModel):
    calibration_valid: bool = False
    overlap_valid: bool = False
    shadow_approved: bool = False
    restricted_domain: bool = False
    accessibility_accommodation_active: bool = False

    @property
    def permitted(self) -> bool:
        return (
            self.calibration_valid
            and self.overlap_valid
            and self.shadow_approved
            and not self.restricted_domain
            and not self.accessibility_accommodation_active
        )


class CandidateAction(StrictModel):
    activity_id: str
    verified: bool
    current: bool
    prerequisite_ready: bool
    accessibility_ready: bool = True
    risk_class: str = "low"
    experiment_safe: bool = False
    expected_delayed_gain: float = Field(ge=-1, le=1)
    gain_uncertainty: float = Field(ge=0, le=1)
    predicted_success: float = Field(ge=0, le=1)
    success_lower: float = Field(ge=0, le=1)
    success_upper: float = Field(ge=0, le=1)
    information_gain: float = Field(ge=0, le=1)
    cognitive_load: float = Field(ge=0, le=1)
    review_urgency: float = Field(ge=0, le=1)
    assessment_value: float = Field(ge=0, le=1)
    prerequisite_unlock: float = Field(ge=0, le=1)
    misconception_relevance: float = Field(ge=0, le=1)
    representation_distance: float = Field(ge=0, le=1)
    pedagogical_reasons: tuple[str, ...] = ()

    @model_validator(mode="after")
    def ordered_interval(self) -> CandidateAction:
        if not self.success_lower <= self.predicted_success <= self.success_upper:
            raise ValueError("Success estimate must lie inside its interval")
        return self


class AlternativeEvaluation(StrictModel):
    activity_id: str
    eligible: bool
    score: float | None
    reason_codes: tuple[str, ...]
    expected_delayed_gain: float
    gain_uncertainty: float
    predicted_success: float
    success_interval: tuple[float, float]
    information_gain: float
    cognitive_load: float
    propensity: float | None = Field(default=None, ge=0, le=1)


class DecisionCard(StrictModel):
    schema_version: str = "decision-card.v1"
    decision_id: str
    learner_pseudonym: str
    occurred_at: str
    selected_activity_id: str
    policy_version: str
    policy_mode: PolicyMode
    seed: int
    twin_snapshot_hash: str
    alternatives: tuple[AlternativeEvaluation, ...]
    selected_reason_codes: tuple[str, ...]
    counterfactual_activity_id: str | None
    learner_explanation: str
    exploration_gate: ExplorationGate = ExplorationGate()
    attestation: Attestation | None = None


def _hard_reasons(candidate: CandidateAction) -> tuple[str, ...]:
    reasons = []
    if not candidate.verified:
        reasons.append("not_verified")
    if not candidate.current:
        reasons.append("not_current")
    if not candidate.prerequisite_ready:
        reasons.append("prerequisite_not_ready")
    if not candidate.accessibility_ready:
        reasons.append("accessibility_not_ready")
    if candidate.success_lower < 0.35:
        reasons.append("failure_risk_too_high")
    if candidate.success_upper > 0.98:
        reasons.append("insufficient_challenge")
    if candidate.cognitive_load > 0.92:
        reasons.append("cognitive_load_too_high")
    if candidate.risk_class in {"high", "restricted"} and candidate.experiment_safe:
        reasons.append("unsafe_experiment_flag")
    return tuple(reasons)


def _score(candidate: CandidateAction) -> float:
    return (
        2.2 * candidate.expected_delayed_gain
        + 0.8 * candidate.information_gain
        + 1.1 * candidate.review_urgency
        + 1.0 * candidate.assessment_value
        + 0.8 * candidate.prerequisite_unlock
        + 0.9 * candidate.misconception_relevance
        + 0.25 * candidate.representation_distance
        - 0.75 * candidate.cognitive_load
        - 0.45 * candidate.gain_uncertainty
        - abs(candidate.predicted_success - 0.7)
    )


def _tie(seed: int, activity_id: str) -> int:
    return int.from_bytes(hashlib.sha256(f"{seed}:{activity_id}".encode()).digest()[:8], "big")


def _thompson_winner(candidates: tuple[CandidateAction, ...], seed: int) -> str:
    rng = random.Random(seed)
    return max(
        candidates,
        key=lambda item: (_score(item) + rng.normalvariate(0, item.gain_uncertainty), -_tie(seed, item.activity_id)),
    ).activity_id


def _propensities(candidates: tuple[CandidateAction, ...], seed: int) -> dict[str, float]:
    draws = 256
    counts = {candidate.activity_id: 0 for candidate in candidates}
    for offset in range(draws):
        counts[_thompson_winner(candidates, seed + 104729 * (offset + 1))] += 1
    return {key: value / draws for key, value in counts.items()}


def choose_action(
    candidates: tuple[CandidateAction, ...],
    *,
    decision_id: str,
    learner_pseudonym: str,
    occurred_at: str,
    twin_snapshot_hash: str,
    seed: int,
    mode: PolicyMode = PolicyMode.DETERMINISTIC,
    exploration_gate: ExplorationGate | None = None,
) -> DecisionCard:
    if not candidates:
        raise ValueError("At least one candidate is required")
    hard = {candidate.activity_id: _hard_reasons(candidate) for candidate in candidates}
    eligible = tuple(candidate for candidate in candidates if not hard[candidate.activity_id])
    if not eligible:
        raise ValueError("No safe verified activity is eligible")
    deterministic = max(eligible, key=lambda item: (_score(item), -_tie(seed, item.activity_id)))
    exploration_pool = tuple(
        item
        for item in eligible
        if item.risk_class == "low"
        and item.experiment_safe
        and abs(_score(item) - _score(deterministic)) <= 0.35
    )
    effective_mode = mode
    gate = exploration_gate or ExplorationGate()
    propensities: dict[str, float] = {}
    if mode is PolicyMode.BOUNDED_THOMPSON and gate.permitted and len(exploration_pool) >= 2:
        selected_id = _thompson_winner(exploration_pool, seed)
        selected = next(item for item in exploration_pool if item.activity_id == selected_id)
        propensities = _propensities(exploration_pool, seed)
    else:
        selected = deterministic
        if mode is PolicyMode.BOUNDED_THOMPSON:
            effective_mode = PolicyMode.DETERMINISTIC
    ranked = sorted(eligible, key=lambda item: (-_score(item), _tie(seed, item.activity_id)))
    counterfactual = next((item.activity_id for item in ranked if item.activity_id != selected.activity_id), None)
    evaluations = []
    for candidate in candidates:
        reasons = list(hard[candidate.activity_id])
        if not reasons:
            reasons.append("hard_constraints_satisfied")
            reasons.extend(candidate.pedagogical_reasons)
            if candidate.activity_id == selected.activity_id:
                reasons.append("highest_policy_value" if selected is deterministic else "bounded_exploration")
        evaluations.append(
            AlternativeEvaluation(
                activity_id=candidate.activity_id,
                eligible=not hard[candidate.activity_id],
                score=_score(candidate) if not hard[candidate.activity_id] else None,
                reason_codes=tuple(reasons),
                expected_delayed_gain=candidate.expected_delayed_gain,
                gain_uncertainty=candidate.gain_uncertainty,
                predicted_success=candidate.predicted_success,
                success_interval=(candidate.success_lower, candidate.success_upper),
                information_gain=candidate.information_gain,
                cognitive_load=candidate.cognitive_load,
                propensity=propensities.get(candidate.activity_id),
            )
        )
    explanation = (
        "This verified activity balances delayed learning value, review need, and a manageable "
        "challenge level. You can choose another eligible activity."
    )
    return DecisionCard(
        decision_id=decision_id,
        learner_pseudonym=learner_pseudonym,
        occurred_at=occurred_at,
        selected_activity_id=selected.activity_id,
        policy_version="constrained-learning-policy.v1",
        policy_mode=effective_mode,
        seed=seed,
        twin_snapshot_hash=twin_snapshot_hash,
        alternatives=tuple(evaluations),
        selected_reason_codes=next(
            item.reason_codes for item in evaluations if item.activity_id == selected.activity_id
        ),
        counterfactual_activity_id=counterfactual,
        learner_explanation=explanation,
        exploration_gate=gate,
    )


def _decision_payload(card: DecisionCard) -> bytes:
    return canonical_json(card.model_dump(mode="json", exclude={"attestation"}))


def sign_decision_card(
    card: DecisionCard, private_key: Ed25519PrivateKey, *, key_id: str
) -> DecisionCard:
    signature = private_key.sign(_decision_payload(card))
    public = private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return card.model_copy(
        update={
            "attestation": Attestation(
                key_id=key_id,
                public_key=base64.b64encode(public).decode("ascii"),
                signature=base64.b64encode(signature).decode("ascii"),
            )
        }
    )


def verify_decision_card(card: DecisionCard) -> bool:
    if card.attestation is None:
        return False
    try:
        key = Ed25519PublicKey.from_public_bytes(
            base64.b64decode(card.attestation.public_key, validate=True)
        )
        key.verify(base64.b64decode(card.attestation.signature, validate=True), _decision_payload(card))
    except (InvalidSignature, ValueError):
        return False
    return True
