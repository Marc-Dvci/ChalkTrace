from __future__ import annotations

from chalktrace.learning import (
    AssistanceLevel,
    BayesianLearningTwin,
    CalibrationBin,
    ItemParameters,
    MemoryRating,
    MemoryState,
    ObjectiveLoading,
    ObjectivePosterior,
    ReliabilityCalibration,
    TwinState,
    misconception_probability,
    review_memory,
)


def state() -> TwinState:
    return TwinState(
        learner_id="learner_pseudo",
        objectives=(
            ObjectivePosterior(objective_id="signs", mean=0, variance=1),
            ObjectivePosterior(objective_id="graphs", mean=-0.4, variance=1.4),
        ),
    )


def item() -> ItemParameters:
    return ItemParameters(
        item_id="item_1",
        difficulty=0.2,
        loadings=(
            ObjectiveLoading(objective_id="signs", discrimination=1.2),
            ObjectiveLoading(objective_id="graphs", discrimination=0.6),
        ),
        calibration_version="course-prior.v1",
    )


def test_correct_observation_increases_probability_and_reduces_uncertainty() -> None:
    twin = BayesianLearningTwin()
    before = twin.predict(state(), item())
    updated = twin.update(state(), item(), correct=True, evidence_weight=1)
    after = twin.predict(updated, item())
    assert after.mean > before.mean
    assert after.epistemic_sd < before.epistemic_sd


def test_worked_solution_weight_does_not_inflate_ability() -> None:
    twin = BayesianLearningTwin()
    updated = twin.update(state(), item(), correct=True, evidence_weight=0)
    assert updated.objectives == state().objectives
    assert updated.interactions == 1


def test_twin_tracks_misconception_representation_assistance_and_transfer() -> None:
    updated = BayesianLearningTwin().update(
        state(),
        item(),
        correct=False,
        evidence_weight=0.8,
        misconception_id="mis_sign",
        representation="graph",
        assistance_level=AssistanceLevel.HINT,
        transfer_distance=0.7,
        occurred_at="2026-07-14T12:00:00Z",
        fatigue_signal=0.3,
    )
    assert updated.misconceptions[0].misconception_id == "mis_sign"
    assert updated.representations[0].representation == "graph"
    assert updated.representations[0].beta > 1
    assert updated.assistance.hinted_attempts == 1
    assert updated.transfer.beta > 2
    assert updated.exposure.fatigue_signal == 0.3
    posterior = updated.misconceptions[0]
    initial = posterior.alpha / (posterior.alpha + posterior.beta)
    assert misconception_probability(posterior, elapsed_days=10) < initial


def test_sparse_twin_exposes_uncertainty_and_abstains() -> None:
    estimate = BayesianLearningTwin().predict(state(), item())
    assert estimate.data_sufficiency == "sparse"
    assert estimate.lower_95 < estimate.mean < estimate.upper_95
    assert estimate.abstain is True
    assert estimate.calibrated is False
    assert estimate.calibration_status == "not_empirically_calibrated"


def test_reliability_calibration_is_explicit_and_sample_gated() -> None:
    calibration = ReliabilityCalibration(
        calibration_id="heldout-course.v1",
        bins=(CalibrationBin(lower=0, upper=1, observed_rate=0.62, sample_count=100),),
    )
    estimate = BayesianLearningTwin().predict(state(), item(), calibration=calibration)
    assert estimate.mean == 0.62
    assert estimate.calibrated is True
    assert estimate.calibration_status == "heldout-course.v1"


def test_memory_failure_shortens_stability_and_records_lapse() -> None:
    original = MemoryState(card_id="card", stability_days=10)
    result = review_memory(
        original,
        rating=MemoryRating.AGAIN,
        elapsed_days=8,
        reviewed_at="2026-07-14T12:00:00Z",
    )
    assert result.stability_days < original.stability_days
    assert result.lapses == 1
    assert result.reviews == 1


def test_memory_success_grows_stability() -> None:
    original = MemoryState(card_id="card", stability_days=2)
    result = review_memory(
        original,
        rating=MemoryRating.GOOD,
        elapsed_days=2,
        reviewed_at="2026-07-14T12:00:00Z",
    )
    assert result.stability_days > original.stability_days
    assert result.scheduled_days >= 1
