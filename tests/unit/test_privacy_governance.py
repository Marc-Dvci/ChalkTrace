from __future__ import annotations

from chalktrace.privacy import (
    BudgetSpend,
    CohortObservation,
    PrivacyBudgetLedger,
    aggregate_mean,
    record_budget_spend,
)


def test_sparse_cohort_is_suppressed_without_subject_ids() -> None:
    result = aggregate_mean(
        tuple(CohortObservation(pseudonymous_subject_id=f"p_{i}", value=float(i)) for i in range(4)),
        minimum_cohort=5,
    )
    assert result.released is False
    assert result.mean is None
    assert result.subject_ids_included is False


def test_reviewed_budget_spend_is_explicit_and_bounded() -> None:
    ledger = PrivacyBudgetLedger(scope_id="institution", epsilon_limit=1, delta_limit=1e-5)
    updated = record_budget_spend(
        ledger,
        BudgetSpend(
            spend_id="spend_1",
            occurred_at="2026-07-14T12:00:00Z",
            purpose="calibration-report",
            mechanism="externally-reviewed-dp-release.v1",
            epsilon=0.2,
            delta=1e-6,
            reviewed_dp_implementation=True,
        ),
    )
    assert updated.epsilon_remaining == 0.8
    assert ledger.spends == ()


def test_simulation_cannot_be_recorded_as_differential_privacy() -> None:
    ledger = PrivacyBudgetLedger(scope_id="institution", epsilon_limit=1, delta_limit=1e-5)
    spend = BudgetSpend(
        spend_id="simulation",
        occurred_at="2026-07-14T12:00:00Z",
        purpose="demo",
        mechanism="noise-simulation",
        epsilon=0.1,
        delta=0,
        reviewed_dp_implementation=False,
    )
    try:
        record_budget_spend(ledger, spend)
    except ValueError as exc:
        assert "unreviewed" in str(exc)
    else:
        raise AssertionError("A simulation must not consume a claimed DP budget")


def test_budget_exhaustion_fails_instead_of_weakening_privacy() -> None:
    ledger = PrivacyBudgetLedger(scope_id="institution", epsilon_limit=0.1, delta_limit=0)
    spend = BudgetSpend(
        spend_id="too_large",
        occurred_at="2026-07-14T12:00:00Z",
        purpose="report",
        mechanism="reviewed",
        epsilon=0.2,
        delta=0,
        reviewed_dp_implementation=True,
    )
    try:
        record_budget_spend(ledger, spend)
    except ValueError as exc:
        assert "budget is exhausted" in str(exc)
    else:
        raise AssertionError("Privacy budget exhaustion must fail closed")
