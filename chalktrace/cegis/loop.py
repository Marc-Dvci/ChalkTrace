from __future__ import annotations

from collections.abc import Callable
from typing import Any, Protocol

from pydantic import Field, model_validator

from chalktrace.contracts.models import CheckResult, CheckStatus, StrictModel
from chalktrace.verification.gate import (
    DEFAULT_VERIFICATION_POLICY,
    REQUIRED_CHECKS,
    bind_check,
    candidate_hash,
    publish_candidate,
)


class CandidateVersion(StrictModel):
    candidate_id: str
    version: int = Field(ge=1)
    payload: dict[str, Any]
    object_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    parent_hash: str | None = Field(default=None, pattern=r"^sha256:[a-f0-9]{64}$")
    addressed_counterexample_ids: tuple[str, ...] = ()

    @model_validator(mode="after")
    def hash_binds_payload(self) -> CandidateVersion:
        if candidate_hash(self.payload) != self.object_hash:
            raise ValueError("Candidate hash does not bind the exact payload")
        if self.version == 1 and self.parent_hash is not None:
            raise ValueError("The first candidate version cannot have a parent")
        if self.version > 1 and self.parent_hash is None:
            raise ValueError("Rebuilt candidates must identify their parent hash")
        return self


class Counterexample(StrictModel):
    counterexample_id: str
    verifier_name: str
    candidate_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    code: str
    summary: str
    evidence_refs: tuple[str, ...] = ()


class VerificationReport(StrictModel):
    candidate_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    check: CheckResult
    counterexamples: tuple[Counterexample, ...] = ()

    @model_validator(mode="after")
    def counterexamples_bind_candidate(self) -> VerificationReport:
        if any(item.candidate_hash != self.candidate_hash for item in self.counterexamples):
            raise ValueError("Every counterexample must bind the report candidate")
        if self.check.status is CheckStatus.PASS and self.counterexamples:
            raise ValueError("A passing report cannot also contain a counterexample")
        return self


class Verifier(Protocol):
    name: str

    def __call__(self, candidate: CandidateVersion) -> VerificationReport: ...


class VerificationRound(StrictModel):
    schema_version: str = "cegis-round.v1"
    candidate_id: str
    candidate_version: int
    candidate_hash: str
    checks: tuple[CheckResult, ...]
    counterexamples: tuple[Counterexample, ...]
    publishable: bool
    publication_code: str
    publication_summary: str
    complete_policy_restarted: bool = True


def create_candidate(
    *,
    candidate_id: str,
    payload: dict[str, Any],
) -> CandidateVersion:
    return CandidateVersion(
        candidate_id=candidate_id,
        version=1,
        payload=payload,
        object_hash=candidate_hash(payload),
    )


def rebuild_candidate(
    previous: CandidateVersion,
    counterexamples: tuple[Counterexample, ...],
    builder: Callable[[dict[str, Any], tuple[Counterexample, ...]], dict[str, Any]],
) -> CandidateVersion:
    if not counterexamples:
        raise ValueError("A rebuild requires at least one counterexample")
    if any(item.candidate_hash != previous.object_hash for item in counterexamples):
        raise ValueError("A rebuild cannot consume stale counterexamples")
    payload = builder(previous.model_copy(deep=True).payload, counterexamples)
    object_hash = candidate_hash(payload)
    if object_hash == previous.object_hash:
        raise ValueError("A rebuild must create new candidate bytes")
    return CandidateVersion(
        candidate_id=previous.candidate_id,
        version=previous.version + 1,
        payload=payload,
        object_hash=object_hash,
        parent_hash=previous.object_hash,
        addressed_counterexample_ids=tuple(
            sorted(item.counterexample_id for item in counterexamples)
        ),
    )


def _failure_report(
    candidate: CandidateVersion,
    *,
    verifier_name: str,
    code: str,
    summary: str,
) -> VerificationReport:
    return VerificationReport(
        candidate_hash=candidate.object_hash,
        check=CheckResult(
            name=verifier_name,
            status=CheckStatus.INDETERMINATE,
            code=code,
            summary=summary,
        ),
        counterexamples=(
            Counterexample(
                counterexample_id=f"{candidate.candidate_id}_v{candidate.version}_{verifier_name}_{code}",
                verifier_name=verifier_name,
                candidate_hash=candidate.object_hash,
                code=code,
                summary=summary,
            ),
        ),
    )


def run_verification_round(
    candidate: CandidateVersion,
    verifiers: tuple[Verifier, ...],
    *,
    required_checks: frozenset[str] = REQUIRED_CHECKS,
    verification_policy: str = DEFAULT_VERIFICATION_POLICY,
    has_blocking_challenge: bool = False,
) -> VerificationRound:
    # Revalidate the potentially mutable mapping before and after every external verifier.
    CandidateVersion.model_validate(candidate.model_dump(mode="python"))
    names = [verifier.name for verifier in verifiers]
    if len(names) != len(set(names)):
        raise ValueError("Verifier names must be unique")
    reports: list[VerificationReport] = []
    by_name = {verifier.name: verifier for verifier in verifiers}
    for name in sorted(required_checks | set(by_name)):
        verifier = by_name.get(name)
        if verifier is None:
            reports.append(
                _failure_report(
                    candidate,
                    verifier_name=name,
                    code="verifier_missing",
                    summary="The policy-required verifier was not configured for this round.",
                )
            )
            continue
        try:
            report = verifier(candidate.model_copy(deep=True))
        except Exception:
            report = _failure_report(
                candidate,
                verifier_name=name,
                code="verifier_error",
                summary="The verifier failed without producing trustworthy evidence.",
            )
        if report.candidate_hash != candidate.object_hash:
            report = _failure_report(
                candidate,
                verifier_name=name,
                code="stale_verifier_report",
                summary="The verifier report was produced for different candidate bytes.",
            )
        elif report.check.name != name:
            report = _failure_report(
                candidate,
                verifier_name=name,
                code="verifier_identity_mismatch",
                summary="The verifier returned evidence under a different check name.",
            )
        elif report.check.status is not CheckStatus.PASS and not report.counterexamples:
            report = VerificationReport(
                candidate_hash=candidate.object_hash,
                check=report.check,
                counterexamples=(
                    Counterexample(
                        counterexample_id=f"{candidate.candidate_id}_v{candidate.version}_{name}_{report.check.code}",
                        verifier_name=name,
                        candidate_hash=candidate.object_hash,
                        code=report.check.code,
                        summary=report.check.summary,
                        evidence_refs=report.check.evidence_refs,
                    ),
                ),
            )
        report = report.model_copy(
            update={
                "check": bind_check(
                    report.check,
                    object_hash=candidate.object_hash,
                    verification_policy=verification_policy,
                    verifier_id=f"chalktrace.verifier.{name}",
                    verifier_version=str(getattr(verifier, "version", "1.0.0")),
                )
            }
        )
        reports.append(report)
        CandidateVersion.model_validate(candidate.model_dump(mode="python"))
    checks = tuple(report.check for report in reports)
    decision = publish_candidate(
        candidate=candidate.payload,
        claimed_hash=candidate.object_hash,
        checks=checks,
        required_checks=required_checks,
        verification_policy=verification_policy,
        has_blocking_challenge=has_blocking_challenge,
    )
    return VerificationRound(
        candidate_id=candidate.candidate_id,
        candidate_version=candidate.version,
        candidate_hash=candidate.object_hash,
        checks=checks,
        counterexamples=tuple(
            counterexample for report in reports for counterexample in report.counterexamples
        ),
        publishable=decision.publishable,
        publication_code=decision.code,
        publication_summary=decision.summary,
    )
