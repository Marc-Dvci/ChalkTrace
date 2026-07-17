from __future__ import annotations

from collections import Counter, defaultdict, deque

from pydantic import Field, model_validator

from chalktrace.contracts.models import StrictModel


class CourseObjective(StrictModel):
    objective_id: str
    title: str
    source_span_ids: tuple[str, ...]
    prerequisite_ids: tuple[str, ...] = ()


class SourceRegionStatus(StrictModel):
    source_span_id: str
    current: bool = True
    rights_allowed: bool = True
    accessible_equivalent: bool = True
    confidence: float = Field(ge=0, le=1)


class LearningObjectRef(StrictModel):
    object_id: str
    objective_ids: tuple[str, ...]
    source_span_ids: tuple[str, ...]
    verified: bool
    accessible: bool
    withdrawn: bool = False
    assessment: bool = False


class DependencyEdge(StrictModel):
    upstream_id: str
    downstream_id: str
    relation: str


class ImpactPreview(StrictModel):
    changed_source_ids: tuple[str, ...]
    directly_affected_ids: tuple[str, ...]
    transitively_affected_ids: tuple[str, ...]
    reverify_ids: tuple[str, ...]
    cycle_detected: bool


class CourseAudit(StrictModel):
    schema_version: str = "educator-course-audit.v1"
    uncovered_objective_ids: tuple[str, ...]
    insufficient_evidence_objective_ids: tuple[str, ...]
    inaccessible_source_ids: tuple[str, ...]
    stale_or_unlicensed_source_ids: tuple[str, ...]
    unverified_object_ids: tuple[str, ...]
    withdrawn_object_ids: tuple[str, ...]
    assessment_concentration: dict[str, int]
    prerequisite_bottleneck_ids: tuple[str, ...]
    impact_preview: ImpactPreview | None = None


class CourseGraph(StrictModel):
    objectives: tuple[CourseObjective, ...]
    sources: tuple[SourceRegionStatus, ...]
    objects: tuple[LearningObjectRef, ...]
    edges: tuple[DependencyEdge, ...] = ()

    @model_validator(mode="after")
    def validate_references(self) -> CourseGraph:
        objective_ids = {objective.objective_id for objective in self.objectives}
        source_ids = {source.source_span_id for source in self.sources}
        object_ids = {item.object_id for item in self.objects}
        all_ids = objective_ids | source_ids | object_ids
        if len(objective_ids) != len(self.objectives):
            raise ValueError("Objective IDs must be unique")
        if len(source_ids) != len(self.sources):
            raise ValueError("Source IDs must be unique")
        if len(object_ids) != len(self.objects):
            raise ValueError("Learning object IDs must be unique")
        for objective in self.objectives:
            if not set(objective.source_span_ids).issubset(source_ids):
                raise ValueError("Objective references an unknown source")
            if not set(objective.prerequisite_ids).issubset(objective_ids):
                raise ValueError("Objective references an unknown prerequisite")
        for item in self.objects:
            if not set(item.objective_ids).issubset(objective_ids):
                raise ValueError("Learning object references an unknown objective")
            if not set(item.source_span_ids).issubset(source_ids):
                raise ValueError("Learning object references an unknown source")
        if any(edge.upstream_id not in all_ids or edge.downstream_id not in all_ids for edge in self.edges):
            raise ValueError("Impact edge references an unknown node")
        return self


def preview_source_impact(graph: CourseGraph, changed_source_ids: tuple[str, ...]) -> ImpactPreview:
    known_sources = {source.source_span_id for source in graph.sources}
    if not set(changed_source_ids).issubset(known_sources):
        raise ValueError("Impact preview references an unknown source")
    adjacency: dict[str, set[str]] = defaultdict(set)
    for edge in graph.edges:
        adjacency[edge.upstream_id].add(edge.downstream_id)
    # Source/object and objective/object references are semantic dependency edges even
    # when the caller did not materialize them in the general impact graph.
    for objective in graph.objectives:
        for source_id in objective.source_span_ids:
            adjacency[source_id].add(objective.objective_id)
    for item in graph.objects:
        for source_id in item.source_span_ids:
            adjacency[source_id].add(item.object_id)
        for objective_id in item.objective_ids:
            adjacency[objective_id].add(item.object_id)
    roots = tuple(sorted(set(changed_source_ids)))
    direct = set().union(*(adjacency[root] for root in roots)) if roots else set()
    visited = set(roots)
    affected: set[str] = set()
    queue = deque(roots)
    while queue:
        node = queue.popleft()
        for downstream in sorted(adjacency[node]):
            if downstream in visited:
                continue
            visited.add(downstream)
            affected.add(downstream)
            queue.append(downstream)

    reachable = visited
    visiting: set[str] = set()
    finished: set[str] = set()

    def has_cycle(node: str) -> bool:
        if node in visiting:
            return True
        if node in finished:
            return False
        visiting.add(node)
        for downstream in adjacency[node]:
            if downstream in reachable and has_cycle(downstream):
                return True
        visiting.remove(node)
        finished.add(node)
        return False

    cycle = any(has_cycle(root) for root in roots)
    return ImpactPreview(
        changed_source_ids=roots,
        directly_affected_ids=tuple(sorted(direct)),
        transitively_affected_ids=tuple(sorted(affected - direct)),
        reverify_ids=tuple(sorted(affected)),
        cycle_detected=cycle,
    )


def audit_course(
    graph: CourseGraph,
    *,
    changed_source_ids: tuple[str, ...] = (),
) -> CourseAudit:
    active_objects = tuple(item for item in graph.objects if not item.withdrawn)
    covered = {objective_id for item in active_objects if item.verified for objective_id in item.objective_ids}
    source_by_id = {source.source_span_id: source for source in graph.sources}
    assessment_count: dict[str, int] = defaultdict(int)
    for item in active_objects:
        if item.assessment:
            for objective_id in item.objective_ids:
                assessment_count[objective_id] += 1
    prerequisite_dependents: Counter[str] = Counter(
        prerequisite
        for objective in graph.objectives
        for prerequisite in objective.prerequisite_ids
    )
    return CourseAudit(
        uncovered_objective_ids=tuple(
            sorted(objective.objective_id for objective in graph.objectives if objective.objective_id not in covered)
        ),
        insufficient_evidence_objective_ids=tuple(
            sorted(
                objective.objective_id
                for objective in graph.objectives
                if not objective.source_span_ids
                or any(source_by_id[source_id].confidence < 0.7 for source_id in objective.source_span_ids)
            )
        ),
        inaccessible_source_ids=tuple(
            sorted(source.source_span_id for source in graph.sources if not source.accessible_equivalent)
        ),
        stale_or_unlicensed_source_ids=tuple(
            sorted(
                source.source_span_id
                for source in graph.sources
                if not source.current or not source.rights_allowed
            )
        ),
        unverified_object_ids=tuple(
            sorted(item.object_id for item in active_objects if not item.verified)
        ),
        withdrawn_object_ids=tuple(
            sorted(item.object_id for item in graph.objects if item.withdrawn)
        ),
        assessment_concentration=dict(sorted(assessment_count.items())),
        prerequisite_bottleneck_ids=tuple(
            sorted(identifier for identifier, count in prerequisite_dependents.items() if count >= 2)
        ),
        impact_preview=preview_source_impact(graph, changed_source_ids) if changed_source_ids else None,
    )
