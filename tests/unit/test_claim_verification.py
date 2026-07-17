from __future__ import annotations

import hashlib

from chalktrace.contracts.models import CheckStatus, SourceSpan
from chalktrace.sample import sample_demo_payload, sample_sources
from chalktrace.verification.claims import challenge_scope_check, verify_assessment_claim
from chalktrace.verification.gate import candidate_hash, check_evidence_hash


def test_assessment_claim_uses_only_its_exact_cited_spans() -> None:
    claim = sample_demo_payload().assessment_claims[0]
    unrelated = SourceSpan(
        span_id="uncited_exam_schedule",
        document_title="Exam schedule",
        locator="Row 2",
        text="This misconception often recurs on Midterm 2.",
        confidence=1,
        content_hash="sha256:"
        + hashlib.sha256(b"This misconception often recurs on Midterm 2.").hexdigest(),
    )

    checks = verify_assessment_claim(claim, (*sample_sources(), unrelated))

    assert {check.name for check in checks} == {"source_entailment", "assessment_inventory"}
    assert all(check.status is CheckStatus.FAIL for check in checks)
    assert all("uncited_exam_schedule" not in " ".join(check.evidence_refs) for check in checks)
    assert all(check.evidence_hash == check_evidence_hash(check) for check in checks)
    assert all(
        check.candidate_hash == candidate_hash(claim.model_dump(mode="json"))
        for check in checks
    )


def test_unrelated_challenge_reason_escalates_deterministic_scope() -> None:
    frozen_hash = candidate_hash({"claim": "demo"})
    check = challenge_scope_check(
        target_id="claim_exam_frequency",
        reason="I do not like the colors in this interface.",
        frozen_object_hash=frozen_hash,
    )

    assert check.status is CheckStatus.INDETERMINATE
    assert check.code == "reason_needs_human_triage"
    assert check.candidate_hash == frozen_hash
    assert check.evidence_hash == check_evidence_hash(check)
