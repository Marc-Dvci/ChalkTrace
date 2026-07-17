from __future__ import annotations

import math

from pydantic import Field

from chalktrace.contracts.models import StrictModel


class LoggedPolicyDecision(StrictModel):
    decision_id: str
    subgroup: str
    logged_action_probability: float = Field(gt=0, le=1)
    target_action_probability: float = Field(ge=0, le=1)
    delayed_reward: float = Field(ge=-1, le=1)
    baseline_reward_prediction: float = Field(ge=-1, le=1)
    target_reward_prediction: float = Field(ge=-1, le=1)


class OffPolicyEstimate(StrictModel):
    count: int = Field(gt=0)
    inverse_propensity_estimate: float
    self_normalized_estimate: float
    doubly_robust_estimate: float
    effective_sample_size: float = Field(ge=0)
    maximum_importance_weight: float = Field(ge=0)
    overlap_rate: float = Field(ge=0, le=1)


class OffPolicyReport(StrictModel):
    schema_version: str = "off-policy-evaluation.v1"
    overall: OffPolicyEstimate
    by_subgroup: dict[str, OffPolicyEstimate]
    activation_allowed: bool
    guardrail_reason_codes: tuple[str, ...]
    estimator_version: str = "ips-snips-dr.v1"


class OffPolicyGuardrails(StrictModel):
    minimum_samples: int = Field(default=100, ge=1)
    minimum_effective_sample_size: float = Field(default=50, gt=0)
    minimum_overlap_rate: float = Field(default=0.9, ge=0, le=1)
    maximum_importance_weight: float = Field(default=20, gt=0)
    minimum_subgroup_samples: int = Field(default=30, ge=1)


def _estimate(decisions: tuple[LoggedPolicyDecision, ...]) -> OffPolicyEstimate:
    if not decisions:
        raise ValueError("Off-policy estimation requires logged decisions")
    weights = tuple(
        item.target_action_probability / item.logged_action_probability for item in decisions
    )
    weighted_rewards = tuple(
        weight * item.delayed_reward for weight, item in zip(weights, decisions, strict=True)
    )
    ips = sum(weighted_rewards) / len(decisions)
    weight_sum = sum(weights)
    snips = sum(weighted_rewards) / weight_sum if weight_sum else 0.0
    doubly_robust = sum(
        item.target_reward_prediction
        + weight * (item.delayed_reward - item.baseline_reward_prediction)
        for weight, item in zip(weights, decisions, strict=True)
    ) / len(decisions)
    squared_sum = sum(weight * weight for weight in weights)
    effective_sample_size = weight_sum * weight_sum / squared_sum if squared_sum else 0.0
    overlap = sum(item.target_action_probability > 0 for item in decisions) / len(decisions)
    return OffPolicyEstimate(
        count=len(decisions),
        inverse_propensity_estimate=ips,
        self_normalized_estimate=snips,
        doubly_robust_estimate=doubly_robust,
        effective_sample_size=effective_sample_size,
        maximum_importance_weight=max(weights, default=0),
        overlap_rate=overlap,
    )


def evaluate_policy_offline(
    decisions: tuple[LoggedPolicyDecision, ...],
    *,
    guardrails: OffPolicyGuardrails | None = None,
) -> OffPolicyReport:
    if len({item.decision_id for item in decisions}) != len(decisions):
        raise ValueError("Logged decision IDs must be unique")
    rules = guardrails or OffPolicyGuardrails()
    overall = _estimate(decisions)
    subgroups = sorted({item.subgroup for item in decisions})
    by_subgroup = {
        subgroup: _estimate(tuple(item for item in decisions if item.subgroup == subgroup))
        for subgroup in subgroups
    }
    reasons: list[str] = []
    if overall.count < rules.minimum_samples:
        reasons.append("insufficient_samples")
    if overall.effective_sample_size < rules.minimum_effective_sample_size:
        reasons.append("effective_sample_size_too_low")
    if overall.overlap_rate < rules.minimum_overlap_rate:
        reasons.append("policy_overlap_too_low")
    if overall.maximum_importance_weight > rules.maximum_importance_weight:
        reasons.append("importance_weight_too_large")
    if any(value.count < rules.minimum_subgroup_samples for value in by_subgroup.values()):
        reasons.append("subgroup_sample_too_small")
    if not math.isfinite(overall.doubly_robust_estimate):
        reasons.append("estimate_not_finite")
    if not reasons:
        reasons.append("offline_guardrails_passed")
    return OffPolicyReport(
        overall=overall,
        by_subgroup=by_subgroup,
        activation_allowed=reasons == ["offline_guardrails_passed"],
        guardrail_reason_codes=tuple(reasons),
    )
