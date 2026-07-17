from __future__ import annotations

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from chalktrace.learning import (
    CandidateAction,
    ExplorationGate,
    PolicyMode,
    choose_action,
    sign_decision_card,
    verify_decision_card,
)


def candidate(activity_id: str, **updates: object) -> CandidateAction:
    values: dict[str, object] = {
        "activity_id": activity_id,
        "verified": True,
        "current": True,
        "prerequisite_ready": True,
        "experiment_safe": True,
        "expected_delayed_gain": 0.5,
        "gain_uncertainty": 0.1,
        "predicted_success": 0.7,
        "success_lower": 0.55,
        "success_upper": 0.82,
        "information_gain": 0.4,
        "cognitive_load": 0.45,
        "review_urgency": 0.5,
        "assessment_value": 0.7,
        "prerequisite_unlock": 0.3,
        "misconception_relevance": 0.5,
        "representation_distance": 0.4,
    }
    values.update(updates)
    return CandidateAction.model_validate(values)


def decide(
    *candidates: CandidateAction,
    mode: PolicyMode = PolicyMode.DETERMINISTIC,
    exploration_gate: ExplorationGate | None = None,
):
    return choose_action(
        tuple(candidates),
        decision_id="decision_1",
        learner_pseudonym="learner_pseudo",
        occurred_at="2026-07-14T12:00:00Z",
        twin_snapshot_hash="sha256:twin",
        seed=47,
        mode=mode,
        exploration_gate=exploration_gate,
    )


def test_unverified_candidate_is_never_selected_even_with_extreme_gain() -> None:
    card = decide(
        candidate("safe"),
        candidate("unsafe", verified=False, expected_delayed_gain=1, information_gain=1),
    )
    assert card.selected_activity_id == "safe"
    rejected = next(item for item in card.alternatives if item.activity_id == "unsafe")
    assert rejected.eligible is False
    assert "not_verified" in rejected.reason_codes


def test_decision_records_counterfactual_and_uncertainty() -> None:
    card = decide(candidate("best", review_urgency=0.9), candidate("second"))
    assert card.selected_activity_id == "best"
    assert card.counterfactual_activity_id == "second"
    assert card.alternatives[0].success_interval[0] < card.alternatives[0].success_interval[1]


def test_bounded_exploration_is_seeded_and_logs_propensities() -> None:
    inputs = (candidate("a"), candidate("b", expected_delayed_gain=0.49))
    gate = ExplorationGate(calibration_valid=True, overlap_valid=True, shadow_approved=True)
    first = decide(*inputs, mode=PolicyMode.BOUNDED_THOMPSON, exploration_gate=gate)
    second = decide(*inputs, mode=PolicyMode.BOUNDED_THOMPSON, exploration_gate=gate)
    assert first == second
    assert first.policy_mode is PolicyMode.BOUNDED_THOMPSON
    propensities = [item.propensity for item in first.alternatives]
    assert all(value is not None for value in propensities)
    assert abs(sum(value or 0 for value in propensities) - 1) < 1e-9


def test_exploration_without_calibration_overlap_and_shadow_gate_downgrades() -> None:
    card = decide(
        candidate("a"),
        candidate("b", expected_delayed_gain=0.49),
        mode=PolicyMode.BOUNDED_THOMPSON,
    )
    assert card.policy_mode is PolicyMode.DETERMINISTIC
    assert card.exploration_gate.permitted is False


def test_high_risk_candidate_cannot_enter_experiment() -> None:
    card = decide(
        candidate("restricted", risk_class="high", experiment_safe=True),
        candidate("safe", experiment_safe=False),
        mode=PolicyMode.BOUNDED_THOMPSON,
    )
    assert card.selected_activity_id == "safe"
    assert card.policy_mode is PolicyMode.DETERMINISTIC


def test_signature_binds_exact_decision() -> None:
    signed = sign_decision_card(
        decide(candidate("a"), candidate("b")),
        Ed25519PrivateKey.generate(),
        key_id="test-key",
    )
    assert verify_decision_card(signed)
    tampered = signed.model_copy(update={"selected_activity_id": "b"})
    assert not verify_decision_card(tampered)
