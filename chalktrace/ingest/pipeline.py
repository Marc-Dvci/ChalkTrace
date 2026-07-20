from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from chalktrace.contracts.models import CheckResult, CheckStatus, SourceSpan, StrictModel
from chalktrace.verification.gate import bind_check, candidate_hash

INGEST_VERIFICATION_POLICY = "verification.ingest.quarantine.v1"
INGEST_REQUIRED_CHECKS: frozenset[str] = frozenset({"schema", "source_binding"})
DEFAULT_OBJECTIVE = "Draft objective derived from the ingested document; requires educator review."
MAX_SPAN_CHARS = 1600

_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")


def _sha(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def _slug(text: str, *, max_chars: int = 24) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return cleaned[:max_chars].rstrip("_") or "section"


def _bounded_chunks(text: str) -> tuple[str, ...]:
    collapsed = re.sub(r"[ \t]+", " ", text).strip()
    if len(collapsed) <= MAX_SPAN_CHARS:
        return (collapsed,) if collapsed else ()
    chunks: list[str] = []
    remaining = collapsed
    while remaining:
        if len(remaining) <= MAX_SPAN_CHARS:
            chunks.append(remaining)
            break
        boundary = max(
            remaining.rfind("\n\n", 0, MAX_SPAN_CHARS + 1),
            remaining.rfind(". ", 0, MAX_SPAN_CHARS + 1),
            remaining.rfind(" ", 0, MAX_SPAN_CHARS + 1),
        )
        if boundary < MAX_SPAN_CHARS // 2:
            boundary = MAX_SPAN_CHARS
        elif remaining[boundary : boundary + 2] == ". ":
            boundary += 1
        chunk = remaining[:boundary].strip()
        if chunk:
            chunks.append(chunk)
        remaining = remaining[boundary:].strip()
    return tuple(chunks)


class IngestBundle(StrictModel):
    schema_version: str = "ingest-bundle.v1"
    document_title: str
    document_hash: str
    spans: tuple[SourceSpan, ...]
    candidate: dict[str, object]
    candidate_hash: str
    checks: tuple[CheckResult, ...]
    verdict: str


def parse_course_document(text: str, *, document_title: str) -> tuple[SourceSpan, ...]:
    """Split an untrusted course document into content-addressed source spans.

    The document is data, never instructions: parsing is purely lexical and no
    fragment of it is ever interpreted, executed, or treated as a directive.
    """

    sections: list[tuple[str, list[str]]] = []
    current_heading: str | None = None
    current_lines: list[str] = []
    for line in text.splitlines():
        match = _HEADING.match(line)
        if match:
            if current_lines and any(part.strip() for part in current_lines):
                sections.append((current_heading or "Introduction", current_lines))
            current_heading = match.group(2).strip() or "Untitled section"
            current_lines = []
        else:
            current_lines.append(line)
    if current_lines and any(part.strip() for part in current_lines):
        sections.append((current_heading or "Introduction", current_lines))

    if not sections:
        return ()

    if len(sections) == 1 and sections[0][0] == "Introduction":
        paragraphs = [
            block.strip()
            for block in re.split(r"\n\s*\n", "\n".join(sections[0][1]))
            if block.strip()
        ]
        sections = [(f"Paragraph block {index + 1}", [block]) for index, block in enumerate(paragraphs)]

    spans: list[SourceSpan] = []
    span_index = 0
    for heading, lines in sections:
        bodies = _bounded_chunks("\n".join(lines))
        for part, body in enumerate(bodies, start=1):
            span_index += 1
            locator = heading if len(bodies) == 1 else f"{heading} · part {part}"
            spans.append(
                SourceSpan(
                    span_id=f"ing_{span_index:02d}_{_slug(heading)}",
                    document_title=document_title,
                    locator=locator,
                    text=body,
                    media_type="text/markdown",
                    confidence=1.0,
                    content_hash=_sha(body),
                )
            )
    return tuple(spans)


def candidate_skeleton(
    spans: tuple[SourceSpan, ...],
    *,
    objective: str = DEFAULT_OBJECTIVE,
    cited_span_ids: tuple[str, ...] | None = None,
) -> dict[str, object]:
    cited = cited_span_ids if cited_span_ids is not None else tuple(
        span.span_id for span in spans[:2]
    )
    return {
        "schema_version": "learning-object-candidate.v1",
        "objective": objective,
        "cited_span_ids": list(cited),
        "publication_status": "quarantined_candidate",
    }


def _schema_check(candidate: dict[str, object]) -> CheckResult:
    required_keys = {"schema_version", "objective", "cited_span_ids", "publication_status"}
    objective = candidate.get("objective")
    passed = (
        set(candidate) == required_keys
        and candidate.get("schema_version") == "learning-object-candidate.v1"
        and isinstance(objective, str)
        and len(objective.strip()) >= 10
        and isinstance(candidate.get("cited_span_ids"), list)
        and candidate.get("publication_status") == "quarantined_candidate"
    )
    return CheckResult(
        name="schema",
        status=CheckStatus.PASS if passed else CheckStatus.FAIL,
        code="schema_valid" if passed else "schema_invalid",
        summary=(
            "The candidate skeleton satisfies the quarantine contract."
            if passed
            else "The candidate skeleton does not satisfy the quarantine contract."
        ),
        evidence_refs=(f"candidate:{candidate_hash(candidate)}",),
    )


def _source_binding_check(
    candidate: dict[str, object], spans: tuple[SourceSpan, ...]
) -> CheckResult:
    supplied = {span.span_id: span for span in spans}
    cited_raw = candidate.get("cited_span_ids")
    cited = [str(entry) for entry in cited_raw] if isinstance(cited_raw, list) else []
    hashes_valid = all(span.content_hash == _sha(span.text) for span in spans)
    passed = (
        len(cited) > 0
        and len(cited) == len(set(cited))
        and set(cited) <= set(supplied)
        and hashes_valid
    )
    if not cited:
        code = "no_citation"
    elif len(cited) != len(set(cited)):
        code = "duplicate_citation"
    elif not set(cited) <= set(supplied):
        code = "unknown_citation"
    elif not hashes_valid:
        code = "source_hash_mismatch"
    else:
        code = "exact_source_binding"
    return CheckResult(
        name="source_binding",
        status=CheckStatus.PASS if passed else CheckStatus.FAIL,
        code=code,
        summary=(
            "Every citation resolves to a supplied span whose content hash recomputes exactly."
            if passed
            else "A citation is missing, duplicated, unknown, or bound to altered text."
        ),
        evidence_refs=tuple(f"source:{span.span_id}#{span.content_hash}" for span in spans),
    )


def ingest_course_document(
    text: str,
    *,
    document_title: str,
    objective: str = DEFAULT_OBJECTIVE,
    cited_span_ids: tuple[str, ...] | None = None,
) -> IngestBundle:
    spans = parse_course_document(text, document_title=document_title)
    candidate = candidate_skeleton(spans, objective=objective, cited_span_ids=cited_span_ids)
    exact_hash = candidate_hash(candidate)
    checks = tuple(
        bind_check(
            check,
            object_hash=exact_hash,
            verification_policy=INGEST_VERIFICATION_POLICY,
            verifier_version="1.0.0",
        )
        for check in (_schema_check(candidate), _source_binding_check(candidate, spans))
    )
    verdict = (
        "quarantined"
        if spans and all(check.status is CheckStatus.PASS for check in checks)
        else "rejected"
    )
    return IngestBundle(
        document_title=document_title,
        document_hash=_sha(text),
        spans=spans,
        candidate=candidate,
        candidate_hash=exact_hash,
        checks=checks,
        verdict=verdict,
    )


def write_bundle(bundle: IngestBundle, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = _slug(bundle.document_title)
    target = out_dir / f"{stem}-{bundle.candidate_hash.removeprefix('sha256:')[:8]}.json"
    target.write_text(
        json.dumps(bundle.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return target
