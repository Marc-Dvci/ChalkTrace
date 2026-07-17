from __future__ import annotations

from chalktrace.educator import (
    CourseObjective,
    DependencyEdge,
    LearningObjectRef,
    SourceRegionStatus,
    audit_course,
)
from chalktrace.educator.intelligence import CourseGraph


def graph() -> CourseGraph:
    return CourseGraph(
        sources=(
            SourceRegionStatus(source_span_id="source_a", confidence=0.99),
            SourceRegionStatus(
                source_span_id="source_b",
                confidence=0.6,
                accessible_equivalent=False,
            ),
        ),
        objectives=(
            CourseObjective(objective_id="objective_a", title="A", source_span_ids=("source_a",)),
            CourseObjective(
                objective_id="objective_b",
                title="B",
                source_span_ids=("source_b",),
                prerequisite_ids=("objective_a",),
            ),
            CourseObjective(
                objective_id="objective_c",
                title="C",
                source_span_ids=("source_a",),
                prerequisite_ids=("objective_a",),
            ),
        ),
        objects=(
            LearningObjectRef(
                object_id="lesson_a",
                objective_ids=("objective_a",),
                source_span_ids=("source_a",),
                verified=True,
                accessible=True,
            ),
            LearningObjectRef(
                object_id="item_b",
                objective_ids=("objective_b",),
                source_span_ids=("source_b",),
                verified=False,
                accessible=False,
                assessment=True,
            ),
        ),
        edges=(DependencyEdge(upstream_id="lesson_a", downstream_id="item_b", relation="prerequisite"),),
    )


def test_course_audit_exposes_coverage_accessibility_and_evidence_gaps() -> None:
    result = audit_course(graph())
    assert result.uncovered_objective_ids == ("objective_b", "objective_c")
    assert result.insufficient_evidence_objective_ids == ("objective_b",)
    assert result.inaccessible_source_ids == ("source_b",)
    assert result.unverified_object_ids == ("item_b",)
    assert result.prerequisite_bottleneck_ids == ("objective_a",)


def test_source_change_previews_transitive_reverification_scope() -> None:
    result = audit_course(graph(), changed_source_ids=("source_a",))
    assert result.impact_preview is not None
    assert "lesson_a" in result.impact_preview.directly_affected_ids
    assert "item_b" in result.impact_preview.reverify_ids
    assert result.impact_preview.cycle_detected is False
