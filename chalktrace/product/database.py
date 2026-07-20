from __future__ import annotations

import json
import re
import sqlite3
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal, cast

from chalktrace.product.auth import session_token_digest
from chalktrace.product.contracts import AuthContext

Role = Literal["owner", "educator", "learner"]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex}"


def _slug(value: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
    return normalized[:48] or "workspace"


def _required_text(value: str, label: str, *, minimum: int = 1) -> str:
    normalized = value.strip()
    if len(normalized) < minimum:
        raise ValueError(f"{label} must contain at least {minimum} non-whitespace characters")
    return normalized


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS organizations (
    organization_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    slug TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    display_name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS memberships (
    organization_id TEXT NOT NULL REFERENCES organizations(organization_id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK(role IN ('owner', 'educator', 'learner')),
    created_at TEXT NOT NULL,
    PRIMARY KEY (organization_id, user_id)
);

CREATE TABLE IF NOT EXISTS sessions (
    token_digest TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    organization_id TEXT NOT NULL REFERENCES organizations(organization_id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_expiry ON sessions(expires_at);

CREATE TABLE IF NOT EXISTS invitations (
    invitation_id TEXT PRIMARY KEY,
    organization_id TEXT NOT NULL REFERENCES organizations(organization_id) ON DELETE CASCADE,
    course_id TEXT REFERENCES courses(course_id) ON DELETE CASCADE,
    code_digest TEXT NOT NULL UNIQUE,
    role TEXT NOT NULL CHECK(role IN ('educator', 'learner')),
    created_by TEXT NOT NULL REFERENCES users(user_id),
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    max_uses INTEGER NOT NULL CHECK(max_uses > 0),
    uses INTEGER NOT NULL DEFAULT 0 CHECK(uses >= 0)
);

CREATE TABLE IF NOT EXISTS courses (
    course_id TEXT PRIMARY KEY,
    organization_id TEXT NOT NULL REFERENCES organizations(organization_id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    created_by TEXT NOT NULL REFERENCES users(user_id),
    created_at TEXT NOT NULL,
    archived_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_courses_org ON courses(organization_id);

CREATE TABLE IF NOT EXISTS course_memberships (
    course_id TEXT NOT NULL REFERENCES courses(course_id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK(role IN ('owner', 'educator', 'learner')),
    created_at TEXT NOT NULL,
    PRIMARY KEY (course_id, user_id)
);

CREATE TABLE IF NOT EXISTS source_documents (
    document_id TEXT PRIMARY KEY,
    course_id TEXT NOT NULL REFERENCES courses(course_id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    media_type TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    extracted_characters INTEGER NOT NULL,
    created_by TEXT NOT NULL REFERENCES users(user_id),
    created_at TEXT NOT NULL,
    UNIQUE(course_id, content_hash)
);

CREATE TABLE IF NOT EXISTS source_spans (
    span_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES source_documents(document_id) ON DELETE CASCADE,
    course_id TEXT NOT NULL REFERENCES courses(course_id) ON DELETE CASCADE,
    ordinal INTEGER NOT NULL,
    locator TEXT NOT NULL,
    text TEXT NOT NULL,
    media_type TEXT NOT NULL,
    confidence REAL NOT NULL,
    content_hash TEXT NOT NULL,
    UNIQUE(document_id, ordinal)
);
CREATE INDEX IF NOT EXISTS idx_spans_course ON source_spans(course_id);

CREATE TABLE IF NOT EXISTS lesson_drafts (
    draft_id TEXT PRIMARY KEY,
    course_id TEXT NOT NULL REFERENCES courses(course_id) ON DELETE CASCADE,
    candidate_json TEXT NOT NULL,
    candidate_hash TEXT NOT NULL,
    private_answer_json TEXT NOT NULL,
    checks_json TEXT NOT NULL,
    verification_policy TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('needs_review', 'blocked', 'approved', 'published', 'rejected')),
    model_id TEXT,
    provider_response_id TEXT,
    created_by TEXT NOT NULL REFERENCES users(user_id),
    created_at TEXT NOT NULL,
    reviewed_by TEXT REFERENCES users(user_id),
    reviewed_at TEXT,
    review_notes TEXT,
    UNIQUE(course_id, candidate_hash)
);
CREATE INDEX IF NOT EXISTS idx_drafts_course ON lesson_drafts(course_id, status);

CREATE TABLE IF NOT EXISTS published_lessons (
    published_lesson_id TEXT PRIMARY KEY,
    course_id TEXT NOT NULL REFERENCES courses(course_id) ON DELETE CASCADE,
    draft_id TEXT NOT NULL UNIQUE REFERENCES lesson_drafts(draft_id) ON DELETE RESTRICT,
    candidate_json TEXT NOT NULL,
    object_hash TEXT NOT NULL,
    proof_json TEXT NOT NULL,
    published_by TEXT NOT NULL REFERENCES users(user_id),
    published_at TEXT NOT NULL,
    withdrawn_at TEXT,
    UNIQUE(course_id, object_hash)
);
CREATE INDEX IF NOT EXISTS idx_published_course ON published_lessons(course_id, withdrawn_at);

CREATE TABLE IF NOT EXISTS attempts (
    attempt_id TEXT PRIMARY KEY,
    published_lesson_id TEXT NOT NULL REFERENCES published_lessons(published_lesson_id),
    user_id TEXT NOT NULL REFERENCES users(user_id),
    submitted_choice_id TEXT NOT NULL,
    correct INTEGER NOT NULL CHECK(correct IN (0, 1)),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS challenge_events (
    challenge_id TEXT PRIMARY KEY,
    course_id TEXT NOT NULL REFERENCES courses(course_id) ON DELETE CASCADE,
    target_id TEXT NOT NULL,
    user_id TEXT NOT NULL REFERENCES users(user_id),
    reason_digest TEXT NOT NULL,
    reason_text TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('open', 'resolved', 'withdrawn', 'rejected')),
    resolution TEXT,
    created_at TEXT NOT NULL,
    resolved_at TEXT
);

CREATE TABLE IF NOT EXISTS audit_events (
    event_id TEXT PRIMARY KEY,
    organization_id TEXT NOT NULL REFERENCES organizations(organization_id) ON DELETE CASCADE,
    actor_user_id TEXT REFERENCES users(user_id),
    event_type TEXT NOT NULL,
    object_type TEXT NOT NULL,
    object_id TEXT NOT NULL,
    metadata_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS demo_session_state (
    session_id TEXT PRIMARY KEY,
    state_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


class ProductDatabase:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=10, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 10000")
        connection.execute("PRAGMA journal_mode = WAL")
        return connection

    def initialize(self) -> None:
        with self.connection() as connection:
            connection.executescript(SCHEMA)

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _audit(
        self,
        connection: sqlite3.Connection,
        *,
        organization_id: str,
        actor_user_id: str | None,
        event_type: str,
        object_type: str,
        object_id: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        connection.execute(
            "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                new_id("evt"),
                organization_id,
                actor_user_id,
                event_type,
                object_type,
                object_id,
                json.dumps(metadata or {}, sort_keys=True, separators=(",", ":")),
                utc_now(),
            ),
        )

    def create_owner(
        self,
        *,
        organization_name: str,
        email: str,
        display_name: str,
        password_hash: str,
    ) -> tuple[str, str]:
        organization_name = _required_text(organization_name, "Organization name", minimum=2)
        display_name = _required_text(display_name, "Display name", minimum=2)
        email = _required_text(email, "Email", minimum=5).casefold()
        organization_id = new_id("org")
        user_id = new_id("usr")
        base_slug = _slug(organization_name)
        now = utc_now()
        with self.transaction() as connection:
            if connection.execute(
                "SELECT 1 FROM users WHERE email = ? COLLATE NOCASE", (email.strip(),)
            ).fetchone():
                raise ValueError("An account already exists for this email")
            slug = base_slug
            suffix = 1
            while connection.execute(
                "SELECT 1 FROM organizations WHERE slug = ?", (slug,)
            ).fetchone():
                suffix += 1
                slug = f"{base_slug[:42]}-{suffix}"
            connection.execute(
                "INSERT INTO organizations VALUES (?, ?, ?, ?)",
                (organization_id, organization_name.strip(), slug, now),
            )
            connection.execute(
                "INSERT INTO users VALUES (?, ?, ?, ?, ?)",
                (user_id, email, display_name, password_hash, now),
            )
            connection.execute(
                "INSERT INTO memberships VALUES (?, ?, 'owner', ?)",
                (organization_id, user_id, now),
            )
            self._audit(
                connection,
                organization_id=organization_id,
                actor_user_id=user_id,
                event_type="organization.created",
                object_type="organization",
                object_id=organization_id,
            )
        return organization_id, user_id

    def credentials(self, email: str) -> sqlite3.Row | None:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT user_id, email, display_name, password_hash FROM users WHERE email = ? COLLATE NOCASE",
                (email.strip(),),
            ).fetchone()
        return cast(sqlite3.Row | None, row)

    def create_user(self, *, email: str, display_name: str, password_hash: str) -> str:
        email = _required_text(email, "Email", minimum=5).casefold()
        display_name = _required_text(display_name, "Display name", minimum=2)
        user_id = new_id("usr")
        with self.transaction() as connection:
            if connection.execute(
                "SELECT 1 FROM users WHERE email = ? COLLATE NOCASE", (email.strip(),)
            ).fetchone():
                raise ValueError("An account already exists for this email")
            connection.execute(
                "INSERT INTO users VALUES (?, ?, ?, ?, ?)",
                (
                    user_id,
                    email,
                    display_name,
                    password_hash,
                    utc_now(),
                ),
            )
        return user_id

    def create_invited_user(
        self,
        *,
        email: str,
        display_name: str,
        password_hash: str,
        code_digest: str,
    ) -> tuple[str, str]:
        email = _required_text(email, "Email", minimum=5).casefold()
        display_name = _required_text(display_name, "Display name", minimum=2)
        user_id = new_id("usr")
        with self.transaction() as connection:
            if connection.execute(
                "SELECT 1 FROM users WHERE email = ? COLLATE NOCASE", (email.strip(),)
            ).fetchone():
                raise ValueError("An account already exists for this email")
            invitation = connection.execute(
                """
                SELECT * FROM invitations
                WHERE code_digest = ? AND expires_at > ? AND uses < max_uses
                """,
                (code_digest, utc_now()),
            ).fetchone()
            if not invitation:
                raise ValueError("Invitation is invalid or expired")
            now = utc_now()
            connection.execute(
                "INSERT INTO users VALUES (?, ?, ?, ?, ?)",
                (user_id, email, display_name, password_hash, now),
            )
            connection.execute(
                "INSERT INTO memberships VALUES (?, ?, ?, ?)",
                (invitation["organization_id"], user_id, invitation["role"], now),
            )
            if invitation["course_id"]:
                connection.execute(
                    "INSERT INTO course_memberships VALUES (?, ?, ?, ?)",
                    (invitation["course_id"], user_id, invitation["role"], now),
                )
            connection.execute(
                "UPDATE invitations SET uses = uses + 1 WHERE invitation_id = ?",
                (invitation["invitation_id"],),
            )
        return str(invitation["organization_id"]), user_id

    def first_membership(self, user_id: str, organization_slug: str | None = None) -> sqlite3.Row | None:
        query = """
            SELECT m.organization_id, m.role, o.name, o.slug
            FROM memberships m JOIN organizations o USING (organization_id)
            WHERE m.user_id = ?
        """
        parameters: tuple[Any, ...] = (user_id,)
        if organization_slug:
            query += " AND o.slug = ?"
            parameters = (user_id, organization_slug)
        query += " ORDER BY CASE m.role WHEN 'owner' THEN 0 WHEN 'educator' THEN 1 ELSE 2 END LIMIT 1"
        with self.connection() as connection:
            row = connection.execute(query, parameters).fetchone()
        return cast(sqlite3.Row | None, row)

    def create_session(
        self, *, token: str, user_id: str, organization_id: str, ttl_hours: int
    ) -> None:
        now = datetime.now(timezone.utc)
        with self.transaction() as connection:
            connection.execute("DELETE FROM sessions WHERE expires_at <= ?", (now.isoformat(),))
            connection.execute(
                "INSERT INTO sessions VALUES (?, ?, ?, ?, ?)",
                (
                    session_token_digest(token),
                    user_id,
                    organization_id,
                    now.isoformat(),
                    (now + timedelta(hours=ttl_hours)).isoformat(),
                ),
            )

    def delete_session(self, token: str) -> None:
        with self.transaction() as connection:
            connection.execute(
                "DELETE FROM sessions WHERE token_digest = ?", (session_token_digest(token),)
            )

    def auth_context(self, token: str) -> AuthContext | None:
        now = utc_now()
        with self.transaction() as connection:
            connection.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
            row = connection.execute(
                """
                SELECT u.user_id, u.email, u.display_name, o.organization_id,
                       o.name AS organization_name, o.slug AS organization_slug, m.role
                FROM sessions s
                JOIN users u ON u.user_id = s.user_id
                JOIN organizations o ON o.organization_id = s.organization_id
                JOIN memberships m ON m.organization_id = s.organization_id AND m.user_id = s.user_id
                WHERE s.token_digest = ? AND s.expires_at > ?
                """,
                (session_token_digest(token), now),
            ).fetchone()
        return AuthContext.model_validate(dict(row)) if row else None

    def create_course(
        self, context: AuthContext, *, title: str, description: str
    ) -> dict[str, Any]:
        if context.role not in {"owner", "educator"}:
            raise PermissionError("Educator access is required")
        title = _required_text(title, "Course title", minimum=3)
        course_id = new_id("crs")
        now = utc_now()
        with self.transaction() as connection:
            connection.execute(
                "INSERT INTO courses VALUES (?, ?, ?, ?, ?, ?, NULL)",
                (
                    course_id,
                    context.organization_id,
                    title,
                    description.strip(),
                    context.user_id,
                    now,
                ),
            )
            connection.execute(
                "INSERT INTO course_memberships VALUES (?, ?, ?, ?)",
                (course_id, context.user_id, context.role, now),
            )
            self._audit(
                connection,
                organization_id=context.organization_id,
                actor_user_id=context.user_id,
                event_type="course.created",
                object_type="course",
                object_id=course_id,
            )
        return self.course(context, course_id)

    def list_courses(self, context: AuthContext) -> list[dict[str, Any]]:
        with self.connection() as connection:
            if context.role == "owner":
                rows = connection.execute(
                    """
                    SELECT c.course_id, c.title, c.description, c.created_at,
                           'owner' AS role, COUNT(DISTINCT sd.document_id) AS document_count,
                           COUNT(DISTINCT ld.draft_id) AS draft_count,
                           COUNT(DISTINCT pl.published_lesson_id) AS published_count
                    FROM courses c
                    LEFT JOIN source_documents sd ON sd.course_id = c.course_id
                    LEFT JOIN lesson_drafts ld ON ld.course_id = c.course_id
                    LEFT JOIN published_lessons pl
                           ON pl.course_id = c.course_id AND pl.withdrawn_at IS NULL
                    WHERE c.organization_id = ? AND c.archived_at IS NULL
                    GROUP BY c.course_id
                    ORDER BY c.created_at DESC
                    """,
                    (context.organization_id,),
                ).fetchall()
            else:
                rows = connection.execute(
                    """
                    SELECT c.course_id, c.title, c.description, c.created_at,
                           cm.role, COUNT(DISTINCT sd.document_id) AS document_count,
                           COUNT(DISTINCT ld.draft_id) AS draft_count,
                           COUNT(DISTINCT pl.published_lesson_id) AS published_count
                    FROM courses c
                    JOIN course_memberships cm
                         ON cm.course_id = c.course_id AND cm.user_id = ?
                    LEFT JOIN source_documents sd ON sd.course_id = c.course_id
                    LEFT JOIN lesson_drafts ld ON ld.course_id = c.course_id
                    LEFT JOIN published_lessons pl
                           ON pl.course_id = c.course_id AND pl.withdrawn_at IS NULL
                    WHERE c.organization_id = ? AND c.archived_at IS NULL
                    GROUP BY c.course_id, cm.role
                    ORDER BY c.created_at DESC
                    """,
                    (context.user_id, context.organization_id),
                ).fetchall()
        return [dict(row) for row in rows]

    def course(self, context: AuthContext, course_id: str) -> dict[str, Any]:
        with self.connection() as connection:
            if context.role == "owner":
                row = connection.execute(
                    """
                    SELECT c.course_id, c.title, c.description, c.created_at, 'owner' AS role
                    FROM courses c WHERE c.course_id = ? AND c.organization_id = ?
                    """,
                    (course_id, context.organization_id),
                ).fetchone()
            else:
                row = connection.execute(
                    """
                    SELECT c.course_id, c.title, c.description, c.created_at, cm.role
                    FROM courses c JOIN course_memberships cm USING (course_id)
                    WHERE c.course_id = ? AND c.organization_id = ? AND cm.user_id = ?
                    """,
                    (course_id, context.organization_id, context.user_id),
                ).fetchone()
        if not row:
            raise KeyError("Course not found")
        return dict(row)

    def require_course_role(
        self, context: AuthContext, course_id: str, allowed: set[str]
    ) -> dict[str, Any]:
        course = self.course(context, course_id)
        if course["role"] not in allowed:
            raise PermissionError("This course role cannot perform that action")
        return course

    def add_source_document(
        self,
        context: AuthContext,
        *,
        course_id: str,
        filename: str,
        media_type: str,
        content_hash: str,
        spans: list[dict[str, Any]],
    ) -> dict[str, Any]:
        self.require_course_role(context, course_id, {"owner", "educator"})
        document_id = new_id("doc")
        now = utc_now()
        with self.transaction() as connection:
            existing = connection.execute(
                "SELECT document_id FROM source_documents WHERE course_id = ? AND content_hash = ?",
                (course_id, content_hash),
            ).fetchone()
            if existing:
                raise ValueError("This exact document is already in the course")
            connection.execute(
                "INSERT INTO source_documents VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    document_id,
                    course_id,
                    filename,
                    media_type,
                    content_hash,
                    sum(len(span["text"]) for span in spans),
                    context.user_id,
                    now,
                ),
            )
            for ordinal, span in enumerate(spans):
                connection.execute(
                    "INSERT INTO source_spans VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        span["span_id"],
                        document_id,
                        course_id,
                        ordinal,
                        span["locator"],
                        span["text"],
                        span["media_type"],
                        span["confidence"],
                        span["content_hash"],
                    ),
                )
            self._audit(
                connection,
                organization_id=context.organization_id,
                actor_user_id=context.user_id,
                event_type="source.ingested",
                object_type="source_document",
                object_id=document_id,
                metadata={"content_hash": content_hash, "span_count": len(spans)},
            )
        return {"document_id": document_id, "span_count": len(spans), "content_hash": content_hash}

    def list_sources(self, context: AuthContext, course_id: str) -> list[dict[str, Any]]:
        self.require_course_role(context, course_id, {"owner", "educator"})
        with self.connection() as connection:
            documents = connection.execute(
                """
                SELECT document_id, filename, media_type, content_hash, extracted_characters, created_at
                FROM source_documents WHERE course_id = ? ORDER BY created_at DESC
                """,
                (course_id,),
            ).fetchall()
            result: list[dict[str, Any]] = []
            for document in documents:
                spans = connection.execute(
                    """
                    SELECT span_id, locator, text, media_type, confidence, content_hash
                    FROM source_spans WHERE document_id = ? ORDER BY ordinal
                    """,
                    (document["document_id"],),
                ).fetchall()
                entry = dict(document)
                entry["spans"] = [dict(span) for span in spans]
                result.append(entry)
        return result

    def source_spans(
        self, context: AuthContext, course_id: str, span_ids: tuple[str, ...] | None = None
    ) -> list[dict[str, Any]]:
        self.course(context, course_id)
        query = """
            SELECT ss.span_id, sd.filename AS document_title, ss.locator, ss.text,
                   ss.media_type, ss.confidence, ss.content_hash
            FROM source_spans ss JOIN source_documents sd USING (document_id)
            WHERE ss.course_id = ?
        """
        parameters: list[Any] = [course_id]
        if span_ids:
            placeholders = ",".join("?" for _ in span_ids)
            query += f" AND span_id IN ({placeholders})"
            parameters.extend(span_ids)
        query += " ORDER BY document_id, ordinal"
        with self.connection() as connection:
            rows = connection.execute(query, tuple(parameters)).fetchall()
        return [dict(row) for row in rows]

    def create_draft(
        self,
        context: AuthContext,
        *,
        course_id: str,
        candidate: dict[str, Any],
        candidate_hash: str,
        private_answer: dict[str, Any],
        checks: list[dict[str, Any]],
        verification_policy: str,
        model_id: str | None,
        provider_response_id: str | None,
    ) -> dict[str, Any]:
        self.require_course_role(context, course_id, {"owner", "educator"})
        draft_id = new_id("drf")
        status = "blocked" if any(check["status"] == "fail" for check in checks) else "needs_review"
        now = utc_now()
        with self.transaction() as connection:
            connection.execute(
                """
                INSERT INTO lesson_drafts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, NULL)
                """,
                (
                    draft_id,
                    course_id,
                    json.dumps(candidate, sort_keys=True, separators=(",", ":")),
                    candidate_hash,
                    json.dumps(private_answer, sort_keys=True, separators=(",", ":")),
                    json.dumps(checks, sort_keys=True, separators=(",", ":")),
                    verification_policy,
                    status,
                    model_id,
                    provider_response_id,
                    context.user_id,
                    now,
                ),
            )
            self._audit(
                connection,
                organization_id=context.organization_id,
                actor_user_id=context.user_id,
                event_type="lesson.drafted",
                object_type="lesson_draft",
                object_id=draft_id,
                metadata={"candidate_hash": candidate_hash, "mode": "openai" if model_id else "template"},
            )
        return self.draft(context, course_id, draft_id, include_private=False)

    def list_drafts(self, context: AuthContext, course_id: str) -> list[dict[str, Any]]:
        self.require_course_role(context, course_id, {"owner", "educator"})
        with self.connection() as connection:
            rows = connection.execute(
                """
                SELECT draft_id, candidate_json, candidate_hash, checks_json, verification_policy,
                       status, model_id, provider_response_id, created_at, reviewed_at, review_notes
                FROM lesson_drafts WHERE course_id = ? ORDER BY created_at DESC
                """,
                (course_id,),
            ).fetchall()
        return [self._public_draft(row) for row in rows]

    @staticmethod
    def _public_draft(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "draft_id": row["draft_id"],
            "candidate": json.loads(row["candidate_json"]),
            "candidate_hash": row["candidate_hash"],
            "checks": json.loads(row["checks_json"]),
            "verification_policy": row["verification_policy"],
            "status": row["status"],
            "model_id": row["model_id"],
            "provider_response_id": row["provider_response_id"],
            "created_at": row["created_at"],
            "reviewed_at": row["reviewed_at"],
        }

    def draft(
        self,
        context: AuthContext,
        course_id: str,
        draft_id: str,
        *,
        include_private: bool,
    ) -> dict[str, Any]:
        self.require_course_role(context, course_id, {"owner", "educator"})
        with self.connection() as connection:
            row = connection.execute(
                "SELECT * FROM lesson_drafts WHERE draft_id = ? AND course_id = ?",
                (draft_id, course_id),
            ).fetchone()
        if not row:
            raise KeyError("Draft not found")
        result = self._public_draft(row)
        if include_private:
            result["private_answer"] = json.loads(row["private_answer_json"])
        return result

    def approve_draft(
        self,
        context: AuthContext,
        *,
        course_id: str,
        draft_id: str,
        expected_choice_id: str,
        review_notes: str,
        checks: list[dict[str, Any]],
    ) -> dict[str, Any]:
        self.require_course_role(context, course_id, {"owner", "educator"})
        review_notes = _required_text(review_notes, "Review notes", minimum=8)
        with self.transaction() as connection:
            row = connection.execute(
                "SELECT private_answer_json, status FROM lesson_drafts WHERE draft_id = ? AND course_id = ?",
                (draft_id, course_id),
            ).fetchone()
            if not row:
                raise KeyError("Draft not found")
            if row["status"] == "published":
                raise ValueError("Published lessons cannot be reviewed again")
            private_answer = json.loads(row["private_answer_json"])
            if expected_choice_id != private_answer["correct_choice_id"]:
                raise ValueError("Reviewer answer did not match the private grading contract")
            if any(check["status"] != "pass" for check in checks):
                raise ValueError("Every publication-policy check must pass before approval")
            now = utc_now()
            connection.execute(
                """
                UPDATE lesson_drafts
                SET checks_json = ?, status = 'approved', reviewed_by = ?, reviewed_at = ?, review_notes = ?
                WHERE draft_id = ?
                """,
                (
                    json.dumps(checks, sort_keys=True, separators=(",", ":")),
                    context.user_id,
                    now,
                    review_notes,
                    draft_id,
                ),
            )
            self._audit(
                connection,
                organization_id=context.organization_id,
                actor_user_id=context.user_id,
                event_type="lesson.approved",
                object_type="lesson_draft",
                object_id=draft_id,
            )
        return self.draft(context, course_id, draft_id, include_private=False)

    def publish_draft(
        self,
        context: AuthContext,
        *,
        course_id: str,
        draft_id: str,
        candidate: dict[str, Any],
        object_hash: str,
        proof: dict[str, Any],
    ) -> dict[str, Any]:
        self.require_course_role(context, course_id, {"owner"})
        published_lesson_id = new_id("pub")
        now = utc_now()
        with self.transaction() as connection:
            row = connection.execute(
                "SELECT status, candidate_hash FROM lesson_drafts WHERE draft_id = ? AND course_id = ?",
                (draft_id, course_id),
            ).fetchone()
            if not row:
                raise KeyError("Draft not found")
            if row["status"] != "approved":
                raise ValueError("Only an approved draft can publish")
            if row["candidate_hash"] != object_hash:
                raise ValueError("Approved candidate changed before publication")
            connection.execute(
                "INSERT INTO published_lessons VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL)",
                (
                    published_lesson_id,
                    course_id,
                    draft_id,
                    json.dumps(candidate, sort_keys=True, separators=(",", ":")),
                    object_hash,
                    json.dumps(proof, sort_keys=True, separators=(",", ":")),
                    context.user_id,
                    now,
                ),
            )
            connection.execute(
                "UPDATE lesson_drafts SET status = 'published' WHERE draft_id = ?", (draft_id,)
            )
            self._audit(
                connection,
                organization_id=context.organization_id,
                actor_user_id=context.user_id,
                event_type="lesson.published",
                object_type="published_lesson",
                object_id=published_lesson_id,
                metadata={"object_hash": object_hash},
            )
        return self.published_lesson(context, course_id, published_lesson_id)

    def list_published(self, context: AuthContext, course_id: str) -> list[dict[str, Any]]:
        self.course(context, course_id)
        with self.connection() as connection:
            rows = connection.execute(
                """
                SELECT published_lesson_id, candidate_json, object_hash, proof_json, published_at
                FROM published_lessons WHERE course_id = ? AND withdrawn_at IS NULL
                ORDER BY published_at DESC
                """,
                (course_id,),
            ).fetchall()
        return [self._public_lesson(row) for row in rows]

    @staticmethod
    def _public_lesson(row: sqlite3.Row) -> dict[str, Any]:
        result = dict(row)
        result["candidate"] = json.loads(result.pop("candidate_json"))
        result["proof_card"] = json.loads(result.pop("proof_json"))
        return result

    def published_lesson(
        self, context: AuthContext, course_id: str, published_lesson_id: str
    ) -> dict[str, Any]:
        self.course(context, course_id)
        with self.connection() as connection:
            row = connection.execute(
                """
                SELECT published_lesson_id, candidate_json, object_hash, proof_json, published_at
                FROM published_lessons
                WHERE published_lesson_id = ? AND course_id = ? AND withdrawn_at IS NULL
                """,
                (published_lesson_id, course_id),
            ).fetchone()
        if not row:
            raise KeyError("Published lesson not found")
        return self._public_lesson(row)

    def private_answer_for_published(
        self, context: AuthContext, course_id: str, published_lesson_id: str
    ) -> dict[str, Any]:
        self.course(context, course_id)
        with self.connection() as connection:
            row = connection.execute(
                """
                SELECT ld.private_answer_json
                FROM published_lessons pl JOIN lesson_drafts ld USING (draft_id)
                WHERE pl.published_lesson_id = ? AND pl.course_id = ? AND pl.withdrawn_at IS NULL
                """,
                (published_lesson_id, course_id),
            ).fetchone()
        if not row:
            raise KeyError("Published lesson not found")
        return cast(dict[str, Any], json.loads(row["private_answer_json"]))

    def create_challenge(
        self,
        context: AuthContext,
        *,
        course_id: str,
        target_id: str,
        reason_digest: str,
        reason_text: str,
    ) -> dict[str, Any]:
        self.course(context, course_id)
        reason_text = _required_text(reason_text, "Challenge reason", minimum=8)
        challenge_id = new_id("chg")
        now = utc_now()
        with self.transaction() as connection:
            target = connection.execute(
                """
                SELECT 1 FROM published_lessons
                WHERE published_lesson_id = ? AND course_id = ? AND withdrawn_at IS NULL
                """,
                (target_id, course_id),
            ).fetchone()
            if not target:
                raise KeyError("Challenge target not found")
            connection.execute(
                "INSERT INTO challenge_events VALUES (?, ?, ?, ?, ?, ?, 'open', NULL, ?, NULL)",
                (
                    challenge_id,
                    course_id,
                    target_id,
                    context.user_id,
                    reason_digest,
                    reason_text,
                    now,
                ),
            )
            self._audit(
                connection,
                organization_id=context.organization_id,
                actor_user_id=context.user_id,
                event_type="challenge.opened",
                object_type="published_lesson",
                object_id=target_id,
                metadata={"reason_digest": reason_digest},
            )
        return {
            "challenge_id": challenge_id,
            "target_id": target_id,
            "status": "open",
            "reason_digest": reason_digest,
            "created_at": now,
        }

    def list_challenges(self, context: AuthContext, course_id: str) -> list[dict[str, Any]]:
        self.require_course_role(context, course_id, {"owner", "educator"})
        with self.connection() as connection:
            rows = connection.execute(
                """
                SELECT challenge_id, target_id, reason_digest, reason_text, status,
                       resolution, created_at, resolved_at
                FROM challenge_events WHERE course_id = ?
                ORDER BY CASE status WHEN 'open' THEN 0 ELSE 1 END, created_at DESC
                """,
                (course_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def resolve_challenge(
        self,
        context: AuthContext,
        *,
        course_id: str,
        challenge_id: str,
        outcome: Literal["resolved", "withdrawn", "rejected"],
        resolution: str,
    ) -> dict[str, Any]:
        self.require_course_role(context, course_id, {"owner", "educator"})
        resolution = _required_text(resolution, "Challenge resolution", minimum=8)
        with self.transaction() as connection:
            row = connection.execute(
                """
                SELECT target_id, status FROM challenge_events
                WHERE challenge_id = ? AND course_id = ?
                """,
                (challenge_id, course_id),
            ).fetchone()
            if not row:
                raise KeyError("Challenge not found")
            if row["status"] != "open":
                raise ValueError("Challenge is already resolved")
            now = utc_now()
            connection.execute(
                """
                UPDATE challenge_events SET status = ?, resolution = ?, resolved_at = ?
                WHERE challenge_id = ?
                """,
                (outcome, resolution, now, challenge_id),
            )
            if outcome == "withdrawn":
                connection.execute(
                    "UPDATE published_lessons SET withdrawn_at = ? WHERE published_lesson_id = ?",
                    (now, row["target_id"]),
                )
            self._audit(
                connection,
                organization_id=context.organization_id,
                actor_user_id=context.user_id,
                event_type=f"challenge.{outcome}",
                object_type="challenge",
                object_id=challenge_id,
                metadata={"target_id": row["target_id"]},
            )
        return {
            "challenge_id": challenge_id,
            "target_id": row["target_id"],
            "status": outcome,
            "resolution": resolution,
            "resolved_at": now,
        }

    def record_attempt(
        self,
        context: AuthContext,
        *,
        published_lesson_id: str,
        submitted_choice_id: str,
        correct: bool,
    ) -> None:
        with self.transaction() as connection:
            connection.execute(
                "INSERT INTO attempts VALUES (?, ?, ?, ?, ?, ?)",
                (
                    new_id("att"),
                    published_lesson_id,
                    context.user_id,
                    submitted_choice_id,
                    int(correct),
                    utc_now(),
                ),
            )

    def create_invitation(
        self,
        context: AuthContext,
        *,
        code_digest: str,
        role: Literal["educator", "learner"],
        course_id: str | None,
        expires_at: str,
        max_uses: int,
    ) -> str:
        if context.role != "owner":
            raise PermissionError("Organization owner access is required")
        if course_id:
            self.require_course_role(context, course_id, {"owner"})
        invitation_id = new_id("inv")
        with self.transaction() as connection:
            connection.execute(
                "INSERT INTO invitations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)",
                (
                    invitation_id,
                    context.organization_id,
                    course_id,
                    code_digest,
                    role,
                    context.user_id,
                    utc_now(),
                    expires_at,
                    max_uses,
                ),
            )
        return invitation_id

    def accept_invitation(self, *, user_id: str, code_digest: str) -> str:
        with self.transaction() as connection:
            invitation = connection.execute(
                """
                SELECT * FROM invitations
                WHERE code_digest = ? AND expires_at > ? AND uses < max_uses
                """,
                (code_digest, utc_now()),
            ).fetchone()
            if not invitation:
                raise ValueError("Invitation is invalid or expired")
            now = utc_now()
            connection.execute(
                """
                INSERT INTO memberships VALUES (?, ?, ?, ?)
                ON CONFLICT(organization_id, user_id) DO UPDATE SET role = excluded.role
                """,
                (invitation["organization_id"], user_id, invitation["role"], now),
            )
            if invitation["course_id"]:
                connection.execute(
                    """
                    INSERT INTO course_memberships VALUES (?, ?, ?, ?)
                    ON CONFLICT(course_id, user_id) DO UPDATE SET role = excluded.role
                    """,
                    (invitation["course_id"], user_id, invitation["role"], now),
                )
            connection.execute(
                "UPDATE invitations SET uses = uses + 1 WHERE invitation_id = ?",
                (invitation["invitation_id"],),
            )
        return str(invitation["organization_id"])

    def save_demo_state(self, session_id: str, state: dict[str, Any]) -> None:
        with self.transaction() as connection:
            connection.execute(
                """
                INSERT INTO demo_session_state VALUES (?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET state_json = excluded.state_json,
                                                      updated_at = excluded.updated_at
                """,
                (session_id, json.dumps(state, sort_keys=True, separators=(",", ":")), utc_now()),
            )

    def load_demo_state(self, session_id: str) -> dict[str, Any] | None:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT state_json FROM demo_session_state WHERE session_id = ?", (session_id,)
            ).fetchone()
        return json.loads(row["state_json"]) if row else None
