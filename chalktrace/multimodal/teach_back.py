from __future__ import annotations

import re
from enum import Enum

from pydantic import Field, model_validator

from chalktrace.contracts.models import SourceSpan, StrictModel
from chalktrace.retrieval import RetrievalInput, fuse_evidence

_CLAUSE_BOUNDARY = re.compile(r"(?<=[.!?;])\s+|\s+(?:but|therefore|because)\s+", re.IGNORECASE)
_TOKEN = re.compile(r"[\w]+(?:[-'][\w]+)?", re.UNICODE)
_NEGATED_ASSERTION = re.compile(
    r"\b(?:does|do|is|are)\s+not\s+(?:always\s+|necessarily\s+)?"
    r"(?:mean|means|imply|implies|cause|causes)?[^.!?;]{0,32}\bslow\w*\b|"
    r"\b(?:doesn't|doesnt|isn't|isnt|never|not)\s+(?:always\s+|necessarily\s+)?"
    r"(?:mean|means|imply|implies|cause|causes)?[^.!?;]{0,32}\bslow\w*\b",
    re.IGNORECASE,
)
_EXPLICIT_CORRECTION = re.compile(
    r"\b(?:false|incorrect|wrong|a misconception|a myth)\s+(?:that|to say)\b|"
    r"\b(?:claim|statement|idea|assumption|belief)\b[^.!?;]{0,100}"
    r"\b(?:is|was)\s+(?:false|incorrect|wrong|a misconception|a myth)\b",
    re.IGNORECASE,
)
_CONDITIONAL_ASSERTION = re.compile(
    r"\b(?:can|may|might|sometimes)\b[^.!?;]{0,48}\bslow\w*\b|"
    r"\bslow\w*\b[^.!?;]{0,32}\b(?:when|if)\b",
    re.IGNORECASE,
)


class MediaKind(str, Enum):
    TEXT = "text"
    VOICE = "voice"
    IMAGE = "image"
    DRAWING = "drawing"
    CODE = "code"


class ClaimStatus(str, Enum):
    SUPPORTED = "supported"
    MISCONCEPTION = "misconception"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class ProcessorEvidence(StrictModel):
    processor_id: str
    processor_version: str
    local: bool
    confidence: float = Field(ge=0, le=1)
    artifact_sha256: str | None = Field(default=None, pattern=r"^(sha256:)?[a-f0-9]{64}$")
    qualification: str = "baseline"


class MisconceptionRule(StrictModel):
    misconception_id: str
    required_terms: frozenset[str]
    socratic_question: str = Field(min_length=8, max_length=400)

    @model_validator(mode="after")
    def normalized_terms(self) -> MisconceptionRule:
        if not self.required_terms or any(term != term.casefold() for term in self.required_terms):
            raise ValueError("Misconception terms must be non-empty and case-folded")
        return self


class TeachBackInput(StrictModel):
    submission_id: str
    media_kind: MediaKind
    derived_text: str = Field(min_length=2, max_length=8000)
    derived_at: str
    processor: ProcessorEvidence
    raw_media_received: bool = False
    save_raw_with_consent: bool = False

    @model_validator(mode="after")
    def raw_retention_requires_media(self) -> TeachBackInput:
        if self.save_raw_with_consent and not self.raw_media_received:
            raise ValueError("Raw media cannot be saved when none was received")
        return self


class ClaimAssessment(StrictModel):
    claim_id: str
    text: str
    status: ClaimStatus
    source_span_ids: tuple[str, ...]
    source_locators: tuple[str, ...]
    evidence_coverage: float = Field(ge=0, le=1)
    misconception_id: str | None = None
    reason_codes: tuple[str, ...]


class TeachBackResult(StrictModel):
    schema_version: str = "teach-back.v1"
    submission_id: str
    media_kind: MediaKind
    processed_locally: bool
    raw_retention: str
    processor: ProcessorEvidence
    claims: tuple[ClaimAssessment, ...]
    diagnostic_question: str
    abstain: bool
    forbidden_inferences: tuple[str, ...] = (
        "emotion",
        "attention",
        "character",
        "disability",
    )


def _terms(value: str) -> frozenset[str]:
    return frozenset(token.casefold() for token in _TOKEN.findall(value))


def _atomic_claims(value: str) -> tuple[str, ...]:
    claims = tuple(part.strip(" \t\r\n.;") for part in _CLAUSE_BOUNDARY.split(value))
    return tuple(claim for claim in claims if claim)


def _matches_misconception_rule(claim: str, rule: MisconceptionRule) -> bool:
    if not rule.required_terms.issubset(_terms(claim)):
        return False
    if _NEGATED_ASSERTION.search(claim) or _EXPLICIT_CORRECTION.search(claim):
        return False
    return not (
        _CONDITIONAL_ASSERTION.search(claim)
        and not re.search(r"\b(?:always|necessarily)\b", claim, re.IGNORECASE)
    )


def analyze_teach_back(
    submission: TeachBackInput,
    *,
    sources: tuple[SourceSpan, ...],
    misconception_rules: tuple[MisconceptionRule, ...] = (),
) -> TeachBackResult:
    if not sources:
        raise ValueError("Teach-back analysis requires course evidence")
    assessments: list[ClaimAssessment] = []
    selected_rule: MisconceptionRule | None = None
    for index, claim in enumerate(_atomic_claims(submission.derived_text), start=1):
        rule = next(
            (candidate for candidate in misconception_rules if _matches_misconception_rule(claim, candidate)),
            None,
        )
        fusion = fuse_evidence(
            RetrievalInput(
                query=claim,
                sources=sources,
                minimum_coverage=0.45,
                max_evidence=2,
            )
        )
        if rule is not None:
            status = ClaimStatus.MISCONCEPTION
            reason_codes: tuple[str, ...] = ("matched_inspectable_misconception_rule",)
            selected_rule = selected_rule or rule
        elif fusion.abstain:
            status = ClaimStatus.INSUFFICIENT_EVIDENCE
            reason_codes = fusion.reason_codes
        else:
            status = ClaimStatus.SUPPORTED
            reason_codes = ("course_evidence_aligned",)
        assessments.append(
            ClaimAssessment(
                claim_id=f"{submission.submission_id}_claim_{index}",
                text=claim,
                status=status,
                source_span_ids=tuple(item.source_span_id for item in fusion.selected),
                source_locators=tuple(item.locator for item in fusion.selected),
                evidence_coverage=fusion.query_term_coverage,
                misconception_id=rule.misconception_id if rule else None,
                reason_codes=reason_codes,
            )
        )
    if not assessments:
        raise ValueError("Teach-back produced no inspectable claims")
    unsupported = next(
        (claim for claim in assessments if claim.status is ClaimStatus.INSUFFICIENT_EVIDENCE),
        None,
    )
    if selected_rule:
        diagnostic_question = selected_rule.socratic_question
    elif unsupported:
        diagnostic_question = (
            "Which exact course source or worked example supports this part of your explanation?"
        )
    else:
        diagnostic_question = (
            "What would change in your explanation if the velocity and acceleration pointed in opposite directions?"
        )
    if submission.save_raw_with_consent:
        raw_retention = "saved_by_explicit_consent"
    elif submission.raw_media_received:
        raw_retention = "ephemeral_deleted_after_derivation"
    else:
        raw_retention = "raw_media_not_received"
    return TeachBackResult(
        submission_id=submission.submission_id,
        media_kind=submission.media_kind,
        processed_locally=submission.processor.local,
        raw_retention=raw_retention,
        processor=submission.processor,
        claims=tuple(assessments),
        diagnostic_question=diagnostic_question,
        abstain=any(claim.status is ClaimStatus.INSUFFICIENT_EVIDENCE for claim in assessments),
    )
