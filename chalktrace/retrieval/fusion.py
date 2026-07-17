from __future__ import annotations

import math
import re
from collections import Counter

from pydantic import Field, model_validator

from chalktrace.contracts.models import SourceSpan, StrictModel

_TOKEN = re.compile(r"[\w]+(?:[-'][\w]+)?", re.UNICODE)
_STOP = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "how",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "what",
        "when",
        "with",
    }
)


def _tokens(value: str) -> tuple[str, ...]:
    return tuple(token.casefold() for token in _TOKEN.findall(value))


def _content_tokens(value: str) -> frozenset[str]:
    return frozenset(token for token in _tokens(value) if token not in _STOP and len(token) > 1)


class RetrievalInput(StrictModel):
    query: str = Field(min_length=2, max_length=2000)
    sources: tuple[SourceSpan, ...]
    dense_scores: dict[str, float] = Field(default_factory=dict)
    reranker_scores: dict[str, float] = Field(default_factory=dict)
    graph_distance: dict[str, int] = Field(default_factory=dict)
    contradiction_source_ids: frozenset[str] = frozenset()
    disallowed_source_ids: frozenset[str] = frozenset()
    max_evidence: int = Field(default=3, ge=1, le=12)
    minimum_coverage: float = Field(default=0.55, ge=0, le=1)

    @model_validator(mode="after")
    def validate_references(self) -> RetrievalInput:
        source_ids = {source.span_id for source in self.sources}
        if len(source_ids) != len(self.sources):
            raise ValueError("Source span IDs must be unique")
        referenced = (
            set(self.dense_scores)
            | set(self.reranker_scores)
            | set(self.graph_distance)
            | set(self.contradiction_source_ids)
            | set(self.disallowed_source_ids)
        )
        unknown = referenced - source_ids
        if unknown:
            raise ValueError(f"Retrieval signals reference unknown sources: {sorted(unknown)}")
        for score in (*self.dense_scores.values(), *self.reranker_scores.values()):
            if not 0 <= score <= 1:
                raise ValueError("Model-supplied retrieval scores must be in [0, 1]")
        if any(distance < 0 for distance in self.graph_distance.values()):
            raise ValueError("Graph distances cannot be negative")
        return self


class RetrievalCandidate(StrictModel):
    source_span_id: str
    exact_score: float = Field(ge=0, le=1)
    lexical_score: float = Field(ge=0, le=1)
    dense_score: float | None = Field(default=None, ge=0, le=1)
    graph_score: float = Field(ge=0, le=1)
    reranker_score: float | None = Field(default=None, ge=0, le=1)
    source_confidence: float = Field(ge=0, le=1)
    combined_score: float = Field(ge=0, le=1)
    covered_terms: tuple[str, ...]
    contradiction_flag: bool
    rights_allowed: bool
    stage_lineage: tuple[str, ...]


class FusedEvidence(StrictModel):
    source_span_id: str
    locator: str
    content_hash: str
    combined_score: float = Field(ge=0, le=1)
    covered_terms: tuple[str, ...]
    contradiction_flag: bool


class EvidenceFusionResult(StrictModel):
    schema_version: str = "evidence-fusion.v1"
    query_hash: str
    candidates: tuple[RetrievalCandidate, ...]
    selected: tuple[FusedEvidence, ...]
    query_term_coverage: float = Field(ge=0, le=1)
    score_margin: float | None = Field(default=None, ge=0, le=1)
    abstain: bool
    reason_codes: tuple[str, ...]
    model_scores_authoritative: bool = False


def _bm25_scores(query: tuple[str, ...], documents: tuple[tuple[str, ...], ...]) -> tuple[float, ...]:
    if not documents or not query:
        return tuple(0.0 for _ in documents)
    document_frequency = Counter(
        term for document in documents for term in set(document) if term in set(query)
    )
    average_length = sum(len(document) for document in documents) / len(documents)
    raw: list[float] = []
    k1 = 1.2
    b = 0.75
    for document in documents:
        counts = Counter(document)
        score = 0.0
        for term in set(query):
            frequency = counts[term]
            if not frequency:
                continue
            inverse_document_frequency = math.log(
                1 + (len(documents) - document_frequency[term] + 0.5) / (document_frequency[term] + 0.5)
            )
            denominator = frequency + k1 * (
                1 - b + b * len(document) / max(average_length, 1)
            )
            score += inverse_document_frequency * frequency * (k1 + 1) / denominator
        raw.append(score)
    peak = max(raw, default=0.0)
    return tuple(score / peak if peak else 0.0 for score in raw)


def _combined_score(
    *,
    exact: float,
    lexical: float,
    dense: float | None,
    graph: float,
    reranker: float | None,
    confidence: float,
) -> float:
    available = [(exact, 0.26), (lexical, 0.24), (graph, 0.08), (confidence, 0.12)]
    if dense is not None:
        available.append((dense, 0.14))
    if reranker is not None:
        available.append((reranker, 0.28))
    numerator = sum(value * weight for value, weight in available)
    denominator = sum(weight for _, weight in available)
    return min(1.0, max(0.0, numerator / denominator))


def fuse_evidence(retrieval: RetrievalInput) -> EvidenceFusionResult:
    import hashlib

    query_tokens = _tokens(retrieval.query)
    query_terms = _content_tokens(retrieval.query)
    documents = tuple(_tokens(source.text) for source in retrieval.sources)
    lexical_scores = _bm25_scores(query_tokens, documents)
    normalized_query = " ".join(query_tokens)
    candidates: list[RetrievalCandidate] = []
    for source, document, lexical in zip(retrieval.sources, documents, lexical_scores, strict=True):
        normalized_document = " ".join(document)
        exact = 1.0 if normalized_query and normalized_query in normalized_document else 0.0
        covered = tuple(sorted(query_terms & set(document)))
        distance = retrieval.graph_distance.get(source.span_id)
        graph = 0.0 if distance is None else 1 / (1 + distance)
        dense = retrieval.dense_scores.get(source.span_id)
        reranker = retrieval.reranker_scores.get(source.span_id)
        score = _combined_score(
            exact=exact,
            lexical=lexical,
            dense=dense,
            graph=graph,
            reranker=reranker,
            confidence=source.confidence,
        )
        lineage = ["exact", "bm25", "source_confidence"]
        if dense is not None:
            lineage.append("dense_candidate_score")
        if distance is not None:
            lineage.append("graph_expansion")
        if reranker is not None:
            lineage.append("cross_encoder_score")
        if source.span_id in retrieval.contradiction_source_ids:
            lineage.append("contradiction_flag")
        candidates.append(
            RetrievalCandidate(
                source_span_id=source.span_id,
                exact_score=exact,
                lexical_score=lexical,
                dense_score=dense,
                graph_score=graph,
                reranker_score=reranker,
                source_confidence=source.confidence,
                combined_score=score,
                covered_terms=covered,
                contradiction_flag=source.span_id in retrieval.contradiction_source_ids,
                rights_allowed=source.span_id not in retrieval.disallowed_source_ids,
                stage_lineage=tuple(lineage),
            )
        )
    ranked = sorted(candidates, key=lambda candidate: (-candidate.combined_score, candidate.source_span_id))
    allowed = [candidate for candidate in ranked if candidate.rights_allowed]
    selected_candidates: list[RetrievalCandidate] = []
    covered_terms: set[str] = set()
    for candidate in allowed:
        if len(selected_candidates) >= retrieval.max_evidence:
            break
        new_terms = set(candidate.covered_terms) - covered_terms
        if not selected_candidates or new_terms:
            selected_candidates.append(candidate)
            covered_terms.update(candidate.covered_terms)
        if query_terms and covered_terms >= query_terms:
            break
    coverage = len(covered_terms) / len(query_terms) if query_terms else 0.0
    margin = None
    if len(allowed) >= 2:
        margin = max(0.0, allowed[0].combined_score - allowed[1].combined_score)
    reasons: list[str] = []
    if not selected_candidates:
        reasons.append("no_rights_allowed_evidence")
    if coverage < retrieval.minimum_coverage:
        reasons.append("insufficient_query_coverage")
    if selected_candidates and selected_candidates[0].combined_score < 0.35:
        reasons.append("weak_retrieval_score")
    if any(candidate.contradiction_flag for candidate in selected_candidates):
        reasons.append("selected_evidence_has_contradiction")
    if any(not candidate.rights_allowed for candidate in candidates):
        reasons.append("rights_restricted_sources_excluded")
    abstain = any(
        code
        in {
            "no_rights_allowed_evidence",
            "insufficient_query_coverage",
            "weak_retrieval_score",
            "selected_evidence_has_contradiction",
        }
        for code in reasons
    )
    if not abstain:
        reasons.append("minimal_evidence_set_selected")
    by_id = {source.span_id: source for source in retrieval.sources}
    selected = tuple(
        FusedEvidence(
            source_span_id=candidate.source_span_id,
            locator=by_id[candidate.source_span_id].locator,
            content_hash=by_id[candidate.source_span_id].content_hash,
            combined_score=candidate.combined_score,
            covered_terms=candidate.covered_terms,
            contradiction_flag=candidate.contradiction_flag,
        )
        for candidate in selected_candidates
    )
    query_hash = "sha256:" + hashlib.sha256(retrieval.query.encode("utf-8")).hexdigest()
    return EvidenceFusionResult(
        query_hash=query_hash,
        candidates=tuple(ranked),
        selected=selected,
        query_term_coverage=coverage,
        score_margin=margin,
        abstain=abstain,
        reason_codes=tuple(reasons),
    )
