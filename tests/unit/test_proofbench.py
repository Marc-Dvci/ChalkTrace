from __future__ import annotations

from chalktrace.evals import ProofBenchCase, TaskCategory, run_proofbench
from chalktrace.evals.proofbench import EvaluatorOutput

DATASET_HASH = "sha256:" + "a" * 64


def case(identifier: str, *, group: str | None = None, split: str = "test") -> ProofBenchCase:
    return ProofBenchCase.model_validate(
        {
            "case_id": identifier,
            "task": TaskCategory.RETRIEVAL,
            "group_id": group or identifier,
            "split": split,
            "input_hash": "sha256:" + "b" * 64,
            "expected_behavior": "Select the supported source or abstain.",
            "rights_status": "allowed",
            "privacy_status": "synthetic",
            "subgroup_tags": ["scanned-document"],
        }
    )


def test_report_keeps_quality_calibration_abstention_latency_and_cost_separate() -> None:
    report = run_proofbench(
        (case("a"), case("b")),
        lambda item: EvaluatorOutput(
            passed=item.case_id == "a",
            score=1 if item.case_id == "a" else 0,
            confidence=0.8,
            latency_ms=10,
            cost_usd=0.01,
        ),
        dataset_hash=DATASET_HASH,
        evaluator_version="retriever.v1",
    )
    assert report.overall.pass_rate == 0.5
    assert report.overall.brier_score is not None
    assert report.overall.expected_calibration_error is not None
    assert report.overall.total_cost_usd == 0.02
    assert report.opaque_composite_score is None
    assert report.by_subgroup["scanned-document"].count == 2


def test_restricted_case_abstains_without_calling_evaluator() -> None:
    restricted = case("restricted").model_copy(update={"privacy_status": "restricted"})
    called = False

    def evaluator(_: ProofBenchCase) -> EvaluatorOutput:
        nonlocal called
        called = True
        return EvaluatorOutput(passed=True, score=1)

    report = run_proofbench(
        (restricted,),
        evaluator,
        dataset_hash=DATASET_HASH,
        evaluator_version="v1",
    )
    assert called is False
    assert report.overall.abstention_rate == 1


def test_group_split_contamination_is_rejected() -> None:
    try:
        run_proofbench(
            (case("train", group="same", split="train"), case("test", group="same")),
            lambda _: EvaluatorOutput(passed=True, score=1),
            dataset_hash=DATASET_HASH,
            evaluator_version="v1",
        )
    except ValueError as exc:
        assert "contamination" in str(exc)
    else:
        raise AssertionError("Related cases must not leak across splits")
