from __future__ import annotations

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from chalktrace.sample import (
    demo_fixture_hash,
    sample_candidate,
    sample_checks,
    sample_demo_payload,
    sample_proof_card,
    sample_sources,
    sample_trusted_release_keys,
    unsigned_proof_card,
)
from chalktrace.verification.proof import (
    sign_proof_card,
    verify_proof_bundle,
    verify_proof_card,
    verify_trusted_proof_card,
)


def test_committed_demo_proof_is_valid() -> None:
    assert verify_proof_card(sample_proof_card()) is True
    assert verify_trusted_proof_card(sample_proof_card(), sample_trusted_release_keys()) is True


def test_committed_proof_binds_exact_delivered_bundle() -> None:
    assert verify_proof_bundle(
        card=sample_proof_card(),
        candidate=sample_candidate(),
        sources=sample_sources(),
        expected_checks=sample_checks(),
        trusted_keys=sample_trusted_release_keys(),
    )


def test_valid_signature_cannot_be_paired_with_changed_artifact() -> None:
    changed = sample_candidate()
    changed["artifact"] = {**changed["artifact"], "duration": 4}  # type: ignore[arg-type]
    assert not verify_proof_bundle(
        card=sample_proof_card(),
        candidate=changed,
        sources=sample_sources(),
        expected_checks=sample_checks(),
        trusted_keys=sample_trusted_release_keys(),
    )


def test_valid_signature_cannot_be_paired_with_changed_source() -> None:
    sources = list(sample_sources())
    sources[0] = sources[0].model_copy(update={"content_hash": "sha256:" + "0" * 64})
    assert not verify_proof_bundle(
        card=sample_proof_card(),
        candidate=sample_candidate(),
        sources=tuple(sources),
        expected_checks=sample_checks(),
        trusted_keys=sample_trusted_release_keys(),
    )


def test_valid_signature_cannot_reuse_stale_repository_evidence() -> None:
    checks = list(sample_checks())
    checks[0] = checks[0].model_copy(update={"evidence_hash": "sha256:" + "0" * 64})
    assert not verify_proof_bundle(
        card=sample_proof_card(),
        candidate=sample_candidate(),
        sources=sample_sources(),
        expected_checks=tuple(checks),
        trusted_keys=sample_trusted_release_keys(),
    )


def test_untrusted_self_signed_card_is_rejected() -> None:
    signed = sign_proof_card(unsigned_proof_card(), Ed25519PrivateKey.generate(), "attacker")
    assert not verify_trusted_proof_card(signed, sample_trusted_release_keys())


def test_generated_signature_verifies() -> None:
    signed = sign_proof_card(unsigned_proof_card(), Ed25519PrivateKey.generate(), "test-key")
    assert signed.attestation is not None
    assert verify_proof_card(signed) is True


def test_tampered_card_fails_signature() -> None:
    signed = sign_proof_card(unsigned_proof_card(), Ed25519PrivateKey.generate(), "test-key")
    tampered = signed.model_copy(update={"object_hash": "sha256:" + "0" * 64})
    assert verify_proof_card(tampered) is False


def test_unsigned_card_is_not_misrepresented() -> None:
    assert verify_proof_card(unsigned_proof_card()) is False


def test_demo_fixture_hash_tracks_the_current_public_projection() -> None:
    payload = sample_demo_payload()
    assert payload.release_hash == demo_fixture_hash(payload)
