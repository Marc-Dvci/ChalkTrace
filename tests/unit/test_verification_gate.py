from __future__ import annotations

import pytest

from chalktrace.contracts.models import CheckStatus
from chalktrace.sample import sample_candidate, sample_checks
from chalktrace.verification.gate import (
    REQUIRED_CHECKS,
    bind_check,
    candidate_hash,
    publish_candidate,
)


def test_exact_complete_policy_publishes() -> None:
    candidate = sample_candidate()
    decision = publish_candidate(
        candidate=candidate,
        claimed_hash=candidate_hash(candidate),
        checks=sample_checks(),
    )
    assert decision.publishable is True
    assert decision.code == "published"


@pytest.mark.parametrize("missing", sorted(REQUIRED_CHECKS))
def test_every_missing_check_fails_closed(missing: str) -> None:
    candidate = sample_candidate()
    checks = tuple(check for check in sample_checks() if check.name != missing)
    decision = publish_candidate(
        candidate=candidate,
        claimed_hash=candidate_hash(candidate),
        checks=checks,
    )
    assert decision.publishable is False
    assert decision.code == "check_set_mismatch"


@pytest.mark.parametrize("status", [CheckStatus.FAIL, CheckStatus.INDETERMINATE])
def test_non_pass_check_fails_closed(status: CheckStatus) -> None:
    candidate = sample_candidate()
    checks = list(sample_checks())
    checks[0] = bind_check(
        checks[0].model_copy(update={"status": status}),
        object_hash=candidate_hash(candidate),
    )
    decision = publish_candidate(
        candidate=candidate,
        claimed_hash=candidate_hash(candidate),
        checks=checks,
    )
    assert not decision.publishable
    assert decision.code == "required_check_failed"


def test_changed_candidate_cannot_reuse_report() -> None:
    candidate = sample_candidate()
    old_hash = candidate_hash(candidate)
    changed = {**candidate, "schema_version": "learning-object.v2"}
    decision = publish_candidate(candidate=changed, claimed_hash=old_hash, checks=sample_checks())
    assert not decision.publishable
    assert decision.code == "candidate_hash_mismatch"


def test_changed_candidate_cannot_reuse_checks_even_with_current_claimed_hash() -> None:
    candidate = sample_candidate()
    changed = {**candidate, "schema_version": "learning-object.v2"}
    decision = publish_candidate(
        candidate=changed,
        claimed_hash=candidate_hash(changed),
        checks=sample_checks(),
    )
    assert not decision.publishable
    assert decision.code == "check_candidate_mismatch"


def test_mutated_check_evidence_fails_closed() -> None:
    candidate = sample_candidate()
    checks = list(sample_checks())
    checks[0] = checks[0].model_copy(update={"summary": "Altered after verification."})
    decision = publish_candidate(
        candidate=candidate,
        claimed_hash=candidate_hash(candidate),
        checks=checks,
    )
    assert not decision.publishable
    assert decision.code == "check_evidence_tampered"


def test_duplicate_check_is_rejected() -> None:
    candidate = sample_candidate()
    checks = (*sample_checks(), sample_checks()[0])
    decision = publish_candidate(
        candidate=candidate,
        claimed_hash=candidate_hash(candidate),
        checks=checks,
        required_checks=frozenset(check.name for check in checks),
    )
    assert not decision.publishable
    assert decision.code == "duplicate_check"


def test_empty_policy_never_publishes() -> None:
    candidate = sample_candidate()
    decision = publish_candidate(
        candidate=candidate,
        claimed_hash=candidate_hash(candidate),
        checks=(),
        required_checks=frozenset(),
    )
    assert not decision.publishable
    assert decision.code == "empty_policy"


def test_blocking_challenge_prevents_publication() -> None:
    candidate = sample_candidate()
    decision = publish_candidate(
        candidate=candidate,
        claimed_hash=candidate_hash(candidate),
        checks=sample_checks(),
        has_blocking_challenge=True,
    )
    assert not decision.publishable
    assert decision.code == "blocking_challenge"
