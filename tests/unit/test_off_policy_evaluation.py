from __future__ import annotations

from chalktrace.learning import (
    LoggedPolicyDecision,
    OffPolicyGuardrails,
    evaluate_policy_offline,
)


def decisions(count: int, *, target_probability: float = 0.5):
    return tuple(
        LoggedPolicyDecision(
            decision_id=f"decision_{index}",
            subgroup="group_a" if index % 2 else "group_b",
            logged_action_probability=0.5,
            target_action_probability=target_probability,
            delayed_reward=1 if index % 2 else 0,
            baseline_reward_prediction=0.5,
            target_reward_prediction=0.5,
        )
        for index in range(count)
    )


def test_identical_policy_has_stable_ips_snips_and_doubly_robust_estimates() -> None:
    report = evaluate_policy_offline(
        decisions(120),
        guardrails=OffPolicyGuardrails(
            minimum_samples=100,
            minimum_effective_sample_size=100,
            minimum_overlap_rate=0.9,
            maximum_importance_weight=2,
            minimum_subgroup_samples=30,
        ),
    )
    assert report.overall.inverse_propensity_estimate == 0.5
    assert report.overall.self_normalized_estimate == 0.5
    assert report.overall.doubly_robust_estimate == 0.5
    assert report.overall.effective_sample_size == 120
    assert report.activation_allowed is True


def test_low_effective_sample_size_blocks_activation() -> None:
    values = list(decisions(99, target_probability=0.01))
    values.append(
        values[0].model_copy(
            update={
                "decision_id": "rare_action",
                "logged_action_probability": 0.001,
                "target_action_probability": 1,
            }
        )
    )
    report = evaluate_policy_offline(tuple(values))
    assert report.activation_allowed is False
    assert "effective_sample_size_too_low" in report.guardrail_reason_codes
    assert "importance_weight_too_large" in report.guardrail_reason_codes
