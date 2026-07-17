from __future__ import annotations

import json
from pathlib import Path

from chalktrace.evals.gate_yield import (
    CorpusCandidate,
    evaluate_candidate,
    evaluate_corpus,
)
from chalktrace.sample import sample_sources

ROOT = Path(__file__).resolve().parent.parent.parent
CORPUS = ROOT / "sample_course" / "evaluation" / "candidate-corpus.json"
REPORT = ROOT / "reports" / "release" / "gate-yield.json"

VALID_IDS = frozenset(span.span_id for span in sample_sources())


def _clean_payload() -> dict[str, object]:
    return {
        "schema_version": "learning-object-candidate.v1",
        "title": "Cart on a track",
        "prompt": "A cart moves right at 3 m/s with acceleration 1 m/s^2 right. What happens over 2 s?",
        "choices": ["Speeds up", "Slows down", "Reverses", "Constant"],
        "cited_span_ids": ["src_lecture_03_p4"],
        "motion": {"initial_velocity": 3, "acceleration": 1, "duration": 2},
        "early_hints": ["Compare the two signs.", "Write each sign before predicting."],
    }


def test_clean_candidate_publishes() -> None:
    row = evaluate_candidate(
        CorpusCandidate(candidate_id="c1", seeded_defect="none", payload=_clean_payload()),
        VALID_IDS,
    )
    assert row.publishable
    assert row.decision_code == "published"
    assert row.blocking_check is None


def test_ambiguous_motion_is_blocked_by_adversarial_solve() -> None:
    payload = _clean_payload()
    payload["motion"] = {"initial_velocity": -4, "acceleration": 8, "duration": 1}
    row = evaluate_candidate(
        CorpusCandidate(candidate_id="c2", seeded_defect="answer_ambiguity", payload=payload),
        VALID_IDS,
    )
    assert not row.publishable
    assert row.blocking_check == "adversarial_solve"


def test_leaking_hint_is_blocked() -> None:
    payload = _clean_payload()
    payload["early_hints"] = ["Compare signs.", "Their signs match, so the speed increases."]
    row = evaluate_candidate(
        CorpusCandidate(candidate_id="c3", seeded_defect="hint_leakage", payload=payload),
        VALID_IDS,
    )
    assert not row.publishable
    assert row.blocking_check == "hint_leakage"


def test_missing_motion_fails_closed_as_indeterminate() -> None:
    payload = _clean_payload()
    del payload["motion"]
    row = evaluate_candidate(
        CorpusCandidate(candidate_id="c4", seeded_defect="schema_violation", payload=payload),
        VALID_IDS,
    )
    assert not row.publishable
    assert row.blocking_check == "schema"


def test_unknown_citation_is_blocked() -> None:
    payload = _clean_payload()
    payload["cited_span_ids"] = ["src_wiki_scrape_04"]
    row = evaluate_candidate(
        CorpusCandidate(
            candidate_id="c5", seeded_defect="unknown_source_citation", payload=payload
        ),
        VALID_IDS,
    )
    assert not row.publishable
    assert row.blocking_check == "source_binding"


def test_committed_corpus_has_exact_release_yield() -> None:
    report = evaluate_corpus(CORPUS)
    assert report.total == 50
    assert report.published == 20
    assert report.blocked == 30
    assert report.false_publishes == 0
    assert report.false_blocks == 0
    assert report.classes["none"].published == 20
    for defect in (
        "schema_violation",
        "unknown_source_citation",
        "duplicate_source_citation",
        "answer_ambiguity",
        "hint_leakage",
    ):
        assert report.classes[defect].published == 0


def test_committed_report_matches_recomputation() -> None:
    recomputed = evaluate_corpus(CORPUS).model_dump(mode="json")
    committed = json.loads(REPORT.read_text(encoding="utf-8"))
    assert committed == recomputed
