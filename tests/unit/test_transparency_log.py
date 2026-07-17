from __future__ import annotations

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from chalktrace.trace import (
    append_event,
    create_checkpoint,
    inclusion_proof,
    verify_checkpoint,
    verify_inclusion,
    verify_log_chain,
)
from chalktrace.trace.merkle import EventType

HASH_A = "sha256:" + "a" * 64
HASH_B = "sha256:" + "b" * 64


def events():
    first = append_event(
        (),
        event_id="release_1",
        event_type=EventType.RELEASE,
        occurred_at="2026-07-14T12:00:00Z",
        object_hash=HASH_A,
        public_metadata={"course": "synthetic-mechanics"},
    )
    return append_event(
        first,
        event_id="withdraw_1",
        event_type=EventType.WITHDRAWAL,
        occurred_at="2026-07-14T12:10:00Z",
        object_hash=HASH_B,
        public_metadata={"reason_code": "source_support_failed"},
    )


def test_signed_checkpoint_and_every_inclusion_proof_verify() -> None:
    log = events()
    assert verify_log_chain(log)
    checkpoint = create_checkpoint(
        log,
        created_at="2026-07-14T12:11:00Z",
        private_key=Ed25519PrivateKey.generate(),
        key_id="test-log-key",
    )
    assert verify_checkpoint(checkpoint)
    assert checkpoint.root_hash == inclusion_proof(log, 0).root_hash
    assert all(verify_inclusion(inclusion_proof(log, index)) for index in range(len(log)))


def test_event_tampering_breaks_chain_validation() -> None:
    log = events()
    tampered = log[1].model_copy(update={"object_hash": HASH_A})
    assert verify_log_chain((log[0], tampered)) is False


def test_private_metadata_classes_are_rejected() -> None:
    try:
        append_event(
            (),
            event_id="bad",
            event_type=EventType.RELEASE,
            occurred_at="2026-07-14T12:00:00Z",
            object_hash=HASH_A,
            public_metadata={"canonical_answer": "secret"},
        )
    except ValueError as exc:
        assert "private field" in str(exc)
    else:
        raise AssertionError("Private answer metadata must not enter the public log")

    try:
        append_event(
            (),
            event_id="bad-value",
            event_type=EventType.RELEASE,
            occurred_at="2026-07-14T12:00:00Z",
            object_hash=HASH_A,
            public_metadata={"note": "canonical_answer must remain secret"},
        )
    except ValueError as exc:
        assert "private field" in str(exc)
    else:
        raise AssertionError("Private answer markers in values must not enter the public log")


def test_tampered_checkpoint_signature_fails() -> None:
    checkpoint = create_checkpoint(
        events(),
        created_at="2026-07-14T12:11:00Z",
        private_key=Ed25519PrivateKey.generate(),
        key_id="test-log-key",
    )
    tampered = checkpoint.model_copy(update={"tree_size": checkpoint.tree_size + 1})
    assert verify_checkpoint(tampered) is False
