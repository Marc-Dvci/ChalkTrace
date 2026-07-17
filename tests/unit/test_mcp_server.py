from __future__ import annotations

import asyncio
import importlib
import json

from chalktrace.api.app import DemoStore, _project_demo_for_session
from chalktrace.mcp import build_mcp_server

mcp_server_module = importlib.import_module("chalktrace.mcp.server")


def test_mcp_exposes_only_narrow_annotated_tools() -> None:
    tools = asyncio.run(build_mcp_server().list_tools())
    by_name = {tool.name: tool for tool in tools}
    assert set(by_name) == {
        "search_course_evidence",
        "get_verified_activity",
        "submit_attempt",
        "get_next_hint",
        "explain_decision",
        "challenge_claim",
        "verify_proof_card",
    }
    assert by_name["search_course_evidence"].annotations is not None
    assert by_name["search_course_evidence"].annotations.readOnlyHint is True
    assert by_name["submit_attempt"].annotations is not None
    assert by_name["submit_attempt"].annotations.openWorldHint is False
    assert by_name["challenge_claim"].annotations is not None
    assert by_name["challenge_claim"].annotations.destructiveHint is True


def test_activity_and_attempt_outputs_never_expose_private_answer_fields() -> None:
    server = build_mcp_server()
    activity = asyncio.run(server.call_tool("get_verified_activity", {}))
    attempt = asyncio.run(
        server.call_tool(
            "submit_attempt",
            {
                "session_id": "mcp_session_12345",
                "item_id": "item_motion_sign_accepted_v3",
                "choice_id": "c_slow",
            },
        )
    )
    encoded = json.dumps([activity, attempt], default=str).lower()
    assert "correct_choice_id" not in encoded
    assert "canonical_answer" not in encoded
    assert "private_rationale" not in encoded
    assert "mcp_session_12345" not in encoded


def test_mcp_learning_delivery_fails_closed_on_stale_release_evidence(monkeypatch) -> None:
    monkeypatch.setattr(mcp_server_module, "sample_release_is_publishable", lambda: False)
    server = build_mcp_server()
    activity = asyncio.run(server.call_tool("get_verified_activity", {}))
    attempt = asyncio.run(
        server.call_tool(
            "submit_attempt",
            {
                "session_id": "mcp_session_12345",
                "item_id": "item_motion_sign_accepted_v3",
                "choice_id": "c_slow",
            },
        )
    )
    hint = asyncio.run(
        server.call_tool(
            "get_next_hint",
            {"session_id": "mcp_session_12345", "item_id": "item_motion_sign_accepted_v3"},
        )
    )
    assert all(
        "publication_evidence_missing_or_stale" in json.dumps(result, default=str)
        for result in (activity, attempt, hint)
    )


def test_search_tool_returns_abstention_and_lineage_contract() -> None:
    result = asyncio.run(
        build_mcp_server().call_tool(
            "search_course_evidence", {"query": "velocity acceleration signed changes"}
        )
    )
    encoded = json.dumps(result, default=str)
    assert "model_scores_authoritative" in encoded
    assert "source_span_id" in encoded


def test_challenge_withdrawal_persists_across_mcp_tools() -> None:
    server = build_mcp_server()
    session_id = "mcp_withdrawal_12345"
    challenge = asyncio.run(
        server.call_tool(
            "challenge_claim",
            {
                "session_id": session_id,
                "target_id": "claim_exam_frequency",
                "reason": "The cited source does not establish Midterm 2 frequency.",
            },
        )
    )
    decision = asyncio.run(
        server.call_tool(
            "explain_decision",
            {"session_id": session_id, "activity_id": "activity_graph_transfer"},
        )
    )
    encoded_challenge = json.dumps(challenge, default=str)
    encoded_decision = json.dumps(decision, default=str)
    assert '"status": "withdrawn"' in encoded_challenge
    assert "unsupported_assessment_signal_removed" in encoded_decision
    assert '"assessment_frequency_weight": 0.0' in encoded_decision
    assert '"selected_activity_id": "activity_graph_transfer"' in encoded_decision


def test_mcp_challenge_updates_the_shared_browser_projection() -> None:
    store = DemoStore(max_sessions=8)
    server = build_mcp_server(challenge_store=store)
    session_id = "shared_browser_12345"
    asyncio.run(
        server.call_tool(
            "challenge_claim",
            {
                "session_id": session_id,
                "target_id": "claim_exam_frequency",
                "reason": "The cited quiz does not support Midterm 2 frequency.",
            },
        )
    )

    projection = _project_demo_for_session(store, session_id)
    claim = next(item for item in projection.assessment_claims if item.claim_id == "claim_exam_frequency")
    assert claim.status == "withdrawn"
    assert projection.plan_revision == 2


def test_mcp_hint_state_is_lru_bounded() -> None:
    server = build_mcp_server(max_sessions=1)
    first = asyncio.run(
        server.call_tool(
            "get_next_hint",
            {"session_id": "bounded_first_123", "item_id": "item_motion_sign_accepted_v3"},
        )
    )
    asyncio.run(
        server.call_tool(
            "get_next_hint",
            {"session_id": "bounded_second_12", "item_id": "item_motion_sign_accepted_v3"},
        )
    )
    restarted = asyncio.run(
        server.call_tool(
            "get_next_hint",
            {"session_id": "bounded_first_123", "item_id": "item_motion_sign_accepted_v3"},
        )
    )
    assert '"stage": "orient"' in json.dumps(first, default=str)
    assert '"stage": "orient"' in json.dumps(restarted, default=str)
