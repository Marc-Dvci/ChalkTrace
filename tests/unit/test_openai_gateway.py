from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from chalktrace.config import Settings
from chalktrace.generation.openai_gateway import (
    COURSE_ARCHITECT_INSTRUCTIONS,
    COURSE_ARCHITECT_USER_PREFIX,
    LiveLessonCandidate,
    OpenAIGateway,
    OpenAIGatewayError,
    write_proposal_trace,
)
from chalktrace.sample import sample_sources
from chalktrace.verification.gate import candidate_hash


class FakeResponses:
    def __init__(self) -> None:
        self.kwargs: dict[str, Any] = {}

    async def parse(self, **kwargs: Any) -> Any:
        self.kwargs = kwargs
        return SimpleNamespace(
            id="resp_test_123",
            status="completed",
            output=[],
            output_parsed=LiveLessonCandidate(
                title="Signed motion contrast",
                objective="Reason about velocity and acceleration signs.",
                source_span_ids=["src_lecture_03_p4"],
                target_misconception="Negative acceleration always means slowing down.",
                interaction="Compare a motion track, graph, and sign table.",
                testable_claims=["Matching signs increase speed."],
            ),
        )


def test_live_gateway_records_sanitized_exact_trace() -> None:
    responses = FakeResponses()
    client = SimpleNamespace(responses=responses)
    settings = Settings(_env_file=None, OPENAI_API_KEY="test", openai_architect_model="gpt-5.6-sol")
    trace = asyncio.run(OpenAIGateway(settings, client=client).propose_lesson(sample_sources()))

    assert trace.provider_response_id == "resp_test_123"
    assert trace.model == "gpt-5.6-sol"
    assert trace.publication_status == "quarantined_candidate"
    assert trace.candidate_hash == candidate_hash(trace.candidate.model_dump(mode="json"))
    assert trace.source_set_hash == candidate_hash(
        [
            {"span_id": span.span_id, "content_hash": span.content_hash}
            for span in sample_sources()
        ]
    )
    assert responses.kwargs["input"][0]["content"] == COURSE_ARCHITECT_INSTRUCTIONS
    assert responses.kwargs["input"][1]["content"].startswith(COURSE_ARCHITECT_USER_PREFIX)
    assert responses.kwargs["timeout"] == 60.0


class FixedResponses:
    def __init__(self, response: Any) -> None:
        self.response = response

    async def parse(self, **_: Any) -> Any:
        return self.response


class TimeoutResponses:
    async def parse(self, **_: Any) -> Any:
        raise TimeoutError


def _gateway_for(response: Any) -> OpenAIGateway:
    settings = Settings(_env_file=None, OPENAI_API_KEY="test")
    return OpenAIGateway(settings, client=SimpleNamespace(responses=FixedResponses(response)))


def test_live_gateway_fails_closed_on_refusal() -> None:
    response = SimpleNamespace(
        id="resp_refused",
        status="completed",
        output=[SimpleNamespace(content=[SimpleNamespace(type="refusal", refusal="No")])],
        output_parsed=None,
    )
    try:
        asyncio.run(_gateway_for(response).propose_lesson(sample_sources()))
    except OpenAIGatewayError as exc:
        assert exc.code == "provider_refusal"
        assert exc.response_id == "resp_refused"
    else:
        raise AssertionError("A refusal must not produce a candidate")


def test_live_gateway_fails_closed_on_incomplete_response() -> None:
    response = SimpleNamespace(id="resp_incomplete", status="incomplete", output=[], output_parsed=None)
    try:
        asyncio.run(_gateway_for(response).propose_lesson(sample_sources()))
    except OpenAIGatewayError as exc:
        assert exc.code == "incomplete_response"
    else:
        raise AssertionError("An incomplete response must not produce a candidate")


def test_live_gateway_rejects_unknown_source_binding() -> None:
    response = SimpleNamespace(
        id="resp_unknown_source",
        status="completed",
        output=[],
        output_parsed=LiveLessonCandidate(
            title="Signed motion contrast",
            objective="Reason about velocity and acceleration signs.",
            source_span_ids=["src_not_supplied"],
            target_misconception="Negative acceleration always means slowing down.",
            interaction="Compare a motion track, graph, and sign table.",
            testable_claims=["Matching signs increase speed."],
        ),
    )
    try:
        asyncio.run(_gateway_for(response).propose_lesson(sample_sources()))
    except OpenAIGatewayError as exc:
        assert exc.code == "invalid_source_binding"
    else:
        raise AssertionError("Unknown source IDs must be rejected")


def test_written_proposal_trace_is_auditable_and_key_free(tmp_path: Path) -> None:
    responses = FakeResponses()
    client = SimpleNamespace(responses=responses)
    settings = Settings(
        _env_file=None,
        OPENAI_API_KEY="sk-secret-boundary-check-000",
        openai_architect_model="gpt-5.6-sol",
    )
    trace = asyncio.run(OpenAIGateway(settings, client=client).propose_lesson(sample_sources()))

    target = write_proposal_trace(trace, tmp_path)
    assert target.name == f"live-proposal-{trace.candidate_hash.removeprefix('sha256:')[:8]}.json"
    raw = target.read_text(encoding="utf-8")
    assert settings.openai_api_key not in raw
    restored = json.loads(raw)
    assert restored["schema_version"] == "live-proposal-trace.v1"
    assert restored["provider_response_id"] == "resp_test_123"
    assert restored["publication_status"] == "quarantined_candidate"
    assert restored["candidate_hash"] == trace.candidate_hash
    rewritten = write_proposal_trace(trace, tmp_path)
    assert rewritten == target


def test_live_gateway_maps_timeout_to_stable_failure() -> None:
    settings = Settings(_env_file=None, OPENAI_API_KEY="test")
    gateway = OpenAIGateway(
        settings,
        client=SimpleNamespace(responses=TimeoutResponses()),
    )
    try:
        asyncio.run(gateway.propose_lesson(sample_sources()))
    except OpenAIGatewayError as exc:
        assert exc.code == "provider_timeout"
        assert "timed out" in str(exc)
    else:
        raise AssertionError("A timeout must fail closed")
