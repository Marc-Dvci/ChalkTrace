from __future__ import annotations

import hashlib

from chalktrace.contracts.models import AssessmentClaim, CheckResult, CheckStatus, SourceSpan
from chalktrace.verification.gate import bind_check, candidate_hash

CHALLENGE_VERIFICATION_POLICY = "verification.challenge.cited-evidence.v1"

# Every released learning object owns the same deterministic verifiers (source support,
# executable correctness, adversarial solving), so they share one falsifiable vocabulary.
LEARNING_OBJECT_REASON_TERMS: tuple[str, ...] = (
    "answer",
    "alternate",
    "ambigu",
    "assumption",
    "source",
    "cited",
    "evidence",
    "physics",
    "motion",
    "graph",
    "velocity",
    "acceleration",
    "compute",
    "calculation",
    "executable",
    "correct",
)

_REASON_TERMS: dict[str, tuple[str, ...]] = {
    "claim_exam_frequency": (
        "source",
        "cited",
        "evidence",
        "support",
        "exam",
        "midterm",
        "assessment",
        "frequency",
        "frequent",
        "often",
        "recur",
    ),
}


def reason_terms_for(target_id: str) -> tuple[str, ...]:
    """Return the falsifiable vocabulary owned by this target's claim class."""

    if target_id in _REASON_TERMS:
        return _REASON_TERMS[target_id]
    if target_id.startswith("item_"):
        return LEARNING_OBJECT_REASON_TERMS
    return ()


def challenge_scope_check(*, target_id: str, reason: str, frozen_object_hash: str) -> CheckResult:
    """Decide whether the submitted reason names a falsifiable property of the target."""

    normalized = reason.casefold()
    in_scope = any(term in normalized for term in reason_terms_for(target_id))
    raw = CheckResult(
        name="challenge_scope",
        status=CheckStatus.PASS if in_scope else CheckStatus.INDETERMINATE,
        code="falsifiable_reason_identified" if in_scope else "reason_needs_human_triage",
        summary=(
            "The challenge names a bounded property that the deterministic verifiers can test."
            if in_scope
            else "The reason does not identify a supported deterministic check; it was escalated without changing the object."
        ),
        evidence_refs=(f"reason:{candidate_hash(reason.strip())}", f"target:{target_id}"),
    )
    return bind_check(
        raw,
        object_hash=frozen_object_hash,
        verification_policy=CHALLENGE_VERIFICATION_POLICY,
        verifier_id="chalktrace.challenge.scope",
        verifier_version="1.0.0",
    )


def verify_assessment_claim(
    claim: AssessmentClaim,
    sources: tuple[SourceSpan, ...],
) -> tuple[CheckResult, ...]:
    """Verify assessment wording using only the claim's exact cited source spans."""

    frozen_hash = candidate_hash(claim.model_dump(mode="json"))
    source_by_id = {source.span_id: source for source in sources}
    cited = tuple(source_by_id.get(span_id) for span_id in claim.source_span_ids)
    citations_resolve = all(source is not None for source in cited)
    resolved = tuple(source for source in cited if source is not None)
    hashes_match = citations_resolve and all(
        source.content_hash
        == "sha256:" + hashlib.sha256(source.text.encode("utf-8")).hexdigest()
        for source in resolved
    )
    cited_text = " ".join(source.text.casefold() for source in resolved)
    assessment_named = any(term in cited_text for term in ("midterm 2", "exam", "assessment"))
    recurrence_named = any(
        term in cited_text for term in ("frequency", "frequent", "often", "recur", "recurring")
    )
    evidence_refs = (
        *(f"source:{source.span_id}#{source.content_hash}" for source in resolved),
        f"claim:{frozen_hash}",
    )

    raw_checks = (
        CheckResult(
            name="source_entailment",
            status=(
                CheckStatus.PASS
                if hashes_match and assessment_named and recurrence_named
                else CheckStatus.FAIL
            ),
            code=(
                "cited_span_entails_assessment_frequency"
                if hashes_match and assessment_named and recurrence_named
                else "cited_span_does_not_entail_assessment_frequency"
            ),
            summary=(
                "The exact cited spans state both the assessment identity and recurrence claim."
                if hashes_match and assessment_named and recurrence_named
                else "The exact cited spans do not state both the assessment identity and recurrence claim."
            ),
            evidence_refs=evidence_refs,
        ),
        CheckResult(
            name="assessment_inventory",
            status=CheckStatus.PASS if hashes_match and assessment_named else CheckStatus.FAIL,
            code=(
                "assessment_identity_found_in_citations"
                if hashes_match and assessment_named
                else "assessment_identity_absent_from_citations"
            ),
            summary=(
                "The exact cited spans identify the named assessment."
                if hashes_match and assessment_named
                else "The exact cited spans do not identify the named assessment."
            ),
            evidence_refs=evidence_refs,
        ),
    )
    return tuple(
        bind_check(
            check,
            object_hash=frozen_hash,
            verification_policy=CHALLENGE_VERIFICATION_POLICY,
            verifier_id=f"chalktrace.challenge.{check.name}",
            verifier_version="1.0.0",
        )
        for check in raw_checks
    )
