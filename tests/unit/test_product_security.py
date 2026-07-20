from __future__ import annotations

import hashlib
import json
from pathlib import Path

from chalktrace.contracts.models import SourceSpan
from chalktrace.product import (
    ProductSigner,
    build_candidate,
    course_checks,
    create_course_proof,
    hash_password,
    new_session_token,
    publishable_decision,
    session_token_digest,
    template_lesson,
    verify_course_proof,
    verify_password,
)

ROOT = Path(__file__).resolve().parents[2]


def _source() -> SourceSpan:
    text = "A negative acceleration can increase speed when velocity is also negative."
    return SourceSpan(
        span_id="src_course_0001",
        document_title="Motion notes",
        locator="Motion notes > part 1",
        text=text,
        media_type="text/plain",
        confidence=1.0,
        content_hash="sha256:" + hashlib.sha256(text.encode()).hexdigest(),
    )


def test_passwords_and_sessions_are_stored_as_one_way_values() -> None:
    encoded = hash_password("a genuinely long passphrase")
    token = new_session_token()

    assert encoded.startswith("$argon2id$")
    assert verify_password(encoded, "a genuinely long passphrase")
    assert not verify_password(encoded, "a different long passphrase")
    assert token not in session_token_digest(token)


def test_private_answer_is_absent_from_candidate_and_proof(tmp_path: Path) -> None:
    source = _source()
    generated = template_lesson((source,))
    candidate, private_answer = build_candidate(
        generated, (source,), lesson_id="lesson_private_boundary"
    )
    pending_checks = course_checks(candidate, private_answer, (source,), root=ROOT)

    assert not publishable_decision(candidate, pending_checks).publishable
    approved_checks = course_checks(
        candidate, private_answer, (source,), root=ROOT, educator_approved=True
    )
    assert publishable_decision(candidate, approved_checks).publishable

    signer = ProductSigner(tmp_path / "signing-key.pem")
    proof = create_course_proof(
        candidate=candidate,
        checks=approved_checks,
        sources=(source,),
        private_key=signer.private_key,
        key_id=signer.key_id,
        model_id=None,
        provider_response_id=None,
    )
    public_json = json.dumps(
        {"candidate": candidate.model_dump(mode="json"), "proof": proof.model_dump(mode="json")}
    ).casefold()

    assert "correct_choice_id" not in public_json
    assert "private_answer" not in public_json
    assert "accepted choice is" not in public_json
    assert verify_course_proof(
        card=proof, candidate=candidate, trusted_public_key=signer.public_key
    )
