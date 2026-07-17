from __future__ import annotations

import math
from enum import Enum
from itertools import pairwise

from pydantic import Field, model_validator

from chalktrace.contracts.models import StrictModel


def _sigmoid(value: float) -> float:
    if value >= 0:
        exp = math.exp(-value)
        return 1 / (1 + exp)
    exp = math.exp(value)
    return exp / (1 + exp)


class ObjectiveLoading(StrictModel):
    objective_id: str
    discrimination: float = Field(gt=0, le=4)


class ItemParameters(StrictModel):
    item_id: str
    difficulty: float = Field(ge=-6, le=6)
    loadings: tuple[ObjectiveLoading, ...]
    calibration_version: str

    @model_validator(mode="after")
    def unique_objectives(self) -> ItemParameters:
        ids = [loading.objective_id for loading in self.loadings]
        if not ids or len(ids) != len(set(ids)):
            raise ValueError("Item loadings must contain unique objectives")
        return self


class ObjectivePosterior(StrictModel):
    objective_id: str
    mean: float = Field(ge=-6, le=6)
    variance: float = Field(gt=0, le=9)
    observations: int = Field(default=0, ge=0)


class MisconceptionPosterior(StrictModel):
    misconception_id: str
    alpha: float = Field(default=1, gt=0)
    beta: float = Field(default=4, gt=0)
    evidence_events: int = Field(default=0, ge=0)
    last_evidence_at: str | None = None
    daily_decay: float = Field(default=0.08, ge=0, le=1)


class RepresentationPosterior(StrictModel):
    representation: str
    alpha: float = Field(default=1, gt=0)
    beta: float = Field(default=1, gt=0)
    exposures: int = Field(default=0, ge=0)


class AssistanceLevel(str, Enum):
    NONE = "none"
    HINT = "hint"
    WORKED_SOLUTION = "worked_solution"


class AssistanceState(StrictModel):
    unassisted_attempts: int = Field(default=0, ge=0)
    hinted_attempts: int = Field(default=0, ge=0)
    worked_solution_attempts: int = Field(default=0, ge=0)
    assisted_successes: int = Field(default=0, ge=0)
    unassisted_successes: int = Field(default=0, ge=0)


class TransferState(StrictModel):
    alpha: float = Field(default=1, gt=0)
    beta: float = Field(default=2, gt=0)
    observations: int = Field(default=0, ge=0)


class ExposureState(StrictModel):
    recent_item_ids: tuple[str, ...] = ()
    consecutive_active_minutes: float = Field(default=0, ge=0, le=1440)
    fatigue_signal: float = Field(default=0, ge=0, le=1)
    fatigue_source: str = "learner_or_interaction_signal_only"


class CalibrationBin(StrictModel):
    lower: float = Field(ge=0, le=1)
    upper: float = Field(gt=0, le=1)
    observed_rate: float = Field(ge=0, le=1)
    sample_count: int = Field(ge=1)

    @model_validator(mode="after")
    def ordered(self) -> CalibrationBin:
        if self.lower >= self.upper:
            raise ValueError("Calibration bin lower bound must precede upper bound")
        return self


class ReliabilityCalibration(StrictModel):
    calibration_id: str
    bins: tuple[CalibrationBin, ...]
    minimum_bin_samples: int = Field(default=30, ge=1)

    @model_validator(mode="after")
    def ordered_non_overlapping(self) -> ReliabilityCalibration:
        if not self.bins:
            raise ValueError("Reliability calibration requires bins")
        ordered = sorted(self.bins, key=lambda item: item.lower)
        if tuple(ordered) != self.bins:
            raise ValueError("Calibration bins must be ordered")
        if any(left.upper > right.lower for left, right in pairwise(ordered)):
            raise ValueError("Calibration bins cannot overlap")
        return self

    def apply(self, probability: float) -> tuple[float, str, bool]:
        for index, item in enumerate(self.bins):
            final_bin = index == len(self.bins) - 1
            if item.lower <= probability < item.upper or (final_bin and probability == item.upper):
                sufficient = item.sample_count >= self.minimum_bin_samples
                return (
                    item.observed_rate if sufficient else probability,
                    self.calibration_id if sufficient else "calibration_bin_sparse",
                    sufficient,
                )
        return probability, "calibration_out_of_range", False


class TwinState(StrictModel):
    schema_version: str = "learning-twin.v1"
    learner_id: str
    objectives: tuple[ObjectivePosterior, ...]
    interactions: int = Field(default=0, ge=0)
    estimator: str = "bayesian-mdirt.mean-field-laplace.v1"
    misconceptions: tuple[MisconceptionPosterior, ...] = ()
    representations: tuple[RepresentationPosterior, ...] = ()
    assistance: AssistanceState = AssistanceState()
    transfer: TransferState = TransferState()
    exposure: ExposureState = ExposureState()
    accessibility_constraints: tuple[str, ...] = ()
    calibration_cohort: str | None = None
    drift_flag: bool = False
    out_of_distribution: bool = False

    @model_validator(mode="after")
    def unique_objectives(self) -> TwinState:
        ids = [objective.objective_id for objective in self.objectives]
        if len(ids) != len(set(ids)):
            raise ValueError("Twin objective IDs must be unique")
        misconception_ids = [item.misconception_id for item in self.misconceptions]
        if len(misconception_ids) != len(set(misconception_ids)):
            raise ValueError("Twin misconception IDs must be unique")
        representation_ids = [item.representation for item in self.representations]
        if len(representation_ids) != len(set(representation_ids)):
            raise ValueError("Twin representation IDs must be unique")
        return self


class ProbabilityEstimate(StrictModel):
    mean: float = Field(ge=0, le=1)
    lower_95: float = Field(ge=0, le=1)
    upper_95: float = Field(ge=0, le=1)
    epistemic_sd: float = Field(ge=0)
    method: str
    data_sufficiency: str
    abstain: bool
    calibration_status: str = "not_empirically_calibrated"
    calibrated: bool = False
    authority: str = "estimate_only"


class BayesianLearningTwin:
    """Online multidimensional 2PL IRT with a diagonal Gaussian posterior.

    The approximation is intentionally inspectable. A temporal neural tracer can
    challenge it offline, but cannot replace it without held-out calibration and
    abstention evidence.
    """

    def predict(
        self,
        state: TwinState,
        item: ItemParameters,
        *,
        calibration: ReliabilityCalibration | None = None,
    ) -> ProbabilityEstimate:
        objectives = {objective.objective_id: objective for objective in state.objectives}
        missing = [loading.objective_id for loading in item.loadings if loading.objective_id not in objectives]
        if missing:
            raise ValueError(f"Twin is missing item objectives: {', '.join(sorted(missing))}")
        logit_mean = -item.difficulty
        logit_variance = 0.0
        observations = 0
        for loading in item.loadings:
            posterior = objectives[loading.objective_id]
            logit_mean += loading.discrimination * posterior.mean
            logit_variance += loading.discrimination**2 * posterior.variance
            observations += posterior.observations
        # Logistic-normal approximation for the posterior predictive mean.
        adjusted = logit_mean / math.sqrt(1 + math.pi * logit_variance / 8)
        raw_mean = _sigmoid(adjusted)
        if calibration is None:
            mean = raw_mean
            calibration_status = "not_empirically_calibrated"
            calibrated = False
        else:
            mean, calibration_status, calibrated = calibration.apply(raw_mean)
        logit_sd = math.sqrt(logit_variance)
        lower = _sigmoid(logit_mean - 1.96 * logit_sd)
        upper = _sigmoid(logit_mean + 1.96 * logit_sd)
        data_sufficiency = "sparse" if observations < 5 else "developing" if observations < 20 else "established"
        return ProbabilityEstimate(
            mean=mean,
            lower_95=lower,
            upper_95=upper,
            epistemic_sd=logit_sd,
            method=state.estimator,
            data_sufficiency=data_sufficiency,
            abstain=(
                upper - lower > 0.65
                or not calibrated
                or state.drift_flag
                or state.out_of_distribution
            ),
            calibration_status=calibration_status,
            calibrated=calibrated,
        )

    def update(
        self,
        state: TwinState,
        item: ItemParameters,
        *,
        correct: bool,
        evidence_weight: float,
        misconception_id: str | None = None,
        representation: str | None = None,
        assistance_level: AssistanceLevel = AssistanceLevel.NONE,
        transfer_distance: float = 0,
        occurred_at: str | None = None,
        fatigue_signal: float | None = None,
    ) -> TwinState:
        if not 0 <= evidence_weight <= 1:
            raise ValueError("evidence_weight must be between zero and one")
        if not 0 <= transfer_distance <= 1:
            raise ValueError("transfer_distance must be between zero and one")
        if fatigue_signal is not None and not 0 <= fatigue_signal <= 1:
            raise ValueError("fatigue_signal must be between zero and one")
        by_id = {objective.objective_id: objective for objective in state.objectives}
        prediction = self.predict(state, item)
        residual = float(correct) - prediction.mean
        if evidence_weight > 0:
            for loading in item.loadings:
                old = by_id[loading.objective_id]
                curvature = (
                    evidence_weight
                    * prediction.mean
                    * (1 - prediction.mean)
                    * loading.discrimination**2
                )
                precision = 1 / old.variance + curvature
                variance = 1 / precision
                mean = old.mean + variance * evidence_weight * loading.discrimination * residual
                by_id[loading.objective_id] = old.model_copy(
                    update={
                        "mean": max(-6.0, min(6.0, mean)),
                        "variance": variance,
                        "observations": old.observations + 1,
                    }
                )

        misconceptions = {item.misconception_id: item for item in state.misconceptions}
        if misconception_id is not None and not correct and evidence_weight > 0:
            old_misconception = misconceptions.get(
                misconception_id,
                MisconceptionPosterior(misconception_id=misconception_id),
            )
            misconceptions[misconception_id] = old_misconception.model_copy(
                update={
                    "alpha": old_misconception.alpha + evidence_weight,
                    "evidence_events": old_misconception.evidence_events + 1,
                    "last_evidence_at": occurred_at,
                }
            )

        representations = {item.representation: item for item in state.representations}
        if representation is not None:
            old_representation = representations.get(
                representation,
                RepresentationPosterior(representation=representation),
            )
            representations[representation] = old_representation.model_copy(
                update={
                    "alpha": old_representation.alpha + (evidence_weight if correct else 0),
                    "beta": old_representation.beta + (evidence_weight if not correct else 0),
                    "exposures": old_representation.exposures + 1,
                }
            )

        assistance = state.assistance
        assistance_updates: dict[str, int] = {}
        if assistance_level is AssistanceLevel.NONE:
            assistance_updates["unassisted_attempts"] = assistance.unassisted_attempts + 1
            if correct:
                assistance_updates["unassisted_successes"] = assistance.unassisted_successes + 1
        elif assistance_level is AssistanceLevel.HINT:
            assistance_updates["hinted_attempts"] = assistance.hinted_attempts + 1
            if correct:
                assistance_updates["assisted_successes"] = assistance.assisted_successes + 1
        else:
            assistance_updates["worked_solution_attempts"] = assistance.worked_solution_attempts + 1
            if correct:
                assistance_updates["assisted_successes"] = assistance.assisted_successes + 1
        assistance = assistance.model_copy(update=assistance_updates)

        transfer = state.transfer
        if transfer_distance >= 0.5 and evidence_weight > 0:
            transfer = transfer.model_copy(
                update={
                    "alpha": transfer.alpha + (evidence_weight if correct else 0),
                    "beta": transfer.beta + (evidence_weight if not correct else 0),
                    "observations": transfer.observations + 1,
                }
            )
        recent = (*state.exposure.recent_item_ids, item.item_id)[-20:]
        exposure = state.exposure.model_copy(
            update={
                "recent_item_ids": recent,
                "fatigue_signal": (
                    state.exposure.fatigue_signal if fatigue_signal is None else fatigue_signal
                ),
            }
        )
        return state.model_copy(
            update={
                "objectives": tuple(by_id[item.objective_id] for item in state.objectives),
                "interactions": state.interactions + 1,
                "misconceptions": tuple(misconceptions[key] for key in sorted(misconceptions)),
                "representations": tuple(representations[key] for key in sorted(representations)),
                "assistance": assistance,
                "transfer": transfer,
                "exposure": exposure,
            }
        )


def misconception_probability(
    posterior: MisconceptionPosterior,
    *,
    elapsed_days: float,
) -> float:
    if elapsed_days < 0:
        raise ValueError("elapsed_days cannot be negative")
    observed = posterior.alpha / (posterior.alpha + posterior.beta)
    return observed * math.exp(-posterior.daily_decay * elapsed_days)
