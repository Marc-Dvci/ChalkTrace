from __future__ import annotations

from chalktrace.educator import (
    CourseObjective,
    DependencyEdge,
    LearningObjectRef,
    SourceRegionStatus,
)
from chalktrace.educator.intelligence import CourseGraph
from chalktrace.sample import LESSONS, sample_concepts, sample_proof_card, sample_sources
from chalktrace.trace import TransparencyEvent, append_event
from chalktrace.trace.merkle import EventType


def sample_course_graph() -> CourseGraph:
    sources = sample_sources()
    concepts = sample_concepts()
    return CourseGraph(
        sources=tuple(
            SourceRegionStatus(
                source_span_id=source.span_id,
                confidence=source.confidence,
                accessible_equivalent=True,
            )
            for source in sources
        ),
        objectives=tuple(
            CourseObjective(
                objective_id=concept.concept_id,
                title=concept.title,
                source_span_ids=concept.source_span_ids,
                prerequisite_ids=concept.prerequisite_ids,
            )
            for concept in concepts
        ),
        objects=(
            *(
                LearningObjectRef(
                    object_id=spec.lesson_id,
                    objective_ids=(spec.concept_id,),
                    source_span_ids=spec.source_span_ids,
                    verified=True,
                    accessible=True,
                )
                for spec in LESSONS
            ),
            *(
                LearningObjectRef(
                    object_id=spec.item_id,
                    objective_ids=(spec.concept_id,),
                    source_span_ids=spec.source_span_ids,
                    verified=True,
                    accessible=True,
                    assessment=True,
                )
                for spec in LESSONS
            ),
            LearningObjectRef(
                object_id="assessment_blueprint.v1",
                objective_ids=("con_transfer",),
                source_span_ids=("src_quiz_feedback_02",),
                verified=False,
                accessible=True,
                withdrawn=True,
                assessment=True,
            ),
        ),
        edges=tuple(
            DependencyEdge(
                upstream_id=spec.lesson_id,
                downstream_id=spec.item_id,
                relation="prepares",
            )
            for spec in LESSONS
        ),
    )


def sample_transparency_log() -> tuple[TransparencyEvent, ...]:
    released = append_event(
        (),
        event_id="release_motion_v3",
        event_type=EventType.RELEASE,
        occurred_at="2026-07-14T12:00:00Z",
        object_hash=sample_proof_card().object_hash,
        public_metadata={"verification_policy": "verification.education.high.v2"},
    )
    return append_event(
        released,
        event_id="withdraw_exam_frequency",
        event_type=EventType.WITHDRAWAL,
        occurred_at="2026-07-14T12:10:00Z",
        object_hash="sha256:9f8c26029cdaa3c7c13d7bc86fcb7134ff8f4b6702e32af9df1e4dc2f736fc49",
        public_metadata={"reason_code": "source_support_failed"},
    )
