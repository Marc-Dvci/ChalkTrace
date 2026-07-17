from __future__ import annotations

import argparse
import csv
import hashlib
import heapq
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_ROOT = ROOT / "datasets" / "data"
DEFAULT_OUTPUT = ROOT / "reports" / "release" / "education-dataset-audit.json"
EEDI_ANSWERS = ("A", "B", "C", "D")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            digest.update(block)
    return "sha256:" + digest.hexdigest()


def _require_columns(reader: csv.DictReader[str], required: set[str], *, name: str) -> None:
    observed = set(reader.fieldnames or ())
    missing = sorted(required - observed)
    if missing:
        raise ValueError(f"{name} is missing required columns: {', '.join(missing)}")


def audit_assistments(path: Path) -> dict[str, Any]:
    required = {"order_id", "user_id", "skill_id", "correct", "attempt_count"}
    rows = 0
    correct = 0
    invalid_labels = 0
    missing_skill = 0
    order_ids: set[str] = set()
    duplicate_order_ids = 0
    users: set[str] = set()
    skills: set[str] = set()
    with path.open(encoding="utf-8-sig", newline="", errors="replace") as stream:
        reader = csv.DictReader(stream)
        _require_columns(reader, required, name="ASSISTments")
        fieldnames = tuple(reader.fieldnames or ())
        for row in reader:
            rows += 1
            label = row.get("correct", "")
            if label == "1":
                correct += 1
            elif label != "0":
                invalid_labels += 1
            order_id = row.get("order_id", "")
            if order_id in order_ids:
                duplicate_order_ids += 1
            else:
                order_ids.add(order_id)
            user_id = row.get("user_id", "")
            if user_id:
                users.add(user_id)
            skill_id = row.get("skill_id", "")
            if skill_id:
                skills.add(skill_id)
            else:
                missing_skill += 1
    return {
        "present": True,
        "sha256": file_sha256(path),
        "bytes": path.stat().st_size,
        "rows": rows,
        "learner_count": len(users),
        "skill_count": len(skills),
        "correct_rate": correct / rows if rows else None,
        "invalid_binary_labels": invalid_labels,
        "missing_skill_rows": missing_skill,
        "duplicate_order_ids": duplicate_order_ids,
        "contains_pseudonymous_learner_events": True,
        "quasi_identifier_columns": sorted(
            set(fieldnames)
            & {"user_id", "teacher_id", "school_id", "student_class_id", "answer_text"}
        ),
        "required_split_unit": "user_id",
    }


def _eedi_id(value: str | None) -> int | None:
    if not value:
        return None
    try:
        return int(float(value))
    except ValueError:
        return None


def audit_eedi(train_path: Path, mapping_path: Path) -> dict[str, Any]:
    with mapping_path.open(encoding="utf-8-sig", newline="", errors="replace") as stream:
        mapping_reader = csv.DictReader(stream)
        _require_columns(
            mapping_reader,
            {"MisconceptionId", "MisconceptionName"},
            name="Eedi misconception mapping",
        )
        mapping_ids = {
            parsed
            for row in mapping_reader
            if (parsed := _eedi_id(row.get("MisconceptionId"))) is not None
        }

    rows = 0
    invalid_correct_answers = 0
    labeled_wrong_options = 0
    unlabeled_wrong_options = 0
    correct_option_misconception_labels = 0
    unmapped_misconception_labels = 0
    question_hashes: set[str] = set()
    duplicate_question_content = 0
    subjects: set[str] = set()
    constructs: set[str] = set()
    with train_path.open(encoding="utf-8-sig", newline="", errors="replace") as stream:
        reader = csv.DictReader(stream)
        _require_columns(
            reader,
            {
                "QuestionId",
                "ConstructId",
                "SubjectId",
                "CorrectAnswer",
                "QuestionText",
                "AnswerAText",
                "AnswerBText",
                "AnswerCText",
                "AnswerDText",
                "MisconceptionAId",
                "MisconceptionBId",
                "MisconceptionCId",
                "MisconceptionDId",
            },
            name="Eedi train",
        )
        for row in reader:
            rows += 1
            correct_answer = row.get("CorrectAnswer", "").upper()
            if correct_answer not in EEDI_ANSWERS:
                invalid_correct_answers += 1
            subjects.add(row.get("SubjectId", ""))
            constructs.add(row.get("ConstructId", ""))
            content = "\x1f".join(
                row.get(column, "").strip()
                for column in (
                    "QuestionText",
                    "AnswerAText",
                    "AnswerBText",
                    "AnswerCText",
                    "AnswerDText",
                )
            )
            content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
            if content_hash in question_hashes:
                duplicate_question_content += 1
            else:
                question_hashes.add(content_hash)
            for answer in EEDI_ANSWERS:
                misconception_id = _eedi_id(row.get(f"Misconception{answer}Id"))
                if answer == correct_answer:
                    correct_option_misconception_labels += int(misconception_id is not None)
                    continue
                if misconception_id is None:
                    unlabeled_wrong_options += 1
                else:
                    labeled_wrong_options += 1
                    unmapped_misconception_labels += int(misconception_id not in mapping_ids)
    wrong_options = labeled_wrong_options + unlabeled_wrong_options
    return {
        "present": True,
        "train_sha256": file_sha256(train_path),
        "mapping_sha256": file_sha256(mapping_path),
        "bytes": train_path.stat().st_size + mapping_path.stat().st_size,
        "question_rows": rows,
        "subject_count": len(subjects - {""}),
        "construct_count": len(constructs - {""}),
        "mapping_label_count": len(mapping_ids),
        "wrong_option_count": wrong_options,
        "labeled_wrong_options": labeled_wrong_options,
        "label_coverage": labeled_wrong_options / wrong_options if wrong_options else None,
        "unlabeled_wrong_options": unlabeled_wrong_options,
        "unmapped_misconception_labels": unmapped_misconception_labels,
        "correct_option_misconception_labels": correct_option_misconception_labels,
        "invalid_correct_answers": invalid_correct_answers,
        "duplicate_question_content": duplicate_question_content,
        "required_split_unit": "normalized_question_content_hash",
    }


def audit_ednet(path: Path, *, sample_files: int) -> dict[str, Any]:
    sample_heap: list[tuple[int, str]] = []
    file_count = 0
    total_bytes = 0
    manifest_sum = 0
    manifest_modulus = 1 << 256
    with os.scandir(path) as entries:
        for entry in entries:
            if not entry.is_file() or not entry.name.lower().endswith(".csv"):
                continue
            stat = entry.stat()
            file_count += 1
            total_bytes += stat.st_size
            manifest_entry = hashlib.sha256(
                entry.name.encode("utf-8")
                + b"\0"
                + str(stat.st_size).encode("ascii")
            ).digest()
            manifest_sum = (manifest_sum + int.from_bytes(manifest_entry, "big")) % manifest_modulus
            rank = int.from_bytes(hashlib.sha256(entry.name.encode("utf-8")).digest()[:8], "big")
            candidate = (-rank, entry.path)
            if len(sample_heap) < sample_files:
                heapq.heappush(sample_heap, candidate)
            elif rank < -sample_heap[0][0]:
                heapq.heapreplace(sample_heap, candidate)

    required = {"timestamp", "solving_id", "question_id", "user_answer", "elapsed_time"}
    sampled_rows = 0
    schema_failures = 0
    invalid_answers = 0
    negative_elapsed_time = 0
    for _, sample_path in sorted(sample_heap, key=lambda item: item[1]):
        with Path(sample_path).open(encoding="utf-8-sig", newline="", errors="replace") as stream:
            reader = csv.DictReader(stream)
            if not required.issubset(set(reader.fieldnames or ())):
                schema_failures += 1
                continue
            for row in reader:
                sampled_rows += 1
                invalid_answers += int(row.get("user_answer", "").lower() not in {"a", "b", "c", "d"})
                try:
                    negative_elapsed_time += int(int(row.get("elapsed_time", "0")) < 0)
                except ValueError:
                    negative_elapsed_time += 1
    return {
        "present": True,
        "order_independent_manifest_checksum": f"sha256-sum:{manifest_sum:064x}",
        "file_count": file_count,
        "bytes": total_bytes,
        "sample_method": "lowest SHA-256 filename ranks",
        "sampled_file_count": len(sample_heap),
        "sampled_rows": sampled_rows,
        "sample_schema_failures": schema_failures,
        "sample_invalid_answers": invalid_answers,
        "sample_negative_or_invalid_elapsed_time": negative_elapsed_time,
        "correctness_derivable": False,
        "blocker": "contents/question metadata is absent; answers cannot be scored",
        "required_split_unit": "per-user filename",
    }


def audit_all(data_root: Path, *, ednet_sample_files: int) -> dict[str, Any]:
    assistments_path = data_root / "assistments" / "ASSISTments_skill_builder_data.csv"
    eedi_train = data_root / "eedi" / "train.csv"
    eedi_mapping = data_root / "eedi" / "misconception_mapping.csv"
    ednet_path = data_root / "ednet" / "KT1"
    missing = [
        str(path.relative_to(data_root))
        for path in (assistments_path, eedi_train, eedi_mapping, ednet_path)
        if not path.exists()
    ]
    if missing:
        raise FileNotFoundError("Missing expected dataset paths: " + ", ".join(missing))
    return {
        "schema_version": "education-dataset-audit.v1",
        "audited_at": datetime.now(timezone.utc).isoformat(),
        "scope": "aggregate-only local audit; raw learner or question records are never emitted",
        "release_data_policy": "raw datasets excluded from Git and container contexts",
        "license_gate": {
            "status": "blocked_pending_authoritative_terms_and_provenance",
            "training_or_submission_authorized": False,
            "reason": "all three downloaded Kaggle mirrors report an unknown license",
        },
        "assistments": audit_assistments(assistments_path),
        "eedi": audit_eedi(eedi_train, eedi_mapping),
        "ednet_kt1": audit_ednet(ednet_path, sample_files=ednet_sample_files),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Emit aggregate-only quality evidence for local education datasets."
    )
    parser.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--ednet-sample-files", type=int, default=256)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.ednet_sample_files <= 0:
        raise ValueError("--ednet-sample-files must be positive")
    report = audit_all(args.data_root.resolve(), ednet_sample_files=args.ednet_sample_files)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
