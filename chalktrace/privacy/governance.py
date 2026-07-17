from __future__ import annotations

from pydantic import Field, model_validator

from chalktrace.contracts.models import StrictModel


class CohortObservation(StrictModel):
    pseudonymous_subject_id: str
    value: float


class AggregationResult(StrictModel):
    schema_version: str = "cohort-aggregate.v1"
    released: bool
    count: int = Field(ge=0)
    mean: float | None = None
    minimum_cohort: int = Field(ge=2)
    reason_code: str
    subject_ids_included: bool = False


def aggregate_mean(
    observations: tuple[CohortObservation, ...],
    *,
    minimum_cohort: int = 10,
) -> AggregationResult:
    if minimum_cohort < 2:
        raise ValueError("Minimum cohort must be at least two")
    subjects = {observation.pseudonymous_subject_id for observation in observations}
    if len(subjects) != len(observations):
        raise ValueError("A cohort release may contain only one observation per subject")
    if len(observations) < minimum_cohort:
        return AggregationResult(
            released=False,
            count=len(observations),
            minimum_cohort=minimum_cohort,
            reason_code="minimum_cohort_not_met",
        )
    return AggregationResult(
        released=True,
        count=len(observations),
        mean=sum(observation.value for observation in observations) / len(observations),
        minimum_cohort=minimum_cohort,
        reason_code="cohort_gate_passed",
    )


class BudgetSpend(StrictModel):
    spend_id: str
    occurred_at: str
    purpose: str
    mechanism: str
    epsilon: float = Field(gt=0)
    delta: float = Field(ge=0, lt=1)
    reviewed_dp_implementation: bool


class PrivacyBudgetLedger(StrictModel):
    schema_version: str = "privacy-budget-ledger.v1"
    scope_id: str
    epsilon_limit: float = Field(gt=0)
    delta_limit: float = Field(ge=0, lt=1)
    spends: tuple[BudgetSpend, ...] = ()

    @model_validator(mode="after")
    def unique_spends(self) -> PrivacyBudgetLedger:
        identifiers = [spend.spend_id for spend in self.spends]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("Privacy budget spend IDs must be unique")
        if sum(spend.epsilon for spend in self.spends) > self.epsilon_limit + 1e-12:
            raise ValueError("Privacy epsilon budget is exhausted")
        if sum(spend.delta for spend in self.spends) > self.delta_limit + 1e-18:
            raise ValueError("Privacy delta budget is exhausted")
        return self

    @property
    def epsilon_remaining(self) -> float:
        return self.epsilon_limit - sum(spend.epsilon for spend in self.spends)

    @property
    def delta_remaining(self) -> float:
        return self.delta_limit - sum(spend.delta for spend in self.spends)


def record_budget_spend(ledger: PrivacyBudgetLedger, spend: BudgetSpend) -> PrivacyBudgetLedger:
    if not spend.reviewed_dp_implementation:
        raise ValueError(
            "A privacy budget cannot be spent by an unreviewed mechanism or simulation"
        )
    payload = ledger.model_dump(mode="python")
    payload["spends"] = (*ledger.spends, spend)
    return PrivacyBudgetLedger.model_validate(payload)
