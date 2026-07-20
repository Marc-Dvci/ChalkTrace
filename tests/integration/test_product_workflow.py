from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from chalktrace.api.app import create_app
from chalktrace.config import Settings


def _client(tmp_path: Path) -> TestClient:
    return TestClient(
        create_app(
            Settings(
                _env_file=None,
                database_path=tmp_path / "chalktrace.db",
                signing_key_path=tmp_path / "product-signing-key.pem",
            )
        )
    )


def _register_owner(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "Northstar Academy",
            "display_name": "Ada Educator",
            "email": "ada@example.test",
            "password": "correct horse battery staple",
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["role"] == "owner"


def test_import_review_publish_persist_and_challenge(tmp_path: Path) -> None:
    client = _client(tmp_path)
    _register_owner(client)

    created = client.post(
        "/api/v1/courses",
        json={"title": "Introductory Mechanics", "description": "A source-grounded course."},
    )
    assert created.status_code == 200, created.text
    course_id = created.json()["course_id"]

    uploaded = client.post(
        f"/api/v1/courses/{course_id}/sources",
        files={
            "file": (
                "week-1.md",
                b"# Motion\n\nAcceleration describes how velocity changes over time. It has direction.",
                "text/markdown",
            )
        },
    )
    assert uploaded.status_code == 200, uploaded.text
    assert uploaded.json()["span_count"] >= 1

    drafted = client.post(
        f"/api/v1/courses/{course_id}/drafts", json={"mode": "template"}
    )
    assert drafted.status_code == 200, drafted.text
    draft = drafted.json()
    serialized_draft = json.dumps(draft).casefold()
    assert draft["status"] == "needs_review"
    assert "correct_choice_id" not in serialized_draft
    assert "private_answer" not in serialized_draft
    assert any(check["name"] == "educator_review" for check in draft["checks"])

    evidence_quote = draft["candidate"]["evidence_quotes"][0]["quote"]
    educator_choice = next(
        choice["choice_id"]
        for choice in draft["candidate"]["choices"]
        if choice["text"] == evidence_quote
    )
    reviewed = client.post(
        f"/api/v1/courses/{course_id}/drafts/{draft['draft_id']}/review",
        json={
            "expected_choice_id": educator_choice,
            "notes": "I independently checked the exact quote against the imported source.",
        },
    )
    assert reviewed.status_code == 200, reviewed.text
    assert reviewed.json()["status"] == "approved"
    assert all(check["status"] == "pass" for check in reviewed.json()["checks"])

    published = client.post(
        f"/api/v1/courses/{course_id}/drafts/{draft['draft_id']}/publish"
    )
    assert published.status_code == 200, published.text
    lesson = published.json()
    serialized_lesson = json.dumps(lesson).casefold()
    assert "correct_choice_id" not in serialized_lesson
    assert lesson["proof_card"]["object_hash"] == lesson["object_hash"]
    lesson_id = lesson["published_lesson_id"]

    verified = client.get(f"/api/v1/courses/{course_id}/lessons/{lesson_id}/verify")
    assert verified.status_code == 200
    assert verified.json()["valid"] is True

    challenge = client.post(
        f"/api/v1/courses/{course_id}/lessons/{lesson_id}/challenges",
        json={"reason": "Please recheck whether this quote has enough surrounding context."},
    )
    assert challenge.status_code == 200, challenge.text
    challenge_id = challenge.json()["challenge_id"]
    resolved = client.post(
        f"/api/v1/courses/{course_id}/challenges/{challenge_id}/resolve",
        json={
            "outcome": "resolved",
            "resolution": "The source region was checked and the exact quote remains contextualized.",
        },
    )
    assert resolved.status_code == 200, resolved.text

    restarted = _client(tmp_path)
    login = restarted.post(
        "/api/v1/auth/login",
        json={"email": "ada@example.test", "password": "correct horse battery staple"},
    )
    assert login.status_code == 200, login.text
    courses = restarted.get("/api/v1/courses").json()
    assert [course["course_id"] for course in courses] == [course_id]
    lessons = restarted.get(f"/api/v1/courses/{course_id}/lessons").json()
    assert lessons[0]["published_lesson_id"] == lesson_id
    challenges = restarted.get(f"/api/v1/courses/{course_id}/challenges").json()
    assert challenges[0]["status"] == "resolved"


def test_wrong_review_answer_cannot_approve_or_publish(tmp_path: Path) -> None:
    client = _client(tmp_path)
    _register_owner(client)
    course_id = client.post(
        "/api/v1/courses", json={"title": "Review Boundary", "description": ""}
    ).json()["course_id"]
    client.post(
        f"/api/v1/courses/{course_id}/sources",
        files={
            "file": (
                "source.txt",
                b"A balanced force produces no change in an object's velocity.",
                "text/plain",
            )
        },
    )
    draft = client.post(
        f"/api/v1/courses/{course_id}/drafts", json={"mode": "template"}
    ).json()
    correct_text = draft["candidate"]["evidence_quotes"][0]["quote"]
    wrong_choice = next(
        choice["choice_id"]
        for choice in draft["candidate"]["choices"]
        if choice["text"] != correct_text
    )

    review = client.post(
        f"/api/v1/courses/{course_id}/drafts/{draft['draft_id']}/review",
        json={
            "expected_choice_id": wrong_choice,
            "notes": "This deliberately incorrect review must be rejected by the server.",
        },
    )
    assert review.status_code == 409
    publish = client.post(
        f"/api/v1/courses/{course_id}/drafts/{draft['draft_id']}/publish"
    )
    assert publish.status_code == 409


def test_production_session_cookie_is_secure_and_development_origin_is_not_allowed(
    tmp_path: Path,
) -> None:
    client = TestClient(
        create_app(
            Settings(
                _env_file=None,
                environment="production",
                database_path=tmp_path / "production.db",
                signing_key_path=tmp_path / "production-signing-key.pem",
            )
        )
    )
    response = client.post(
        "/api/v1/auth/register",
        json={
            "organization_name": "Production Academy",
            "display_name": "Production Owner",
            "email": "owner@production.test",
            "password": "a long production passphrase",
        },
    )

    assert response.status_code == 200
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie
    assert "SameSite=strict" in cookie
    assert "Secure" in cookie

    preflight = client.options(
        "/api/v1/courses",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert "access-control-allow-origin" not in preflight.headers
