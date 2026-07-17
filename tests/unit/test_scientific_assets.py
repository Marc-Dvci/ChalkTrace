from __future__ import annotations

from scripts.generate_scientific_assets import dataset_svg, qualification_svg


def test_qualification_figure_labels_small_sample_and_interval() -> None:
    svg = qualification_svg(
        {
            "schema_valid_rate": 1,
            "task_accuracy": 0.8,
            "abstention_precision": 0.625,
            "abstention_recall": 1,
            "adversarial_resilience_rate": 1,
            "task_accuracy_interval_95": [0.55, 0.93],
            "case_count": 15,
            "suite_sha256": "sha256:test",
        }
    )
    assert "n=15 synthetic cases" in svg
    assert "Wilson 95% CI" in svg
    assert "provisional" in svg


def test_dataset_figure_keeps_license_gate_visible() -> None:
    svg = dataset_svg(
        {
            "assistments": {"rows": 10, "learner_count": 2},
            "eedi": {"question_rows": 3, "labeled_wrong_options": 4},
            "ednet_kt1": {"file_count": 5, "bytes": 1000},
        }
    )
    assert svg.count("Blocked") == 3
    assert "do not train" in svg
    assert "unknown license" in svg
