from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chalktrace.pedagogy.engine import (
    Assistance,
    HintStage,
    LearnerObjectiveState,
    PlannerCandidate,
    advance_hint,
    plan_next,
    update_mastery,
)


def candidate(activity_id: str, **changes: object) -> PlannerCandidate:
    values: dict[str, object] = {
        "activity_id": activity_id,
        "verified": True,
        "current": True,
        "prerequisite_ready": True,
        "overdue_days": 0,
        "blocks_importance": 0.0,
        "assessment_importance": 0.5,
        "misconception_strength": 0.0,
        "predicted_p_correct": 0.7,
        "interleaving_distance": 2,
    }
    values.update(changes)
    return PlannerCandidate(**values)  # type: ignore[arg-type]


def test_overdue_review_precedes_new_content() -> None:
    decision = plan_next(
        [candidate("new", assessment_importance=1.0), candidate("due", overdue_days=2)],
        seed=7,
    )
    assert decision.activity_id == "due"
    assert "overdue_review" in decision.reason_codes


def test_unverified_and_stale_items_are_never_eligible() -> None:
    decision = plan_next(
        [
            candidate("unverified", verified=False, overdue_days=99),
            candidate("stale", current=False, overdue_days=99),
            candidate("safe"),
        ],
        seed=3,
    )
    assert decision.activity_id == "safe"
    assert decision.eligible_count == 1


@given(seed=st.integers(min_value=0, max_value=2**31 - 1))
def test_identical_planner_inputs_are_deterministic(seed: int) -> None:
    items = [candidate("a"), candidate("b"), candidate("c")]
    assert plan_next(items, seed=seed) == plan_next(items, seed=seed)


def test_no_eligible_item_raises() -> None:
    with pytest.raises(ValueError, match="No eligible"):
        plan_next([candidate("x", verified=False)], seed=1)


def test_hint_ladder_is_linear_and_non_skippable() -> None:
    stage = HintStage.NONE
    observed = []
    for _ in range(6):
        stage = advance_hint(stage)
        observed.append(stage)
    assert observed == [
        HintStage.ORIENT,
        HintStage.PRINCIPLE,
        HintStage.NEXT_STEP,
        HintStage.WORKED_SOLUTION,
        HintStage.REFLECTION,
        HintStage.FRESH_TRANSFER,
    ]
    with pytest.raises(ValueError):
        advance_hint(stage)


def test_worked_solution_cannot_create_mastery() -> None:
    state = LearnerObjectiveState(p_known=0.99, unaided_correct=4, recent_hard_results=(True, True))
    updated = update_mastery(
        state,
        correct=True,
        assistance=Assistance.WORKED_SOLUTION,
        hard_item=True,
        occurred_at="2026-07-14T12:00:00Z",
    )
    assert updated.mastered is False


def test_mastery_achievement_is_monotone() -> None:
    state = LearnerObjectiveState(p_known=0.9)
    first = update_mastery(
        state,
        correct=True,
        assistance=Assistance.NONE,
        hard_item=True,
        occurred_at="2026-07-14T12:00:00Z",
    )
    mastered = update_mastery(
        first,
        correct=True,
        assistance=Assistance.NONE,
        hard_item=True,
        occurred_at="2026-07-14T12:05:00Z",
    )
    assert mastered.mastered is True
    assert mastered.mastered_at == "2026-07-14T12:05:00Z"
    later = update_mastery(
        mastered,
        correct=False,
        assistance=Assistance.NONE,
        hard_item=True,
        occurred_at="2026-07-15T12:00:00Z",
    )
    assert later.mastered is True
    assert later.mastered_at == mastered.mastered_at
    assert later.stability == "fragile"

