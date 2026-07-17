from __future__ import annotations

import hashlib
from collections.abc import Iterable
from dataclasses import dataclass, replace
from enum import Enum


class HintStage(str, Enum):
    NONE = "none"
    ORIENT = "orient"
    PRINCIPLE = "principle"
    NEXT_STEP = "next_step"
    WORKED_SOLUTION = "worked_solution"
    REFLECTION = "reflection"
    FRESH_TRANSFER = "fresh_transfer"


HINT_TRANSITIONS: dict[HintStage, HintStage] = {
    HintStage.NONE: HintStage.ORIENT,
    HintStage.ORIENT: HintStage.PRINCIPLE,
    HintStage.PRINCIPLE: HintStage.NEXT_STEP,
    HintStage.NEXT_STEP: HintStage.WORKED_SOLUTION,
    HintStage.WORKED_SOLUTION: HintStage.REFLECTION,
    HintStage.REFLECTION: HintStage.FRESH_TRANSFER,
}


class Assistance(str, Enum):
    NONE = "none"
    ORIENT = "orient"
    PRINCIPLE = "principle"
    NEXT_STEP = "next_step"
    WORKED_SOLUTION = "worked_solution"
    ANSWER = "answer"


ASSISTANCE_WEIGHT: dict[Assistance, float] = {
    Assistance.NONE: 1.0,
    Assistance.ORIENT: 0.8,
    Assistance.PRINCIPLE: 0.5,
    Assistance.NEXT_STEP: 0.2,
    Assistance.WORKED_SOLUTION: 0.0,
    Assistance.ANSWER: 0.0,
}


@dataclass(frozen=True)
class PlannerCandidate:
    activity_id: str
    verified: bool
    current: bool
    prerequisite_ready: bool
    overdue_days: int
    blocks_importance: float
    assessment_importance: float
    misconception_strength: float
    predicted_p_correct: float
    interleaving_distance: int


@dataclass(frozen=True)
class PlanDecision:
    activity_id: str
    reason_codes: tuple[str, ...]
    eligible_count: int
    explanation: str


@dataclass(frozen=True)
class LearnerObjectiveState:
    p_known: float = 0.5
    mastered: bool = False
    mastered_at: str | None = None
    stability: str = "developing"
    unaided_correct: int = 0
    recent_hard_results: tuple[bool, ...] = ()


def advance_hint(current: HintStage) -> HintStage:
    try:
        return HINT_TRANSITIONS[current]
    except KeyError as exc:
        raise ValueError(f"No hint transition is allowed from {current.value}") from exc


def _tie_break(seed: int, activity_id: str) -> int:
    digest = hashlib.sha256(f"{seed}:{activity_id}".encode()).digest()
    return int.from_bytes(digest[:8], "big")


def plan_next(candidates: Iterable[PlannerCandidate], *, seed: int) -> PlanDecision:
    eligible = tuple(
        candidate
        for candidate in candidates
        if candidate.verified and candidate.current and candidate.prerequisite_ready
    )
    if not eligible:
        raise ValueError("No eligible verified activity")

    def rank(candidate: PlannerCandidate) -> tuple[float | int, ...]:
        in_zpd = 0.60 <= candidate.predicted_p_correct <= 0.80
        zpd_distance = abs(candidate.predicted_p_correct - 0.70)
        return (
            -int(candidate.overdue_days > 0),
            -candidate.overdue_days,
            -candidate.blocks_importance,
            -candidate.assessment_importance,
            -candidate.misconception_strength,
            -int(in_zpd),
            zpd_distance,
            -candidate.interleaving_distance,
            _tie_break(seed, candidate.activity_id),
        )

    chosen = min(eligible, key=rank)
    reasons: list[str] = []
    if chosen.overdue_days > 0:
        reasons.append("overdue_review")
    if chosen.blocks_importance > 0.5:
        reasons.append("prerequisite_repair")
    if chosen.misconception_strength > 0.5:
        reasons.append("misconception_repair")
    if 0.60 <= chosen.predicted_p_correct <= 0.80:
        reasons.append("zpd_match")
    if not reasons:
        reasons.append("assessment_priority")
    explanation = {
        "overdue_review": "This review is due and protects a concept you already learned.",
        "prerequisite_repair": "This activity repairs a prerequisite blocking important course work.",
        "misconception_repair": "This activity contrasts the reasoning pattern seen in your last answer.",
        "zpd_match": "This is challenging enough to learn from without being a blind guess.",
        "assessment_priority": "This activity has the highest current assessment value.",
    }[reasons[0]]
    return PlanDecision(chosen.activity_id, tuple(reasons), len(eligible), explanation)


def update_mastery(
    state: LearnerObjectiveState,
    *,
    correct: bool,
    assistance: Assistance,
    hard_item: bool,
    occurred_at: str,
) -> LearnerObjectiveState:
    weight = ASSISTANCE_WEIGHT[assistance]
    delta = 0.10 * weight if correct else -0.12
    p_known = min(1.0, max(0.0, state.p_known + delta))
    unaided_correct = state.unaided_correct + int(correct and assistance is Assistance.NONE)
    results = state.recent_hard_results
    if hard_item:
        results = (*results, correct)[-3:]
    qualifies = (
        p_known >= 0.95
        and unaided_correct >= 1
        and len(results) >= 2
        and sum(results[-3:]) >= 2
        and assistance not in {Assistance.WORKED_SOLUTION, Assistance.ANSWER}
    )
    if state.mastered:
        return replace(
            state,
            p_known=p_known,
            stability="fragile" if not correct else state.stability,
            unaided_correct=unaided_correct,
            recent_hard_results=results,
        )
    return LearnerObjectiveState(
        p_known=p_known,
        mastered=qualifies,
        mastered_at=occurred_at if qualifies else None,
        stability="stable" if qualifies else "developing",
        unaided_correct=unaided_correct,
        recent_hard_results=results,
    )

