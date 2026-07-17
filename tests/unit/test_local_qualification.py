from __future__ import annotations

import json

from chalktrace.evals import (
    LocalQualificationCase,
    LocalQualificationOutput,
    QualificationLabel,
    QualificationObservation,
    aggregate_local_qualification,
)
from chalktrace.models import ModelProvider, ModelRouteDecision, PrivacyMode


def route() -> ModelRouteDecision:
    return ModelRouteDecision(
        selected_model_id="local/test",
        provider=ModelProvider.OPENAI_COMPATIBLE_LOCAL,
        provider_model="test.gguf",
        endpoint="http://127.0.0.1:5000/v1",
        privacy_mode=PrivacyMode.LOCAL_ONLY,
        reason_codes=("local_privacy_boundary",),
        eliminated=(),
        capability_snapshot=frozenset(),
    )


def test_aggregate_qualification_passes_only_bounded_thresholds() -> None:
    labels = (
        QualificationLabel.SUPPORTED,
        QualificationLabel.CONTRADICTED,
        QualificationLabel.ABSTAIN,
        QualificationLabel.ABSTAIN,
    )
    cases = tuple(
        LocalQualificationCase(
            case_id=f"case_{index}",
            category="adversarial" if index == 3 else "test",
            evidence_and_claim="private test fixture",
            expected_label=label,
            adversarial=index == 3,
        )
        for index, label in enumerate(labels)
    )
    observations = tuple(
        QualificationObservation(
            case_id=case.case_id,
            category=case.category,
            expected_label=case.expected_label,
            adversarial=case.adversarial,
            latency_ms=100,
            output=LocalQualificationOutput(label=case.expected_label, confidence=0.9),
        )
        for case in cases
    )
    report = aggregate_local_qualification(
        audited_at="2026-07-14T12:00:00Z",
        route=route(),
        cases=cases,
        observations=observations,
    )
    assert report.smoke_gate_passed is True
    assert report.task_accuracy == 1.0
    assert report.abstention_precision == 1.0
    assert report.abstention_recall == 1.0
    assert report.category_accuracy == {"adversarial": 1.0, "test": 1.0}
    assert report.confusion_matrix["abstain"]["abstain"] == 2
    assert report.decision == "passes_bounded_smoke_gate_remains_provisional"
    assert "private test fixture" not in json.dumps(report.model_dump(mode="json"))


def test_invalid_output_counts_as_failure_and_forces_fail_closed_decision() -> None:
    case = LocalQualificationCase(
        case_id="case_1",
        category="test",
        evidence_and_claim="fixture",
        expected_label=QualificationLabel.ABSTAIN,
        adversarial=True,
    )
    observation = QualificationObservation(
        case_id=case.case_id,
        category=case.category,
        expected_label=case.expected_label,
        adversarial=True,
        latency_ms=12_000,
        error_code="safe_structured_output_rejected",
    )
    report = aggregate_local_qualification(
        audited_at="2026-07-14T12:00:00Z",
        route=route(),
        cases=(case,),
        observations=(observation,),
    )
    assert report.smoke_gate_passed is False
    assert report.schema_valid_rate == 0
    assert report.task_accuracy == 0
    assert report.error_code_counts == {"safe_structured_output_rejected": 1}
