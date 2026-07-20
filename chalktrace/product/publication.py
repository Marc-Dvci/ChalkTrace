from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from chalktrace.contracts.models import (
    CheckResult,
    CheckStatus,
    ProofCard,
    SourceBinding,
    SourceSpan,
)
from chalktrace.product.contracts import CourseLessonCandidate, PrivateLessonAnswer
from chalktrace.verification.gate import (
    PublicationDecision,
    bind_check,
    candidate_hash,
    publish_candidate,
)
from chalktrace.verification.proof import sign_proof_card, verify_trusted_proof_card

COURSE_PUBLICATION_POLICY = "verification.course-publication.v1"
COURSE_REQUIRED_CHECKS = frozenset(
    {
        "schema",
        "source_support",
        "executable_correctness",
        "adversarial_solve",
        "hint_leakage",
        "accessibility",
        "sandbox",
        "educator_review",
    }
)


def _result(
    name: str,
    passed: bool | None,
    pass_code: str,
    fail_code: str,
    pass_summary: str,
    fail_summary: str,
    evidence_refs: tuple[str, ...],
) -> CheckResult:
    if passed is None:
        status = CheckStatus.INDETERMINATE
        code = fail_code
        summary = fail_summary
    else:
        status = CheckStatus.PASS if passed else CheckStatus.FAIL
        code = pass_code if passed else fail_code
        summary = pass_summary if passed else fail_summary
    return CheckResult(
        name=name,
        status=status,
        code=code,
        summary=summary,
        evidence_refs=evidence_refs,
    )


def _source_hash(source: SourceSpan) -> str:
    return "sha256:" + hashlib.sha256(source.text.encode("utf-8")).hexdigest()


def _normalized(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def _repository_ref(root: Path, relative: str) -> str:
    content = (root / relative).read_bytes()
    return f"repo:{relative}#sha256:{hashlib.sha256(content).hexdigest()}"


def course_checks(
    candidate: CourseLessonCandidate,
    private_answer: PrivateLessonAnswer,
    sources: tuple[SourceSpan, ...],
    *,
    root: Path,
    educator_approved: bool = False,
) -> tuple[CheckResult, ...]:
    exact_hash = candidate_hash(candidate.model_dump(mode="json"))
    source_by_id = {source.span_id: source for source in sources}
    bindings_resolve = all(
        binding.span_id in source_by_id
        and binding.content_hash == source_by_id[binding.span_id].content_hash
        and source_by_id[binding.span_id].content_hash == _source_hash(source_by_id[binding.span_id])
        for binding in candidate.source_bindings
    )
    quotes_resolve = all(
        quote.span_id in source_by_id and quote.quote in source_by_id[quote.span_id].text
        for quote in candidate.evidence_quotes
    )
    choice_by_id = {choice.choice_id: choice for choice in candidate.choices}
    correct = choice_by_id.get(private_answer.correct_choice_id)
    normalized_choices = [_normalized(choice.text) for choice in candidate.choices]
    one_private_answer = correct is not None and len(choice_by_id) == len(candidate.choices)
    answer_supported = bool(
        correct
        and any(
            _normalized(quote.quote) in _normalized(correct.text)
            or _normalized(correct.text) in _normalized(quote.quote)
            for quote in candidate.evidence_quotes
        )
    )
    early_hints = " ".join(
        (candidate.orient_hint, candidate.principle_hint, candidate.next_step_hint)
    )
    normalized_answer = _normalized(correct.text) if correct else ""
    normalized_hints = _normalized(early_hints)
    answer_words = normalized_answer.split()
    answer_ngrams = {
        " ".join(answer_words[index : index + 6])
        for index in range(max(0, len(answer_words) - 5))
    }
    no_hint_leak = bool(
        correct
        and normalized_answer not in normalized_hints
        and not any(ngram and ngram in normalized_hints for ngram in answer_ngrams)
    )
    app_source = (root / "apps/web/src/App.tsx").read_text(encoding="utf-8")
    styles = (root / "apps/web/src/styles.css").read_text(encoding="utf-8")
    index = (root / "apps/web/index.html").read_text(encoding="utf-8")
    api_source = (root / "chalktrace/api/app.py").read_text(encoding="utf-8")
    worker = (root / "apps/web/public/sw.js").read_text(encoding="utf-8")
    accessibility_ready = (
        'role="dialog"' in app_source
        and 'aria-live="polite"' in app_source
        and 'class="skip-link"' in index
        and "prefers-reduced-motion: reduce" in styles
        and ":focus-visible" in styles
    )
    sandbox_ready = (
        "Content-Security-Policy" in api_source
        and "connect-src 'self'" in api_source
        and "dangerouslySetInnerHTML" not in app_source
        and "SAFE_PUBLIC_API" in worker
    )
    raw = (
        _result(
            "schema",
            True,
            "course_schema_valid",
            "course_schema_invalid",
            "The exact public lesson satisfies the strict course-publication contract.",
            "The public lesson does not satisfy the course-publication contract.",
            (f"candidate:{exact_hash}",),
        ),
        _result(
            "source_support",
            bindings_resolve and quotes_resolve,
            "exact_quotes_resolve",
            "source_support_missing",
            "Every evidence quote resolves exactly inside a content-addressed course region.",
            "A source binding, content hash, or exact evidence quote does not resolve.",
            tuple(f"source:{source.span_id}#{source.content_hash}" for source in sources),
        ),
        _result(
            "executable_correctness",
            one_private_answer and candidate.artifact_type == "evidence-choice.v1",
            "private_grader_contract_valid",
            "private_grader_contract_invalid",
            "The private grader resolves one choice without exposing its key in the public object.",
            "The private grader cannot resolve exactly one supplied choice.",
            ("contract:evidence-choice.v1",),
        ),
        _result(
            "adversarial_solve",
            one_private_answer
            and len(set(normalized_choices)) == len(normalized_choices)
            and all(normalized_choices)
            and answer_supported,
            "single_supported_answer",
            "ambiguous_or_unsupported_answer",
            "The private accepted answer is unique and directly supported by an exact evidence quote.",
            "Choices are duplicated or the private answer lacks direct exact-quote support.",
            ("verifier:evidence-choice-adversarial.v1",),
        ),
        _result(
            "hint_leakage",
            no_hint_leak,
            "early_hints_protect_answer",
            "early_hint_answer_overlap",
            "The three early hints avoid the private answer and its six-word phrases.",
            "An early hint repeats the private answer or a long answer phrase.",
            ("verifier:course-hint-leakage.v1",),
        ),
        _result(
            "accessibility",
            accessibility_ready,
            "delivery_accessibility_contract_present",
            "delivery_accessibility_contract_missing",
            "The delivery UI carries the keyboard, status, focus, and reduced-motion contract.",
            "A required delivery accessibility contract is absent.",
            (
                _repository_ref(root, "apps/web/src/App.tsx"),
                _repository_ref(root, "apps/web/src/styles.css"),
            ),
        ),
        _result(
            "sandbox",
            sandbox_ready,
            "constrained_delivery_runtime",
            "delivery_runtime_boundary_failed",
            "The same-origin CSP and explicit public cache boundary constrain lesson delivery.",
            "The delivery runtime does not satisfy its CSP or cache boundary.",
            (
                _repository_ref(root, "chalktrace/api/app.py"),
                _repository_ref(root, "apps/web/public/sw.js"),
            ),
        ),
        _result(
            "educator_review",
            True if educator_approved else None,
            "educator_answer_and_sources_confirmed",
            "educator_review_required",
            "An authorized educator independently selected the private answer and approved the source-bound lesson.",
            "An authorized educator must independently solve and review this draft before publication.",
            ("workflow:educator-review.v1",),
        ),
    )
    return tuple(
        bind_check(
            check,
            object_hash=exact_hash,
            verification_policy=COURSE_PUBLICATION_POLICY,
            verifier_id=f"chalktrace.course.{check.name}",
            verifier_version="1.0.0",
        )
        for check in raw
    )


def publishable_decision(
    candidate: CourseLessonCandidate, checks: tuple[CheckResult, ...]
) -> PublicationDecision:
    candidate_json = candidate.model_dump(mode="json")
    return publish_candidate(
        candidate=candidate_json,
        claimed_hash=candidate_hash(candidate_json),
        checks=checks,
        required_checks=COURSE_REQUIRED_CHECKS,
        verification_policy=COURSE_PUBLICATION_POLICY,
    )


def create_course_proof(
    *,
    candidate: CourseLessonCandidate,
    checks: tuple[CheckResult, ...],
    sources: tuple[SourceSpan, ...],
    private_key: Ed25519PrivateKey,
    key_id: str,
    model_id: str | None,
    provider_response_id: str | None,
) -> ProofCard:
    decision = publishable_decision(candidate, checks)
    if not decision.publishable:
        raise ValueError(f"Publication gate rejected the candidate: {decision.code}")
    source_by_id = {source.span_id: source for source in sources}
    bindings = tuple(
        SourceBinding(span_id=binding.span_id, content_hash=source_by_id[binding.span_id].content_hash)
        for binding in candidate.source_bindings
    )
    unsigned = ProofCard(
        proof_id=f"proof_{candidate.lesson_id}",
        object_hash=decision.object_hash,
        object_type="course-learning-object",
        source_span_ids=tuple(binding.span_id for binding in bindings),
        source_bindings=bindings,
        claim_ids=(),
        verification_policy=COURSE_PUBLICATION_POLICY,
        checks=checks,
        model_ids=(model_id,) if model_id else (),
        prompt_hashes=(),
        model_lineage_status="provider_verified" if provider_response_id else "declared_fixture",
        provider_response_ids=(provider_response_id,) if provider_response_id else (),
        created_at=datetime.now(timezone.utc),
    )
    return sign_proof_card(unsigned, private_key, key_id)


def verify_course_proof(
    *,
    card: ProofCard,
    candidate: CourseLessonCandidate,
    trusted_public_key: str,
) -> bool:
    if not verify_trusted_proof_card(card, {card.attestation.key_id: trusted_public_key} if card.attestation else {}):
        return False
    if card.object_hash != candidate_hash(candidate.model_dump(mode="json")):
        return False
    return bool(publishable_decision(candidate, card.checks).publishable)
