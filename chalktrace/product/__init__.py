"""Durable multi-tenant product services for ChalkTrace."""

from .auth import hash_password, new_session_token, session_token_digest, verify_password
from .contracts import (
    AuthContext,
    CourseLessonCandidate,
    EvidenceQuote,
    PrivateLessonAnswer,
)
from .database import ProductDatabase
from .generation import build_candidate, openai_lesson, spans_from_rows, template_lesson
from .publication import (
    COURSE_PUBLICATION_POLICY,
    COURSE_REQUIRED_CHECKS,
    course_checks,
    create_course_proof,
    publishable_decision,
    verify_course_proof,
)
from .signer import ProductSigner

__all__ = [
    "COURSE_PUBLICATION_POLICY",
    "COURSE_REQUIRED_CHECKS",
    "AuthContext",
    "CourseLessonCandidate",
    "EvidenceQuote",
    "PrivateLessonAnswer",
    "ProductDatabase",
    "ProductSigner",
    "build_candidate",
    "course_checks",
    "create_course_proof",
    "hash_password",
    "new_session_token",
    "openai_lesson",
    "publishable_decision",
    "session_token_digest",
    "spans_from_rows",
    "template_lesson",
    "verify_course_proof",
    "verify_password",
]
