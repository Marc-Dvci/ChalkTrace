from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from chalktrace.contracts.models import CheckResult, CheckStatus

DEFAULT_VERIFICATION_POLICY = "verification.education.high.v2"

REQUIRED_CHECKS: frozenset[str] = frozenset(
    {
        "schema",
        "source_support",
        "executable_correctness",
        "adversarial_solve",
        "hint_leakage",
        "accessibility",
        "sandbox",
    }
)


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
        "utf-8"
    )


def candidate_hash(candidate: Any) -> str:
    return "sha256:" + hashlib.sha256(canonical_json(candidate)).hexdigest()


def check_evidence_hash(check: CheckResult) -> str:
    """Hash every claim in a verifier result except the hash itself."""

    return candidate_hash(check.model_dump(mode="json", exclude={"evidence_hash"}))


def bind_check(
    check: CheckResult,
    *,
    object_hash: str,
    verification_policy: str = DEFAULT_VERIFICATION_POLICY,
    verifier_id: str | None = None,
    verifier_version: str = "1.0.0",
) -> CheckResult:
    """Create attributable evidence for one exact candidate and policy."""

    bound = check.model_copy(
        update={
            "candidate_hash": object_hash,
            "verification_policy": verification_policy,
            "verifier_id": verifier_id or f"chalktrace.verifier.{check.name}",
            "verifier_version": verifier_version,
            "evidence_hash": None,
        }
    )
    return bound.model_copy(update={"evidence_hash": check_evidence_hash(bound)})


@dataclass(frozen=True)
class PublicationDecision:
    publishable: bool
    code: str
    summary: str
    object_hash: str


def publish_candidate(
    *,
    candidate: Any,
    claimed_hash: str,
    checks: Iterable[CheckResult],
    required_checks: frozenset[str] = REQUIRED_CHECKS,
    verification_policy: str = DEFAULT_VERIFICATION_POLICY,
    has_blocking_challenge: bool = False,
) -> PublicationDecision:
    """Evaluate the only allowed publication boundary.

    This function deliberately performs no repair and treats missing, duplicated,
    unexpected, failed, or indeterminate checks as non-publishable evidence.
    """

    exact_hash = candidate_hash(candidate)
    if claimed_hash != exact_hash:
        return PublicationDecision(False, "candidate_hash_mismatch", "Candidate bytes changed.", exact_hash)
    if not required_checks:
        return PublicationDecision(False, "empty_policy", "Verification policy has no checks.", exact_hash)
    check_list = tuple(checks)
    names = tuple(check.name for check in check_list)
    if len(names) != len(set(names)):
        return PublicationDecision(False, "duplicate_check", "A check was reported more than once.", exact_hash)
    observed = frozenset(names)
    if observed != required_checks:
        missing = sorted(required_checks - observed)
        unexpected = sorted(observed - required_checks)
        return PublicationDecision(
            False,
            "check_set_mismatch",
            f"Missing={missing}; unexpected={unexpected}.",
            exact_hash,
        )
    for check in check_list:
        if check.candidate_hash != exact_hash:
            return PublicationDecision(
                False,
                "check_candidate_mismatch",
                f"{check.name} does not bind the exact candidate bytes.",
                exact_hash,
            )
        if check.verification_policy != verification_policy:
            return PublicationDecision(
                False,
                "check_policy_mismatch",
                f"{check.name} was not run under the active verification policy.",
                exact_hash,
            )
        if not check.verifier_id or not check.verifier_version or not check.evidence_hash:
            return PublicationDecision(
                False,
                "unattributed_check",
                f"{check.name} has incomplete verifier attribution.",
                exact_hash,
            )
        if check.evidence_hash != check_evidence_hash(check):
            return PublicationDecision(
                False,
                "check_evidence_tampered",
                f"{check.name} evidence changed after verification.",
                exact_hash,
            )
    failed = [check for check in check_list if check.status is not CheckStatus.PASS]
    if failed:
        return PublicationDecision(
            False,
            "required_check_failed",
            f"{failed[0].name} returned {failed[0].status.value}.",
            exact_hash,
        )
    if has_blocking_challenge:
        return PublicationDecision(
            False,
            "blocking_challenge",
            "An unresolved blocking challenge exists.",
            exact_hash,
        )
    return PublicationDecision(True, "published", "All exact policy checks passed.", exact_hash)
