from __future__ import annotations

import json

import pytest

from chalktrace.generation import (
    ManualProposalTrace,
    build_manual_prompt,
    capture_manual_proposal,
    write_manual_proposal_trace,
)
from chalktrace.generation.openai_gateway import (
    COURSE_ARCHITECT_INSTRUCTIONS,
    COURSE_ARCHITECT_USER_PREFIX,
    OpenAIGatewayError,
)
from chalktrace.sample import sample_sources

SPANS = sample_sources()
VALID_ANSWER = json.dumps(
    {
        "title": "Signed motion contrast",
        "objective": "Reason about velocity and acceleration signs along a line.",
        "source_span_ids": ["src_lecture_03_p4", "nasa_bga_newton_accel_def"],
        "target_misconception": "Negative acceleration always means slowing down.",
        "interaction": "Compare a motion track, a velocity graph, and a sign table.",
        "testable_claims": ["Matching signs increase speed."],
    }
)


def test_manual_prompt_carries_the_live_instructions_and_exact_sources() -> None:
    prompt = build_manual_prompt(SPANS)
    assert COURSE_ARCHITECT_INSTRUCTIONS in prompt
    assert COURSE_ARCHITECT_USER_PREFIX in prompt
    # The schema the API enforces via structured output must be stated for the web app.
    assert '"testable_claims"' in prompt
    for span in SPANS:
        assert span.span_id in prompt
        assert span.content_hash in prompt


def test_capture_binds_a_real_answer_to_its_inputs_and_quarantines_it() -> None:
    trace = capture_manual_proposal(VALID_ANSWER, SPANS, model="gpt-5.6-sol")

    assert trace.schema_version == "manual-proposal-trace.v1"
    assert trace.model == "gpt-5.6-sol"
    assert trace.provenance == "chatgpt_app_manual_capture"
    assert trace.evidence_scope == "human_attested_paste_no_provider_response_id"
    assert trace.publication_status == "quarantined_candidate"
    assert trace.prompt_hash.startswith("sha256:")
    assert trace.source_set_hash.startswith("sha256:")
    # The web prompt is not the API prompt, and the artifact records both rather than
    # implying the API path ran.
    assert trace.prompt_hash != trace.api_prompt_hash


def test_manual_trace_never_carries_a_provider_response_id() -> None:
    trace = capture_manual_proposal(VALID_ANSWER, SPANS, model="gpt-5.6-sol")
    written = trace.model_dump(mode="json")

    # The field does not exist, and the artifact says why in place of it.
    assert "provider_response_id" not in written
    assert written["evidence_scope"] == "human_attested_paste_no_provider_response_id"
    # A response identity cannot be smuggled in: the model forbids unknown fields.
    with pytest.raises(ValueError):
        ManualProposalTrace.model_validate({**written, "provider_response_id": "resp_invented"})


def test_capture_rejects_a_citation_the_model_was_never_given() -> None:
    forged = json.loads(VALID_ANSWER)
    forged["source_span_ids"] = ["src_lecture_03_p4", "src_never_supplied"]
    with pytest.raises(OpenAIGatewayError) as error:
        capture_manual_proposal(json.dumps(forged), SPANS, model="gpt-5.6-sol")
    assert error.value.code == "invalid_source_binding"


def test_capture_rejects_duplicate_citations() -> None:
    duplicated = json.loads(VALID_ANSWER)
    duplicated["source_span_ids"] = ["src_lecture_03_p4", "src_lecture_03_p4"]
    with pytest.raises(OpenAIGatewayError) as error:
        capture_manual_proposal(json.dumps(duplicated), SPANS, model="gpt-5.6-sol")
    assert error.value.code == "invalid_source_binding"


def test_capture_rejects_prose_and_schema_violations() -> None:
    with pytest.raises(OpenAIGatewayError) as prose:
        capture_manual_proposal("Sure! Here is a lesson idea.", SPANS, model="gpt-5.6-sol")
    assert prose.value.code == "missing_structured_output"

    incomplete = json.loads(VALID_ANSWER)
    del incomplete["testable_claims"]
    with pytest.raises(OpenAIGatewayError) as invalid:
        capture_manual_proposal(json.dumps(incomplete), SPANS, model="gpt-5.6-sol")
    assert invalid.value.code == "missing_structured_output"


def test_capture_tolerates_a_fenced_paste_from_the_chat_ui() -> None:
    fenced = f"```json\n{VALID_ANSWER}\n```"
    trace = capture_manual_proposal(fenced, SPANS, model="gpt-5.6-sol")
    assert trace.candidate.title == "Signed motion contrast"


def test_written_trace_is_key_free_and_hash_named(tmp_path) -> None:
    trace = capture_manual_proposal(VALID_ANSWER, SPANS, model="gpt-5.6-sol")
    target = write_manual_proposal_trace(trace, tmp_path)

    assert target.name == f"manual-proposal-{trace.candidate_hash.removeprefix('sha256:')[:8]}.json"
    written = json.loads(target.read_text(encoding="utf-8"))
    assert written["candidate_hash"] == trace.candidate_hash
    assert written["publication_status"] == "quarantined_candidate"
    encoded = json.dumps(written).lower()
    assert "api_key" not in encoded
    assert "sk-" not in encoded


def test_a_captured_candidate_cannot_reach_the_published_release() -> None:
    """A pasted proposal is a candidate, never a release: it has no signed seven-check proof."""

    from chalktrace.sample import LESSONS, lesson_proof_card

    trace = capture_manual_proposal(VALID_ANSWER, SPANS, model="gpt-5.6-sol")
    released_hashes = {lesson_proof_card(spec).object_hash for spec in LESSONS}
    assert trace.candidate_hash not in released_hashes
