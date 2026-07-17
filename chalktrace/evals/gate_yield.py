from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Literal

from chalktrace.cegis import create_candidate
from chalktrace.contracts.models import CheckResult, CheckStatus, StrictModel
from chalktrace.sample import AmbiguityVerifier, EarlyHintLeakageVerifier, sample_sources
from chalktrace.verification.gate import bind_check, candidate_hash, publish_candidate

GATE_YIELD_POLICY = "verification.gate-yield.v1"
GATE_YIELD_REQUIRED_CHECKS: frozenset[str] = frozenset(
    {"schema", "source_binding", "adversarial_solve", "hint_leakage"}
)

SeededDefect = Literal[
    "none",
    "schema_violation",
    "unknown_source_citation",
    "duplicate_source_citation",
    "answer_ambiguity",
    "hint_leakage",
]

_PAYLOAD_KEYS = {
    "schema_version",
    "title",
    "prompt",
    "choices",
    "cited_span_ids",
    "motion",
    "early_hints",
}
_MOTION_KEYS = {"initial_velocity", "acceleration", "duration"}


class CorpusCandidate(StrictModel):
    candidate_id: str
    seeded_defect: SeededDefect
    payload: dict[str, Any]


class GateYieldRow(StrictModel):
    candidate_id: str
    seeded_defect: SeededDefect
    publishable: bool
    decision_code: str
    blocking_check: str | None


class GateYieldClassSummary(StrictModel):
    count: int
    published: int
    blocked: int


class GateYieldReport(StrictModel):
    schema_version: str = "gate-yield-report.v1"
    corpus_hash: str
    policy: str
    total: int
    published: int
    blocked: int
    false_publishes: int
    false_blocks: int
    classes: dict[str, GateYieldClassSummary]
    rows: tuple[GateYieldRow, ...]


def load_corpus(path: Path) -> tuple[CorpusCandidate, ...]:
    parsed = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(parsed, list):
        raise ValueError("The evaluation corpus must be a JSON array")
    return tuple(CorpusCandidate.model_validate(entry) for entry in parsed)


def _valid_span_ids() -> frozenset[str]:
    return frozenset(span.span_id for span in sample_sources())


def _schema_check(payload: dict[str, Any]) -> CheckResult:
    choices = payload.get("choices")
    motion = payload.get("motion")
    prompt = payload.get("prompt")
    title = payload.get("title")
    passed = (
        set(payload) == _PAYLOAD_KEYS
        and payload.get("schema_version") == "learning-object-candidate.v1"
        and isinstance(title, str)
        and isinstance(prompt, str)
        and isinstance(choices, list)
        and len(choices) == 4
        and all(isinstance(choice, str) for choice in choices)
        and isinstance(payload.get("cited_span_ids"), list)
        and isinstance(motion, dict)
        and set(motion) == _MOTION_KEYS
        and all(isinstance(motion.get(key), int) for key in _MOTION_KEYS)
        and isinstance(payload.get("early_hints"), list)
    )
    return CheckResult(
        name="schema",
        status=CheckStatus.PASS if passed else CheckStatus.FAIL,
        code="schema_valid" if passed else "schema_invalid",
        summary=(
            "The candidate satisfies the strict corpus item contract."
            if passed
            else "The candidate violates the strict corpus item contract."
        ),
        evidence_refs=("contract:gate-yield-candidate.v1",),
    )


def _source_binding_check(payload: dict[str, Any], valid_ids: frozenset[str]) -> CheckResult:
    cited_raw = payload.get("cited_span_ids")
    cited = [str(entry) for entry in cited_raw] if isinstance(cited_raw, list) else []
    if not cited:
        passed, code = False, "no_citation"
    elif len(cited) != len(set(cited)):
        passed, code = False, "duplicate_citation"
    elif not set(cited) <= valid_ids:
        passed, code = False, "unknown_citation"
    else:
        passed, code = True, "exact_source_binding"
    return CheckResult(
        name="source_binding",
        status=CheckStatus.PASS if passed else CheckStatus.FAIL,
        code=code,
        summary=(
            "Every citation resolves to a supplied course region."
            if passed
            else "A citation is missing, duplicated, or does not resolve to supplied course regions."
        ),
        evidence_refs=tuple(sorted(valid_ids)),
    )


def _adversarial_check(candidate: CorpusCandidate) -> CheckResult:
    motion = candidate.payload.get("motion")
    if not isinstance(motion, dict) or set(motion) != _MOTION_KEYS or not all(
        isinstance(motion.get(key), (int, float)) for key in _MOTION_KEYS
    ):
        return CheckResult(
            name="adversarial_solve",
            status=CheckStatus.INDETERMINATE,
            code="motion_unavailable",
            summary="The executable motion contract is absent, so ambiguity cannot be excluded.",
            evidence_refs=("oracle:constant-acceleration-turnaround.v1",),
        )
    version = create_candidate(candidate_id=candidate.candidate_id, payload=candidate.payload)
    return AmbiguityVerifier()(version).check


def _hint_leakage_check(candidate: CorpusCandidate) -> CheckResult:
    hints = candidate.payload.get("early_hints")
    if not isinstance(hints, list) or not hints:
        return CheckResult(
            name="hint_leakage",
            status=CheckStatus.INDETERMINATE,
            code="hints_unavailable",
            summary="No early-hint copy was supplied, so leakage cannot be excluded.",
            evidence_refs=("verifier:staged-hint-leakage.v1",),
        )
    version = create_candidate(candidate_id=candidate.candidate_id, payload=candidate.payload)
    return EarlyHintLeakageVerifier()(version).check


def evaluate_candidate(candidate: CorpusCandidate, valid_ids: frozenset[str]) -> GateYieldRow:
    exact_hash = candidate_hash(candidate.payload)
    raw_checks = (
        _schema_check(candidate.payload),
        _source_binding_check(candidate.payload, valid_ids),
        _adversarial_check(candidate),
        _hint_leakage_check(candidate),
    )
    checks = tuple(
        bind_check(check, object_hash=exact_hash, verification_policy=GATE_YIELD_POLICY)
        for check in raw_checks
    )
    decision = publish_candidate(
        candidate=candidate.payload,
        claimed_hash=exact_hash,
        checks=checks,
        required_checks=GATE_YIELD_REQUIRED_CHECKS,
        verification_policy=GATE_YIELD_POLICY,
    )
    blocking = next(
        (check.name for check in checks if check.status is not CheckStatus.PASS), None
    )
    return GateYieldRow(
        candidate_id=candidate.candidate_id,
        seeded_defect=candidate.seeded_defect,
        publishable=decision.publishable,
        decision_code=decision.code,
        blocking_check=blocking,
    )


def evaluate_corpus(path: Path) -> GateYieldReport:
    raw = path.read_text(encoding="utf-8")
    corpus = load_corpus(path)
    valid_ids = _valid_span_ids()
    rows = tuple(evaluate_candidate(candidate, valid_ids) for candidate in corpus)
    classes: dict[str, GateYieldClassSummary] = {}
    for defect in sorted({row.seeded_defect for row in rows}):
        subset = [row for row in rows if row.seeded_defect == defect]
        published = sum(1 for row in subset if row.publishable)
        classes[defect] = GateYieldClassSummary(
            count=len(subset), published=published, blocked=len(subset) - published
        )
    published_total = sum(1 for row in rows if row.publishable)
    return GateYieldReport(
        corpus_hash="sha256:" + hashlib.sha256(raw.encode("utf-8")).hexdigest(),
        policy=GATE_YIELD_POLICY,
        total=len(rows),
        published=published_total,
        blocked=len(rows) - published_total,
        false_publishes=sum(
            1 for row in rows if row.seeded_defect != "none" and row.publishable
        ),
        false_blocks=sum(
            1 for row in rows if row.seeded_defect == "none" and not row.publishable
        ),
        classes=classes,
        rows=rows,
    )
