"""Manually captured model proposals.

Not everyone evaluating ChalkTrace has an API key, and the ChatGPT app has no API response
identity to record. This module accepts a **real** model answer pasted by a human and binds it
to the exact prompt and sources it was given, under the same schema and source-binding rules the
live API gateway enforces.

The artifact it writes is deliberately a *different* type from `LiveProposalTrace`, with its own
schema version and an explicit `provenance` field. An API trace proves the provider returned
this object, because the provider's own response ID is recorded. A manual capture cannot prove
that and does not pretend to: it records a human's attestation that they pasted this model's
answer, and it never invents a `provider_response_id`. Read that distinction as the whole point
of the type split.

What both paths share is the part that protects the learner: a captured candidate is validated
against the same contract and lands quarantined. Only the seven-check release policy publishes.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from chalktrace.contracts.models import SourceSpan
from chalktrace.generation.openai_gateway import (
    COURSE_ARCHITECT_INSTRUCTIONS,
    COURSE_ARCHITECT_USER_PREFIX,
    LiveLessonCandidate,
    OpenAIGatewayError,
    _serialize_untrusted_sources,
)
from chalktrace.verification.gate import candidate_hash

MANUAL_PROMPT_VARIANT: Final[Literal["web_app_with_inlined_schema"]] = "web_app_with_inlined_schema"


class ManualProposalTrace(BaseModel):
    """A human-attested capture of a real model answer, bound to its exact inputs."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["manual-proposal-trace.v1"] = "manual-proposal-trace.v1"
    model: str = Field(min_length=3, max_length=80)
    provenance: Literal["chatgpt_app_manual_capture"] = "chatgpt_app_manual_capture"
    evidence_scope: Literal["human_attested_paste_no_provider_response_id"] = (
        "human_attested_paste_no_provider_response_id"
    )
    prompt_variant: Literal["web_app_with_inlined_schema"] = MANUAL_PROMPT_VARIANT
    prompt_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    api_prompt_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    source_set_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    candidate_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    captured_at: datetime
    publication_status: Literal["quarantined_candidate"] = "quarantined_candidate"
    candidate: LiveLessonCandidate


def build_manual_prompt(spans: tuple[SourceSpan, ...]) -> str:
    """Recreate the exact text a human pastes into the ChatGPT app.

    It is the live gateway's developer instruction and user prefix over the same serialized
    untrusted sources, plus the response schema inlined — the web app has no structured-output
    mode, so the schema the API enforces has to be stated in the prompt instead.
    """

    schema = json.dumps(LiveLessonCandidate.model_json_schema(), indent=2)
    return (
        f"{COURSE_ARCHITECT_INSTRUCTIONS}\n\n"
        "Return ONLY a JSON object that validates against this schema, with no prose, "
        "no code fence, and no answer key:\n\n"
        f"{schema}\n\n"
        f"{COURSE_ARCHITECT_USER_PREFIX}{_serialize_untrusted_sources(spans)}"
    )


def capture_manual_proposal(
    raw_answer: str,
    spans: tuple[SourceSpan, ...],
    *,
    model: str,
) -> ManualProposalTrace:
    """Validate a pasted model answer through the live path's rules and bind it to its inputs.

    Fails closed on the same conditions the API boundary rejects: output that is not
    schema-valid, and citations that are duplicated or name a span the model was never given.
    """

    text = raw_answer.strip()
    if text.startswith("```"):
        # Tolerate a fenced paste; the fence is a chat-UI artifact, not model content.
        lines = [line for line in text.splitlines() if not line.strip().startswith("```")]
        text = "\n".join(lines).strip()
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        raise OpenAIGatewayError(
            "missing_structured_output",
            "The pasted answer is not a JSON object; nothing was captured.",
        ) from exc
    try:
        candidate = LiveLessonCandidate.model_validate(parsed)
    except ValueError as exc:
        raise OpenAIGatewayError(
            "missing_structured_output",
            "The pasted answer does not satisfy the lesson-candidate contract; nothing was captured.",
        ) from exc

    supplied_ids = {span.span_id for span in spans}
    cited_ids = set(candidate.source_span_ids)
    if len(cited_ids) != len(candidate.source_span_ids) or not cited_ids <= supplied_ids:
        raise OpenAIGatewayError(
            "invalid_source_binding",
            "The candidate cited missing or duplicate source regions; nothing was captured.",
        )

    return ManualProposalTrace(
        model=model,
        prompt_hash=candidate_hash(build_manual_prompt(spans)),
        api_prompt_hash=candidate_hash(
            {
                "developer": COURSE_ARCHITECT_INSTRUCTIONS,
                "user_prefix": COURSE_ARCHITECT_USER_PREFIX,
            }
        ),
        source_set_hash=candidate_hash(
            [{"span_id": span.span_id, "content_hash": span.content_hash} for span in spans]
        ),
        candidate_hash=candidate_hash(candidate.model_dump(mode="json")),
        captured_at=datetime.now(timezone.utc),
        candidate=candidate,
    )


def write_manual_proposal_trace(trace: ManualProposalTrace, out_dir: Path) -> Path:
    """Persist a manual capture next to its ingest bundle as a key-free, hash-bound artifact."""

    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / (
        f"manual-proposal-{trace.candidate_hash.removeprefix('sha256:')[:8]}.json"
    )
    target.write_text(
        json.dumps(trace.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return target
