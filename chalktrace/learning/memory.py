from __future__ import annotations

import math
from enum import IntEnum

from pydantic import Field

from chalktrace.contracts.models import StrictModel


class MemoryRating(IntEnum):
    AGAIN = 1
    HARD = 2
    GOOD = 3
    EASY = 4


class MemoryState(StrictModel):
    schema_version: str = "memory-state.v1"
    card_id: str
    stability_days: float = Field(default=1.0, gt=0, le=36500)
    difficulty: float = Field(default=5.0, ge=1, le=10)
    retrievability: float = Field(default=1.0, ge=0, le=1)
    scheduled_days: int = Field(default=1, ge=1, le=36500)
    reviews: int = Field(default=0, ge=0)
    lapses: int = Field(default=0, ge=0)
    reviewed_at: str | None = None
    algorithm: str = "fsrs-compatible.dsr.v1"


def review_memory(
    state: MemoryState,
    *,
    rating: MemoryRating,
    elapsed_days: float,
    reviewed_at: str,
    target_retrievability: float = 0.9,
) -> MemoryState:
    """Update a transparent DSR state behind an FSRS-compatible boundary.

    This is not presented as the upstream FSRS optimizer. It provides a safe,
    deterministic baseline until fitted FSRS parameters pass replay evaluation.
    """

    if elapsed_days < 0:
        raise ValueError("elapsed_days cannot be negative")
    if not 0.7 <= target_retrievability <= 0.99:
        raise ValueError("target_retrievability must be between 0.70 and 0.99")
    retrievability = math.exp(-elapsed_days / max(state.stability_days, 0.01))
    difficulty = state.difficulty + 0.45 * (3 - int(rating))
    difficulty = max(1.0, min(10.0, difficulty))
    if rating is MemoryRating.AGAIN:
        stability = max(0.2, state.stability_days * 0.35)
        lapses = state.lapses + 1
    else:
        rating_gain = {MemoryRating.HARD: 0.45, MemoryRating.GOOD: 1.0, MemoryRating.EASY: 1.65}[rating]
        difficulty_factor = 1.15 - difficulty / 20
        forgetting_bonus = 1 + (1 - retrievability) * 1.8
        stability = state.stability_days * (1 + rating_gain * difficulty_factor * forgetting_bonus)
        lapses = state.lapses
    stability = min(36500.0, stability)
    interval = max(1, round(-stability * math.log(target_retrievability)))
    return state.model_copy(
        update={
            "stability_days": stability,
            "difficulty": difficulty,
            "retrievability": retrievability,
            "scheduled_days": interval,
            "reviews": state.reviews + 1,
            "lapses": lapses,
            "reviewed_at": reviewed_at,
        }
    )
