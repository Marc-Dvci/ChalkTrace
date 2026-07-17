from __future__ import annotations

import csv
from pathlib import Path

from scripts.audit_education_datasets import (
    audit_assistments,
    audit_ednet,
    audit_eedi,
)


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def test_assistments_audit_is_aggregate_and_detects_duplicate_order(tmp_path: Path) -> None:
    path = tmp_path / "assistments.csv"
    _write_csv(
        path,
        [
            {
                "order_id": "1",
                "user_id": "private-a",
                "skill_id": "10",
                "correct": "1",
                "attempt_count": "1",
                "teacher_id": "private-teacher",
            },
            {
                "order_id": "1",
                "user_id": "private-b",
                "skill_id": "10",
                "correct": "0",
                "attempt_count": "2",
                "teacher_id": "private-teacher",
            },
        ],
    )
    report = audit_assistments(path)
    assert report["rows"] == 2
    assert report["learner_count"] == 2
    assert report["duplicate_order_ids"] == 1
    assert "private-a" not in str(report)


def test_eedi_audit_reports_label_coverage_without_question_text(tmp_path: Path) -> None:
    mapping = tmp_path / "mapping.csv"
    train = tmp_path / "train.csv"
    _write_csv(mapping, [{"MisconceptionId": "4", "MisconceptionName": "Private label"}])
    _write_csv(
        train,
        [
            {
                "QuestionId": "1",
                "ConstructId": "2",
                "SubjectId": "3",
                "CorrectAnswer": "A",
                "QuestionText": "Private question",
                "AnswerAText": "correct",
                "AnswerBText": "wrong",
                "AnswerCText": "wrong",
                "AnswerDText": "wrong",
                "MisconceptionAId": "",
                "MisconceptionBId": "4.0",
                "MisconceptionCId": "",
                "MisconceptionDId": "",
            }
        ],
    )
    report = audit_eedi(train, mapping)
    assert report["wrong_option_count"] == 3
    assert report["labeled_wrong_options"] == 1
    assert report["label_coverage"] == 1 / 3
    assert "Private question" not in str(report)


def test_ednet_audit_uses_deterministic_aggregate_sample(tmp_path: Path) -> None:
    for index in range(3):
        _write_csv(
            tmp_path / f"u{index}.csv",
            [
                {
                    "timestamp": "1",
                    "solving_id": "1",
                    "question_id": "q1",
                    "user_answer": "a",
                    "elapsed_time": "100",
                }
            ],
        )
    report = audit_ednet(tmp_path, sample_files=2)
    assert report["file_count"] == 3
    assert report["sampled_file_count"] == 2
    assert report["sampled_rows"] == 2
    assert report["correctness_derivable"] is False
