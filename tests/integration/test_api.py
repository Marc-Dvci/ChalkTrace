from __future__ import annotations

import importlib
import json

import pytest
from fastapi.testclient import TestClient

from chalktrace.api.app import create_app
from chalktrace.config import Settings
from chalktrace.learning import DecisionCard, verify_decision_card
from chalktrace.models import LocalRuntimeDiagnostic, ModelRegistry
from chalktrace.models.contracts import ArtifactDiagnostic

client = TestClient(create_app())
api_app_module = importlib.import_module("chalktrace.api.app")
sample_module = importlib.import_module("chalktrace.sample")
SESSION = "product_test_123456"
ITEM = "item_motion_sign_accepted_v3"


def _make_external_artifact_available(monkeypatch) -> None:
    monkeypatch.setattr(
        ModelRegistry,
        "artifact_diagnostic",
        lambda _self, model_id, *, verify_digest: ArtifactDiagnostic(
            model_id=model_id,
            path="external-test-fixture.gguf",
            exists=True,
            size_matches=True,
            digest_checked=verify_digest,
            digest_matches=True if verify_digest else None,
            usable=True,
            status="artifact_verified" if verify_digest else "artifact_identity_pending_full_digest",
        ),
    )


def test_health_and_attestation() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["proof_attested"] is True
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert response.headers["cache-control"] == "no-store"


def test_learning_delivery_fails_closed_when_release_evidence_is_stale(monkeypatch) -> None:
    monkeypatch.setattr(api_app_module, "sample_release_is_publishable", lambda: False)
    assert client.get("/api/v1/demo").status_code == 503
    assert client.post(
        "/api/v1/attempts",
        json={"session_id": SESSION, "item_id": ITEM, "choice_id": "c_slow"},
    ).status_code == 503
    assert client.post(
        "/api/v1/hints/next",
        json={"session_id": SESSION, "item_id": ITEM},
    ).status_code == 503


def test_missing_runtime_proof_evidence_fails_closed_without_500(monkeypatch) -> None:
    def missing_checks(_spec):
        raise FileNotFoundError("bound evidence missing")

    monkeypatch.setattr(sample_module, "lesson_checks", missing_checks)
    health = client.get("/health")
    proof = client.get("/api/v1/proof-card/verify")
    assert health.status_code == 200
    assert health.json()["proof_attested"] is False
    assert proof.status_code == 200
    assert proof.json()["valid"] is False


def test_only_explicit_public_get_projections_are_cacheable() -> None:
    demo = client.get("/api/v1/demo")
    proof = client.get("/api/v1/proof-card/verify")
    assert demo.headers["cache-control"] == "public, max-age=0, must-revalidate"
    assert proof.headers["cache-control"] == "public, max-age=0, must-revalidate"
    assert proof.json()["proof_id"] == demo.json()["proof_card"]["proof_id"]
    assert proof.json()["object_hash"] == demo.json()["proof_card"]["object_hash"]
    assert proof.json()["verification_policy"] == demo.json()["proof_card"]["verification_policy"]
    attempt = client.post(
        "/api/v1/attempts",
        json={"session_id": SESSION, "item_id": ITEM, "choice_id": "c_slow"},
    )
    assert attempt.headers["cache-control"] == "no-store"


def test_model_plane_exposes_local_boundary_without_filesystem_path(
    monkeypatch,
) -> None:
    _make_external_artifact_available(monkeypatch)
    monkeypatch.setattr(
        api_app_module,
        "probe_openai_compatible_runtime",
        lambda *args, **kwargs: LocalRuntimeDiagnostic(
            reachable=True,
            model_loaded=True,
            expected_model_loaded=True,
            ready=True,
            status="runtime_ready_exact_model",
            latency_ms=1.0,
        ),
    )
    response = client.get("/api/v1/model-plane")
    assert response.status_code == 200
    body = response.json()
    assert body["processing_label"] == "Local model ready"
    assert body["runtime"]["expected_model_loaded"] is True
    assert body["privacy_mode"] == "local_only"
    assert body["reasoning_trace_policy"] == "disabled_and_fail_closed"
    assert body["authority"] == "candidate_generation_only"
    assert "path" not in json.dumps(body).lower()


def test_model_plane_distinguishes_artifact_from_unloaded_runtime(monkeypatch) -> None:
    _make_external_artifact_available(monkeypatch)
    monkeypatch.setattr(
        api_app_module,
        "probe_openai_compatible_runtime",
        lambda *args, **kwargs: LocalRuntimeDiagnostic(
            reachable=True,
            model_loaded=False,
            expected_model_loaded=False,
            ready=False,
            status="runtime_reachable_model_not_loaded",
            latency_ms=1.0,
        ),
    )
    body = client.get("/api/v1/model-plane").json()
    assert body["route_available"] is False
    assert body["artifact_route_available"] is True
    assert body["processing_label"] == "Local model unavailable"


def test_mcp_endpoint_is_disabled_by_default() -> None:
    response = client.get("/mcp", follow_redirects=False)
    assert response.status_code == 404
    assert response.json()["detail"] == "MCP is disabled"


def test_enabled_production_mcp_requires_its_exact_token(monkeypatch) -> None:
    monkeypatch.setattr(
        api_app_module,
        "get_settings",
        lambda: Settings(environment="production", mcp_enabled=True, mcp_token="product-mcp-token"),
    )
    guarded = TestClient(create_app())
    assert guarded.get("/mcp", follow_redirects=False).status_code == 403
    allowed = guarded.get(
        "/mcp",
        headers={"X-ChalkTrace-MCP-Token": "product-mcp-token"},
        follow_redirects=False,
    )
    assert allowed.status_code == 307
    assert allowed.headers["location"] == "/mcp/"


def test_enabled_production_mcp_fails_closed_without_token(monkeypatch) -> None:
    monkeypatch.setattr(
        api_app_module,
        "get_settings",
        lambda: Settings(environment="production", mcp_enabled=True, mcp_token=None),
    )
    with pytest.raises(RuntimeError, match="CHALKTRACE_MCP_TOKEN"):
        create_app()


def test_teach_back_is_deterministic_grounded_and_does_not_echo_session_id() -> None:
    response = client.post(
        "/api/v1/teach-back",
        json={
            "session_id": SESSION,
            "media_kind": "voice",
            "derived_text": "Negative acceleration always means slowing down.",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["processed_locally"] is True
    assert body["raw_retention"] == "raw_media_not_received"
    assert body["claims"][0]["status"] == "misconception"
    assert body["learner_pseudonym"] != SESSION
    assert SESSION not in response.text


def test_evidence_search_abstains_on_unrelated_material() -> None:
    response = client.get(
        "/api/v1/evidence/search",
        params={"query": "medieval mitochondria protein castle"},
    )
    assert response.status_code == 200
    assert response.json()["abstain"] is True


def test_educator_impact_and_transparency_proofs_are_publicly_inspectable() -> None:
    audit = client.get("/api/v1/educator/course-audit")
    assert audit.status_code == 200
    assert "assessment_blueprint.v1" in audit.json()["withdrawn_object_ids"]
    assert audit.json()["impact_preview"]["reverify_ids"]

    transparency = client.get("/api/v1/transparency/checkpoint")
    assert transparency.status_code == 200
    assert transparency.json()["checkpoint_valid"] is True
    assert transparency.json()["inclusion_valid"] is True
    encoded = transparency.text.lower()
    assert "canonical_answer" not in encoded
    assert "private_rationale" not in encoded


def test_public_demo_contains_no_private_answer_fields() -> None:
    response = client.get("/api/v1/demo")
    assert response.status_code == 200
    payload = json.dumps(response.json()).lower()
    assert "correct_choice_id" not in payload
    assert "canonical_answer" not in payload
    assert "private_rationale" not in payload
    assert "private_oracle_result" not in payload
    rejections = response.json()["rejections"]
    assert all(item["candidate_hash"].startswith("sha256:") for item in rejections)
    assert all(item["evidence_hash"].startswith("sha256:") for item in rejections)
    assert all(item["evidence_refs"] for item in rejections)
    assert all(item["public_excerpt"] and item["redaction_reason"] for item in rejections)
    assert all(item["blocking_check"]["status"] == "fail" for item in rejections)
    assert all(item["blocking_check"]["candidate_hash"] == item["candidate_hash"] for item in rejections)
    assert all(item["blocking_check"]["evidence_hash"] == item["evidence_hash"] for item in rejections)
    assert all(item["counterexample_id"] and item["counterexample_summary"] for item in rejections)


def test_wrong_answer_maps_misconception_without_revealing_key() -> None:
    response = client.post(
        "/api/v1/attempts",
        json={"session_id": SESSION, "item_id": ITEM, "choice_id": "c_slow"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["correct"] is False
    assert body["label"] == "productive_error"
    assert body["misconception_id"] == "mis_negative_accel_means_slower"
    assert "correct_choice" not in json.dumps(body).lower()
    evidence = body["misconception_evidence"]
    assert evidence["documented_family"] == "Acceleration direction conflated with speed change"
    assert evidence["citation"]["doi"] == "10.1119/1.12525"
    assert evidence["citation"]["url"] == "https://doi.org/10.1119/1.12525"
    assert evidence["evidence_scope"] == "documents_the_misconception_family_not_this_item"
    assert "misconception_repair" in body["decision_trace"]["reason_codes"]
    assert body["learning_twin"]["authority"] == "estimate_only"
    assert body["learning_twin"]["probability"]["lower_95"] < body["learning_twin"]["probability"]["upper_95"]
    card = DecisionCard.model_validate(body["decision_card"])
    assert verify_decision_card(card)
    assert card.learner_pseudonym != SESSION
    rejected = next(item for item in card.alternatives if item.activity_id == "activity_unverified")
    assert rejected.eligible is False
    assert "not_verified" in rejected.reason_codes


def test_worked_solution_does_not_inflate_twin() -> None:
    session = "product_assisted_123456"
    client.post("/api/v1/demo/reset", json={"session_id": session})
    for _ in range(4):
        response = client.post(
            "/api/v1/hints/next", json={"session_id": session, "item_id": ITEM}
        )
        assert response.status_code == 200
    assisted = client.post(
        "/api/v1/attempts",
        json={"session_id": session, "item_id": ITEM, "choice_id": "c_speed_up"},
    )
    assert assisted.status_code == 200
    assert assisted.json()["label"] == "assisted_correct"
    assert assisted.json()["learning_twin"]["observations"] == 8


def test_hint_state_cannot_skip() -> None:
    client.post("/api/v1/demo/reset", json={"session_id": SESSION})
    stages = []
    for _ in range(4):
        response = client.post(
            "/api/v1/hints/next", json={"session_id": SESSION, "item_id": ITEM}
        )
        assert response.status_code == 200
        stages.append(response.json()["stage"])
    assert stages == ["orient", "principle", "next_step", "worked_solution"]
    assert "grows" not in client.post(
        "/api/v1/demo/reset", json={"session_id": SESSION}
    ).text


def test_challenge_can_withdraw_unsupported_assessment_claim() -> None:
    session = "product_withdrawal_123456"
    response = client.post(
        "/api/v1/challenges",
        json={
            "session_id": session,
            "target_id": "claim_exam_frequency",
            "reason": "The source does not establish exam frequency.",
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "withdrawn"
    assert response.json()["cache_revoked"] is True
    assert response.json()["execution_mode"] == "deterministic_demo"
    assert response.json()["model_used"] is False
    assert "gpt_5_6" not in response.json()["checks_run"]
    assert response.json()["reason_digest"].startswith("sha256:")
    assert response.json()["revoked_cache_paths"] == ["/api/v1/demo"]
    assert response.json()["dependency_changes"]
    assert {check["name"] for check in response.json()["check_results"]} == {
        "source_entailment",
        "assessment_inventory",
    }
    assert all(check["status"] == "fail" for check in response.json()["check_results"])

    projected = client.get("/api/v1/demo", params={"session_id": session})
    assert projected.status_code == 200
    assert projected.headers["cache-control"] == "no-store"
    body = projected.json()
    claim = next(item for item in body["assessment_claims"] if item["claim_id"] == "claim_exam_frequency")
    assert claim["status"] == "withdrawn"
    assert claim["planning_weight"] == 0
    assert "unsupported assessment-frequency signal was removed" in body["next_activity"]["reason"]
    assert body["next_activity"]["activity_id"] == "activity_graph_transfer"
    assert body["plan_revision"] == response.json()["state_version"]

    revised_attempt = client.post(
        "/api/v1/attempts",
        json={"session_id": session, "item_id": ITEM, "choice_id": "c_slow"},
    )
    assert revised_attempt.status_code == 200
    assert revised_attempt.json()["decision_card"]["selected_activity_id"] == "activity_graph_transfer"

    client.post("/api/v1/demo/reset", json={"session_id": session})
    after_reset = client.get("/api/v1/demo", params={"session_id": session}).json()
    assert "claim_exam_frequency" in after_reset["withdrawn_target_ids"]


def test_unrelated_challenge_escalates_without_mutating_session() -> None:
    session = "product_escalation_123456"
    response = client.post(
        "/api/v1/challenges",
        json={
            "session_id": session,
            "target_id": "claim_exam_frequency",
            "reason": "I dislike the color palette used here.",
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "escalated"
    assert response.json()["cache_revoked"] is False
    assert response.json()["check_results"][0]["code"] == "reason_needs_human_triage"
    projected = client.get("/api/v1/demo", params={"session_id": session}).json()
    assert "claim_exam_frequency" not in projected["withdrawn_target_ids"]


def test_visible_decision_trace_matches_signed_decision_card() -> None:
    response = client.post(
        "/api/v1/attempts",
        json={"session_id": "product_consistency_123", "item_id": ITEM, "choice_id": "c_slow"},
    )
    assert response.status_code == 200
    body = response.json()
    selected_id = body["decision_card"]["selected_activity_id"]
    selected = next(
        candidate
        for candidate in body["decision_card"]["alternatives"]
        if candidate["activity_id"] == selected_id
    )
    assert body["next_activity_id"] == selected_id
    assert body["decision_trace"]["predicted_p_correct"] == selected["predicted_success"]
    assert body["decision_trace"]["reason_codes"] == body["decision_card"][
        "selected_reason_codes"
    ]


def test_live_build_is_not_exposed_by_default() -> None:
    response = client.post("/api/v1/build/live", json={"concept_id": "con_sign_reasoning"})
    assert response.status_code == 404


def test_enabled_live_build_requires_authorization(monkeypatch) -> None:
    monkeypatch.setattr(
        api_app_module,
        "get_settings",
        lambda: Settings(
            _env_file=None,
            OPENAI_API_KEY="test-key",
            live_build_enabled=True,
            live_build_token="test-build-token",
        ),
    )
    protected_client = TestClient(create_app())
    response = protected_client.post(
        "/api/v1/build/live", json={"concept_id": "con_sign_reasoning"}
    )
    assert response.status_code == 403


def test_unknown_choice_is_rejected() -> None:
    response = client.post(
        "/api/v1/attempts",
        json={"session_id": SESSION, "item_id": ITEM, "choice_id": "forged"},
    )
    assert response.status_code == 422


def test_every_released_lesson_ships_its_own_verified_proof() -> None:
    body = client.get("/api/v1/demo").json()
    lessons = body["lessons"]
    assert [lesson["lesson_id"] for lesson in lessons] == [
        "lesson_sign_contrast",
        "lesson_graph_transfer",
        "lesson_accel_definition",
    ]
    object_hashes = {lesson["proof_card"]["object_hash"] for lesson in lessons}
    assert len(object_hashes) == len(lessons)
    for lesson in lessons:
        card = lesson["proof_card"]
        assert len(card["checks"]) == 7
        assert all(check["status"] == "pass" for check in card["checks"])
        assert all(check["candidate_hash"] == card["object_hash"] for check in card["checks"])
        assert card["attestation"]["algorithm"] == "ed25519"
        assert set(lesson["item"]["source_span_ids"]) <= set(card["source_span_ids"])
    assert "correct_choice_id" not in json.dumps(lessons).lower()


def test_each_lesson_grades_and_diagnoses_on_its_own_item() -> None:
    session = "product_lessons_123456"
    cases = (
        ("item_graph_transfer_accepted_v1", "c_backward", "mis_graph_read_as_position"),
        ("item_accel_definition_accepted_v1", "c_pos_two", "mis_speeding_up_means_positive_accel"),
    )
    for item_id, wrong_choice, expected_misconception in cases:
        response = client.post(
            "/api/v1/attempts",
            json={"session_id": session, "item_id": item_id, "choice_id": wrong_choice},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["correct"] is False
        assert body["label"] == "productive_error"
        assert body["misconception_id"] == expected_misconception
        assert "correct_choice" not in json.dumps(body).lower()


def test_a_lesson_cannot_be_graded_with_another_lessons_choice() -> None:
    response = client.post(
        "/api/v1/attempts",
        json={
            "session_id": SESSION,
            "item_id": "item_graph_transfer_accepted_v1",
            "choice_id": "c_speed_up",
        },
    )
    assert response.status_code == 422


def test_hint_ladders_are_independent_per_lesson() -> None:
    session = "product_ladders_123456"
    client.post("/api/v1/demo/reset", json={"session_id": session})
    first = client.post(
        "/api/v1/hints/next", json={"session_id": session, "item_id": ITEM}
    ).json()
    second = client.post(
        "/api/v1/hints/next",
        json={"session_id": session, "item_id": "item_graph_transfer_accepted_v1"},
    ).json()
    assert first["stage"] == "orient"
    assert second["stage"] == "orient"
    assert first["content"] != second["content"]
    assert first["answer_may_be_revealed"] is False
    assert second["answer_may_be_revealed"] is False


def test_any_released_lesson_can_be_challenged_and_is_upheld_on_current_evidence() -> None:
    response = client.post(
        "/api/v1/challenges",
        json={
            "session_id": "product_lesson_challenge_1",
            "target_id": "item_accel_definition_accepted_v1",
            "reason": "The cited source may not support this computation.",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "upheld"
    assert set(body["checks_run"]) == {
        "source_support",
        "executable_correctness",
        "adversarial_solve",
    }
    assert all(check["status"] == "pass" for check in body["check_results"])
