from __future__ import annotations

from chalktrace.contracts.models import CheckStatus
from chalktrace.domain import run_motion_sign_properties, verify_motion_sign_properties


def test_exact_2048_case_suite_supports_signed_motion_claim() -> None:
    report = run_motion_sign_properties()
    assert report.cases_run == 2_048
    assert report.passed is True
    assert report.failures == ()
    check = verify_motion_sign_properties()
    assert check.status is CheckStatus.PASS
    assert check.summary.startswith("2,048")


def test_mutant_negative_means_slower_is_falsified() -> None:
    def mutant(_: float, acceleration: float):
        return "slower" if acceleration < 0 else "faster"

    report = run_motion_sign_properties(mutant)
    assert report.passed is False
    assert report.failures
    assert any(failure.velocity < 0 and failure.acceleration < 0 for failure in report.failures)
