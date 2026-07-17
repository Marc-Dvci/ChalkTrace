from __future__ import annotations

import base64
import hashlib
from enum import Enum

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from pydantic import Field, model_validator

from chalktrace.contracts.models import Attestation, StrictModel
from chalktrace.verification.gate import canonical_json

_FORBIDDEN_METADATA_KEYS = (
    "answer",
    "canonical",
    "rationale",
    "reasoning",
    "learner_name",
    "raw_media",
    "session_id",
)


class EventType(str, Enum):
    RELEASE = "release"
    CORRECTION = "correction"
    WITHDRAWAL = "withdrawal"
    REVOCATION = "revocation"
    MODEL_MANIFEST = "model_manifest"
    VERIFICATION = "verification"


class TransparencyEvent(StrictModel):
    schema_version: str = "transparency-event.v1"
    event_id: str
    event_type: EventType
    occurred_at: str
    object_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    previous_event_hash: str | None = Field(default=None, pattern=r"^sha256:[a-f0-9]{64}$")
    public_metadata: dict[str, str] = Field(default_factory=dict)
    event_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")

    @model_validator(mode="after")
    def validate_event(self) -> TransparencyEvent:
        lowered = " ".join(
            (*self.public_metadata.keys(), *self.public_metadata.values())
        ).casefold()
        if any(forbidden in lowered for forbidden in _FORBIDDEN_METADATA_KEYS):
            raise ValueError("Transparency metadata contains a private field class")
        if self.event_hash != _event_hash(self.model_dump(mode="json", exclude={"event_hash"})):
            raise ValueError("Transparency event hash does not bind the event")
        return self


class ProofStep(StrictModel):
    sibling_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    sibling_position: str = Field(pattern=r"^(left|right)$")


class InclusionProof(StrictModel):
    schema_version: str = "merkle-inclusion.v1"
    tree_size: int = Field(gt=0)
    leaf_index: int = Field(ge=0)
    event_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    root_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    path: tuple[ProofStep, ...]

    @model_validator(mode="after")
    def valid_index(self) -> InclusionProof:
        if self.leaf_index >= self.tree_size:
            raise ValueError("Inclusion proof leaf index is outside the tree")
        return self


class SignedCheckpoint(StrictModel):
    schema_version: str = "transparency-checkpoint.v1"
    tree_size: int = Field(gt=0)
    root_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    created_at: str
    attestation: Attestation


def _event_hash(payload: object) -> str:
    return "sha256:" + hashlib.sha256(canonical_json(payload)).hexdigest()


def append_event(
    events: tuple[TransparencyEvent, ...],
    *,
    event_id: str,
    event_type: EventType,
    occurred_at: str,
    object_hash: str,
    public_metadata: dict[str, str] | None = None,
) -> tuple[TransparencyEvent, ...]:
    previous = events[-1].event_hash if events else None
    payload = {
        "schema_version": "transparency-event.v1",
        "event_id": event_id,
        "event_type": event_type.value,
        "occurred_at": occurred_at,
        "object_hash": object_hash,
        "previous_event_hash": previous,
        "public_metadata": public_metadata or {},
    }
    event = TransparencyEvent.model_validate({**payload, "event_hash": _event_hash(payload)})
    return (*events, event)


def verify_log_chain(events: tuple[TransparencyEvent, ...]) -> bool:
    previous: str | None = None
    identifiers: set[str] = set()
    for event in events:
        if event.event_id in identifiers or event.previous_event_hash != previous:
            return False
        try:
            TransparencyEvent.model_validate(event.model_dump(mode="json"))
        except ValueError:
            return False
        identifiers.add(event.event_id)
        previous = event.event_hash
    return True


def _leaf(event_hash: str) -> bytes:
    return hashlib.sha256(b"\x00" + bytes.fromhex(event_hash.removeprefix("sha256:"))).digest()


def _parent(left: bytes, right: bytes) -> bytes:
    return hashlib.sha256(b"\x01" + left + right).digest()


def _levels(events: tuple[TransparencyEvent, ...]) -> list[list[bytes]]:
    if not events:
        raise ValueError("A Merkle tree requires at least one event")
    levels = [[_leaf(event.event_hash) for event in events]]
    while len(levels[-1]) > 1:
        current = levels[-1]
        levels.append(
            [
                _parent(current[index], current[index + 1] if index + 1 < len(current) else current[index])
                for index in range(0, len(current), 2)
            ]
        )
    return levels


def merkle_root(events: tuple[TransparencyEvent, ...]) -> str:
    if not verify_log_chain(events):
        raise ValueError("Cannot checkpoint an invalid transparency chain")
    return "sha256:" + _levels(events)[-1][0].hex()


def inclusion_proof(events: tuple[TransparencyEvent, ...], leaf_index: int) -> InclusionProof:
    levels = _levels(events)
    if not 0 <= leaf_index < len(events):
        raise ValueError("Leaf index is outside the transparency log")
    path: list[ProofStep] = []
    index = leaf_index
    for level in levels[:-1]:
        if index % 2:
            sibling_index = index - 1
            position = "left"
        else:
            sibling_index = index + 1 if index + 1 < len(level) else index
            position = "right"
        path.append(
            ProofStep(sibling_hash=level[sibling_index].hex(), sibling_position=position)
        )
        index //= 2
    return InclusionProof(
        tree_size=len(events),
        leaf_index=leaf_index,
        event_hash=events[leaf_index].event_hash,
        root_hash="sha256:" + levels[-1][0].hex(),
        path=tuple(path),
    )


def verify_inclusion(proof: InclusionProof) -> bool:
    value = _leaf(proof.event_hash)
    for step in proof.path:
        sibling = bytes.fromhex(step.sibling_hash)
        value = _parent(sibling, value) if step.sibling_position == "left" else _parent(value, sibling)
    return "sha256:" + value.hex() == proof.root_hash


def _checkpoint_payload(checkpoint: SignedCheckpoint) -> bytes:
    return canonical_json(checkpoint.model_dump(mode="json", exclude={"attestation"}))


def create_checkpoint(
    events: tuple[TransparencyEvent, ...],
    *,
    created_at: str,
    private_key: Ed25519PrivateKey,
    key_id: str,
) -> SignedCheckpoint:
    unsigned = {
        "schema_version": "transparency-checkpoint.v1",
        "tree_size": len(events),
        "root_hash": merkle_root(events),
        "created_at": created_at,
    }
    payload = canonical_json(unsigned)
    public = private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return SignedCheckpoint.model_validate(
        {
            **unsigned,
            "attestation": Attestation(
                key_id=key_id,
                public_key=base64.b64encode(public).decode("ascii"),
                signature=base64.b64encode(private_key.sign(payload)).decode("ascii"),
            ).model_dump(mode="json"),
        }
    )


def verify_checkpoint(checkpoint: SignedCheckpoint) -> bool:
    try:
        public_key = Ed25519PublicKey.from_public_bytes(
            base64.b64decode(checkpoint.attestation.public_key, validate=True)
        )
        public_key.verify(
            base64.b64decode(checkpoint.attestation.signature, validate=True),
            _checkpoint_payload(checkpoint),
        )
    except (InvalidSignature, ValueError):
        return False
    return True
