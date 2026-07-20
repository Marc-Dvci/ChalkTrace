from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from chalktrace.contracts.models import Choice, SourceBinding, StrictModel


class AuthContext(StrictModel):
    user_id: str
    email: str
    display_name: str
    organization_id: str
    organization_name: str
    organization_slug: str
    role: Literal["owner", "educator", "learner"]


class EvidenceQuote(StrictModel):
    span_id: str
    quote: str = Field(min_length=8, max_length=800)


class CourseLessonCandidate(StrictModel):
    schema_version: Literal["learning-object.course.v1"] = "learning-object.course.v1"
    lesson_id: str
    title: str = Field(min_length=4, max_length=120)
    objective: str = Field(min_length=10, max_length=300)
    prompt: str = Field(min_length=10, max_length=800)
    choices: tuple[Choice, ...] = Field(min_length=2, max_length=6)
    source_bindings: tuple[SourceBinding, ...] = Field(min_length=1)
    evidence_quotes: tuple[EvidenceQuote, ...] = Field(min_length=1, max_length=8)
    orient_hint: str = Field(min_length=8, max_length=300)
    principle_hint: str = Field(min_length=8, max_length=400)
    next_step_hint: str = Field(min_length=8, max_length=400)
    artifact_type: Literal["evidence-choice.v1"] = "evidence-choice.v1"

    @model_validator(mode="after")
    def candidate_is_internally_bound(self) -> CourseLessonCandidate:
        choice_ids = [choice.choice_id for choice in self.choices]
        if len(choice_ids) != len(set(choice_ids)):
            raise ValueError("Choice IDs must be unique")
        binding_ids = [binding.span_id for binding in self.source_bindings]
        if len(binding_ids) != len(set(binding_ids)):
            raise ValueError("Source bindings must be unique")
        if not {quote.span_id for quote in self.evidence_quotes} <= set(binding_ids):
            raise ValueError("Every evidence quote must use a bound source span")
        return self


class PrivateLessonAnswer(StrictModel):
    correct_choice_id: str
    rationale: str = Field(min_length=8, max_length=1200)


class LessonProposal(StrictModel):
    title: str = Field(min_length=4, max_length=120)
    objective: str = Field(min_length=10, max_length=300)
    prompt: str = Field(min_length=10, max_length=800)
    choices: tuple[Choice, ...] = Field(min_length=4, max_length=4)
    correct_choice_id: str
    rationale: str = Field(min_length=8, max_length=1200)
    evidence_quotes: tuple[EvidenceQuote, ...] = Field(min_length=1, max_length=8)
    orient_hint: str = Field(min_length=8, max_length=300)
    principle_hint: str = Field(min_length=8, max_length=400)
    next_step_hint: str = Field(min_length=8, max_length=400)

    @model_validator(mode="after")
    def private_answer_resolves(self) -> LessonProposal:
        identifiers = [choice.choice_id for choice in self.choices]
        if self.correct_choice_id not in identifiers:
            raise ValueError("The private correct choice must resolve to a supplied choice")
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("Choice IDs must be unique")
        return self
