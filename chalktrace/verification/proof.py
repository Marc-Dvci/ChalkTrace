from __future__ import annotations

import base64
from collections.abc import Mapping
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from chalktrace.contracts.models import Attestation, CheckResult, ProofCard, SourceSpan
from chalktrace.verification.gate import (
    REQUIRED_CHECKS,
    candidate_hash,
    canonical_json,
    publish_candidate,
)


def proof_payload(card: ProofCard) -> bytes:
    return canonical_json(card.model_dump(mode="json", exclude={"attestation"}))


def sign_proof_card(card: ProofCard, private_key: Ed25519PrivateKey, key_id: str) -> ProofCard:
    signature = private_key.sign(proof_payload(card))
    public_key = private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    attestation = Attestation(
        key_id=key_id,
        public_key=base64.b64encode(public_key).decode("ascii"),
        signature=base64.b64encode(signature).decode("ascii"),
    )
    return card.model_copy(update={"attestation": attestation})


def verify_proof_card(card: ProofCard) -> bool:
    if card.attestation is None or card.attestation.algorithm != "ed25519":
        return False
    try:
        public_key = Ed25519PublicKey.from_public_bytes(
            base64.b64decode(card.attestation.public_key, validate=True)
        )
        public_key.verify(
            base64.b64decode(card.attestation.signature, validate=True), proof_payload(card)
        )
    except (InvalidSignature, ValueError):
        return False
    return True


def verify_trusted_proof_card(card: ProofCard, trusted_keys: Mapping[str, str]) -> bool:
    """Verify both the signature and the expected release-key identity."""

    if card.attestation is None:
        return False
    trusted_public_key = trusted_keys.get(card.attestation.key_id)
    if trusted_public_key != card.attestation.public_key:
        return False
    return verify_proof_card(card)


def verify_proof_bundle(
    *,
    card: ProofCard,
    candidate: Any,
    sources: tuple[SourceSpan, ...],
    expected_checks: tuple[CheckResult, ...],
    trusted_keys: Mapping[str, str],
) -> bool:
    """Verify the signed card against freshly recomputed object, source, and check evidence."""

    if not verify_trusted_proof_card(card, trusted_keys):
        return False
    if candidate_hash(candidate) != card.object_hash:
        return False
    source_hashes = {source.span_id: source.content_hash for source in sources}
    if any(source_hashes.get(binding.span_id) != binding.content_hash for binding in card.source_bindings):
        return False
    if card.checks != expected_checks:
        return False
    decision = publish_candidate(
        candidate=candidate,
        claimed_hash=card.object_hash,
        checks=card.checks,
        required_checks=REQUIRED_CHECKS,
        verification_policy=card.verification_policy,
    )
    return decision.publishable
