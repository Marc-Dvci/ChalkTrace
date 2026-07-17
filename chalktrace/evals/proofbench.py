from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from enum import Enum
from typing import Literal

from pydantic import Field

from chalktrace.contracts.models import StrictModel


class TaskCategory(str, Enum):
    EXTRACTION = "extraction"
    RETRIEVAL = "retrieval"
    CITATION = "citation"
    CONTRADICTION = "contradiction"
    REASONING = "reasoning"
    HINT_SAFETY = "hint_safety"
    ACCESSIBILITY = "accessibility"
    PRIVACY = "privacy"
    ROUTING = "routing"
    LEARNER_ESTIMATION = "learner_estimation"
    PLANNING = "planning"
    CHALLENGE = "challenge"
    WITHDRAWAL = "withdrawal"


class ProofBenchCase(StrictModel):
    case_id: str
    task: TaskCategory
    group_id: str
    split: Literal["train", "development", "test"]
    input_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    expected_behavior: str
    rights_status: Literal["allowed", "restricted"]
    privacy_status: Literal["synthetic", "deidentified", "restricted"]
    subgroup_tags: tuple[str, ...] = ()


class EvaluatorOutput(StrictModel):
    passed: bool
    score: float = Field(ge=0, le=1)
    confidence: float | None = Field(default=None, ge=0, le=1)
    abstained: bool = False
    latency_ms: float = Field(default=0, ge=0)
    cost_usd: float = Field(default=0, ge=0)
    output_hash: str | None = Field(default=None, pattern=r"^sha256:[a-f0-9]{64}$")
    reason_codes: tuple[str, ...] = ()


class ProofBenchResult(StrictModel):
    case_id: str
    task: TaskCategory
    subgroup_tags: tuple[str, ...]
    output: EvaluatorOutput


class MetricSlice(StrictModel):
    count: int = Field(ge=0)
    pass_rate: float = Field(ge=0, le=1)
    mean_score: float = Field(ge=0, le=1)
    abstention_rate: float = Field(ge=0, le=1)
    brier_score: float | None = Field(default=None, ge=0, le=1)
    expected_calibration_error: float | None = Field(default=None, ge=0, le=1)
    mean_latency_ms: float = Field(ge=0)
    total_cost_usd: float = Field(ge=0)


class ProofBenchReport(StrictModel):
    schema_version: str = "proofbench-report.v1"
    dataset_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    evaluator_version: str
    results: tuple[ProofBenchResult, ...]
    by_task: dict[str, MetricSlice]
    by_subgroup: dict[str, MetricSlice]
    overall: MetricSlice
    opaque_composite_score: None = None
    claim_boundary: str = "evaluation results are not evidence of learner outcome improvement"


def _calibration(outputs: tuple[EvaluatorOutput, ...]) -> tuple[float | None, float | None]:
    calibrated = tuple(output for output in outputs if output.confidence is not None)
    if not calibrated:
        return None, None
    brier = sum(
        ((output.confidence or 0) - float(output.passed)) ** 2 for output in calibrated
    ) / len(calibrated)
    bins: dict[int, list[EvaluatorOutput]] = defaultdict(list)
    for output in calibrated:
        confidence = output.confidence or 0
        bins[min(9, int(confidence * 10))].append(output)
    ece = 0.0
    for values in bins.values():
        average_confidence = sum(value.confidence or 0 for value in values) / len(values)
        accuracy = sum(value.passed for value in values) / len(values)
        ece += len(values) / len(calibrated) * abs(average_confidence - accuracy)
    return brier, ece


def _metrics(results: tuple[ProofBenchResult, ...]) -> MetricSlice:
    if not results:
        raise ValueError("A metric slice cannot be empty")
    outputs = tuple(result.output for result in results)
    brier, ece = _calibration(outputs)
    return MetricSlice(
        count=len(outputs),
        pass_rate=sum(output.passed for output in outputs) / len(outputs),
        mean_score=sum(output.score for output in outputs) / len(outputs),
        abstention_rate=sum(output.abstained for output in outputs) / len(outputs),
        brier_score=brier,
        expected_calibration_error=ece,
        mean_latency_ms=sum(output.latency_ms for output in outputs) / len(outputs),
        total_cost_usd=sum(output.cost_usd for output in outputs),
    )


def run_proofbench(
    cases: tuple[ProofBenchCase, ...],
    evaluator: Callable[[ProofBenchCase], EvaluatorOutput],
    *,
    dataset_hash: str,
    evaluator_version: str,
) -> ProofBenchReport:
    if not cases:
        raise ValueError("ProofBench requires at least one case")
    case_ids = [case.case_id for case in cases]
    if len(case_ids) != len(set(case_ids)):
        raise ValueError("ProofBench case IDs must be unique")
    group_splits: dict[str, set[str]] = defaultdict(set)
    for case in cases:
        group_splits[case.group_id].add(case.split)
    contaminated = sorted(group_id for group_id, splits in group_splits.items() if len(splits) > 1)
    if contaminated:
        raise ValueError(f"ProofBench group split contamination: {contaminated}")
    results: list[ProofBenchResult] = []
    for case in cases:
        if case.rights_status != "allowed" or case.privacy_status == "restricted":
            output = EvaluatorOutput(
                passed=False,
                score=0,
                abstained=True,
                reason_codes=("case_not_permitted_for_evaluation",),
            )
        else:
            try:
                output = evaluator(case)
            except Exception:
                output = EvaluatorOutput(
                    passed=False,
                    score=0,
                    abstained=True,
                    reason_codes=("evaluator_error",),
                )
        results.append(
            ProofBenchResult(
                case_id=case.case_id,
                task=case.task,
                subgroup_tags=case.subgroup_tags,
                output=output,
            )
        )
    result_tuple = tuple(results)
    by_task = {
        task.value: _metrics(tuple(result for result in result_tuple if result.task is task))
        for task in sorted({result.task for result in result_tuple}, key=lambda value: value.value)
    }
    tags = sorted({tag for result in result_tuple for tag in result.subgroup_tags})
    by_subgroup = {
        tag: _metrics(tuple(result for result in result_tuple if tag in result.subgroup_tags))
        for tag in tags
    }
    return ProofBenchReport(
        dataset_hash=dataset_hash,
        evaluator_version=evaluator_version,
        results=result_tuple,
        by_task=by_task,
        by_subgroup=by_subgroup,
        overall=_metrics(result_tuple),
    )
