from __future__ import annotations

from dataclasses import dataclass

from chalktrace.cegis import (
    CandidateVersion,
    Counterexample,
    VerificationReport,
    create_candidate,
    rebuild_candidate,
    run_verification_round,
)
from chalktrace.contracts.models import CheckResult, CheckStatus
from chalktrace.sample import sample_blocked_rounds
from chalktrace.verification.gate import REQUIRED_CHECKS


@dataclass
class StaticVerifier:
    name: str
    status: CheckStatus = CheckStatus.PASS
    seen_versions: list[int] | None = None
    stale_hash: str | None = None

    def __call__(self, candidate: CandidateVersion) -> VerificationReport:
        if self.seen_versions is not None:
            self.seen_versions.append(candidate.version)
        reported_hash = self.stale_hash or candidate.object_hash
        counterexamples = ()
        if self.status is not CheckStatus.PASS:
            counterexamples = (
                Counterexample(
                    counterexample_id=f"counter_{self.name}_{candidate.version}",
                    verifier_name=self.name,
                    candidate_hash=reported_hash,
                    code="falsified",
                    summary="A generated boundary case falsifies the candidate.",
                ),
            )
        return VerificationReport(
            candidate_hash=reported_hash,
            check=CheckResult(
                name=self.name,
                status=self.status,
                code="pass" if self.status is CheckStatus.PASS else "falsified",
                summary="Verifier completed.",
            ),
            counterexamples=counterexamples,
        )


def all_verifiers() -> tuple[StaticVerifier, ...]:
    return tuple(StaticVerifier(name) for name in sorted(REQUIRED_CHECKS))


def test_complete_round_can_publish_only_through_exact_gate() -> None:
    candidate = create_candidate(candidate_id="candidate", payload={"version": 1, "value": 4})
    result = run_verification_round(candidate, all_verifiers())
    assert result.publishable is True
    assert result.publication_code == "published"
    assert {check.name for check in result.checks} == REQUIRED_CHECKS


def test_counterexample_prevents_publication_and_drives_new_version() -> None:
    candidate = create_candidate(candidate_id="candidate", payload={"version": 1, "value": 4})
    verifiers = list(all_verifiers())
    verifiers[0].status = CheckStatus.FAIL
    rejected = run_verification_round(candidate, tuple(verifiers))
    assert rejected.publishable is False
    assert rejected.counterexamples

    rebuilt = rebuild_candidate(
        candidate,
        rejected.counterexamples,
        lambda payload, _: {**payload, "version": 2, "boundary_case": "handled"},
    )
    assert rebuilt.version == 2
    assert rebuilt.parent_hash == candidate.object_hash
    assert rebuilt.object_hash != candidate.object_hash


def test_every_verifier_restarts_after_rebuild() -> None:
    seen: list[int] = []
    first = create_candidate(candidate_id="candidate", payload={"value": 1})
    counterexample = Counterexample(
        counterexample_id="counter_1",
        verifier_name="schema",
        candidate_hash=first.object_hash,
        code="bad",
        summary="Bad fixture.",
    )
    second = rebuild_candidate(first, (counterexample,), lambda payload, _: {**payload, "value": 2})
    verifiers = tuple(StaticVerifier(name, seen_versions=seen) for name in sorted(REQUIRED_CHECKS))
    run_verification_round(second, verifiers)
    assert seen == [2] * len(REQUIRED_CHECKS)


def test_stale_verifier_report_fails_closed() -> None:
    candidate = create_candidate(candidate_id="candidate", payload={"value": 1})
    verifiers = list(all_verifiers())
    verifiers[0].stale_hash = "sha256:" + "0" * 64
    result = run_verification_round(candidate, tuple(verifiers))
    assert result.publishable is False
    assert any(item.code == "stale_verifier_report" for item in result.checks)


def test_missing_verifier_is_indeterminate_not_skipped() -> None:
    candidate = create_candidate(candidate_id="candidate", payload={"value": 1})
    result = run_verification_round(candidate, all_verifiers()[1:])
    assert result.publishable is False
    assert any(item.code == "verifier_missing" for item in result.checks)


def test_sample_rejections_are_real_failed_verification_rounds() -> None:
    rounds = sample_blocked_rounds()
    assert {round_result.checks[0].code for _, round_result in rounds} == {
        "second_defensible_answer",
        "conceptual_hint_asserts_answer",
    }
    for candidate, round_result in rounds:
        assert round_result.publishable is False
        assert round_result.candidate_hash == candidate.object_hash
        assert round_result.counterexamples
        assert all(check.candidate_hash == candidate.object_hash for check in round_result.checks)
