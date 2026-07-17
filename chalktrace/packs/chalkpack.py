from __future__ import annotations

import base64
import hashlib
import zipfile
from collections.abc import Mapping
from pathlib import Path, PurePosixPath

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from pydantic import Field, model_validator

from chalktrace.contracts.models import Attestation, StrictModel
from chalktrace.verification.gate import canonical_json

_MANIFEST_PATH = "manifest.json"
_ATTESTATION_PATH = "attestation.json"
_FORBIDDEN_PUBLIC_MARKERS = (
    b"canonical_answer",
    b"correct_choice_id",
    b"private_rationale",
    b"reasoning_content",
)


class PackEntry(StrictModel):
    path: str
    size_bytes: int = Field(ge=0)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class ChalkpackManifest(StrictModel):
    schema_version: str = "chalkpack.v1"
    release_id: str
    created_at: str
    entries: tuple[PackEntry, ...]
    transparency_root: str | None = Field(default=None, pattern=r"^sha256:[a-f0-9]{64}$")
    revoked_object_hashes: tuple[str, ...] = ()

    @model_validator(mode="after")
    def canonical_entries(self) -> ChalkpackManifest:
        paths = [entry.path for entry in self.entries]
        if paths != sorted(paths) or len(paths) != len(set(paths)):
            raise ValueError("Chalkpack entries must be uniquely sorted")
        return self


class PackAttestation(StrictModel):
    manifest_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    attestation: Attestation


class PackBuildResult(StrictModel):
    output_path: str
    pack_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    manifest: ChalkpackManifest
    entry_count: int = Field(ge=0)


class PackVerification(StrictModel):
    valid: bool
    pack_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    release_id: str | None = None
    entry_count: int = Field(default=0, ge=0)
    signature_valid: bool = False
    reason_codes: tuple[str, ...]


def _safe_path(value: str) -> str:
    if "\\" in value:
        raise ValueError("Chalkpack paths must use forward slashes")
    path = PurePosixPath(value)
    if not value or path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise ValueError("Chalkpack path is unsafe")
    normalized = path.as_posix()
    if normalized in {_MANIFEST_PATH, _ATTESTATION_PATH}:
        raise ValueError("Chalkpack content cannot replace reserved metadata")
    return normalized


def _zip_info(name: str) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    return info


def _digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sign_manifest(
    manifest_bytes: bytes,
    *,
    private_key: Ed25519PrivateKey,
    key_id: str,
) -> PackAttestation:
    public = private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return PackAttestation(
        manifest_sha256=_digest(manifest_bytes),
        attestation=Attestation(
            key_id=key_id,
            public_key=base64.b64encode(public).decode("ascii"),
            signature=base64.b64encode(private_key.sign(manifest_bytes)).decode("ascii"),
        ),
    )


def build_chalkpack(
    *,
    output_path: Path,
    release_id: str,
    created_at: str,
    files: Mapping[str, bytes],
    private_key: Ed25519PrivateKey,
    key_id: str,
    transparency_root: str | None = None,
    revoked_object_hashes: tuple[str, ...] = (),
) -> PackBuildResult:
    normalized: dict[str, bytes] = {}
    for raw_path, content in files.items():
        path = _safe_path(raw_path)
        if path in normalized:
            raise ValueError("Chalkpack paths must be unique after normalization")
        lowered = content.lower()
        if any(marker in lowered for marker in _FORBIDDEN_PUBLIC_MARKERS):
            raise ValueError(f"Public pack entry contains a private field marker: {path}")
        normalized[path] = content
    entries = tuple(
        PackEntry(path=path, size_bytes=len(normalized[path]), sha256=_digest(normalized[path]))
        for path in sorted(normalized)
    )
    manifest = ChalkpackManifest(
        release_id=release_id,
        created_at=created_at,
        entries=entries,
        transparency_root=transparency_root,
        revoked_object_hashes=tuple(sorted(set(revoked_object_hashes))),
    )
    manifest_bytes = canonical_json(manifest.model_dump(mode="json"))
    attestation_bytes = canonical_json(
        _sign_manifest(manifest_bytes, private_key=private_key, key_id=key_id).model_dump(
            mode="json"
        )
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_path, mode="w") as archive:
        archive.writestr(_zip_info(_MANIFEST_PATH), manifest_bytes)
        archive.writestr(_zip_info(_ATTESTATION_PATH), attestation_bytes)
        for path in sorted(normalized):
            archive.writestr(_zip_info(path), normalized[path])
    pack_sha256 = _digest(output_path.read_bytes())
    return PackBuildResult(
        output_path=str(output_path),
        pack_sha256=pack_sha256,
        manifest=manifest,
        entry_count=len(entries),
    )


def _verify_attestation(value: PackAttestation, manifest_bytes: bytes) -> bool:
    if value.manifest_sha256 != _digest(manifest_bytes):
        return False
    try:
        public = Ed25519PublicKey.from_public_bytes(
            base64.b64decode(value.attestation.public_key, validate=True)
        )
        public.verify(
            base64.b64decode(value.attestation.signature, validate=True), manifest_bytes
        )
    except (InvalidSignature, ValueError):
        return False
    return True


def verify_chalkpack(path: Path) -> PackVerification:
    reasons: list[str] = []
    pack_sha256: str | None = None
    release_id: str | None = None
    entry_count = 0
    signature_valid = False
    try:
        pack_sha256 = _digest(path.read_bytes())
        with zipfile.ZipFile(path, mode="r") as archive:
            names = archive.namelist()
            if len(names) != len(set(names)):
                reasons.append("duplicate_archive_path")
            if _MANIFEST_PATH not in names or _ATTESTATION_PATH not in names:
                reasons.append("metadata_missing")
                raise ValueError("Pack metadata missing")
            for name in names:
                if name not in {_MANIFEST_PATH, _ATTESTATION_PATH}:
                    _safe_path(name)
            manifest_bytes = archive.read(_MANIFEST_PATH)
            manifest = ChalkpackManifest.model_validate_json(manifest_bytes)
            release_id = manifest.release_id
            entry_count = len(manifest.entries)
            if manifest_bytes != canonical_json(manifest.model_dump(mode="json")):
                reasons.append("manifest_not_canonical")
            attestation = PackAttestation.model_validate_json(archive.read(_ATTESTATION_PATH))
            signature_valid = _verify_attestation(attestation, manifest_bytes)
            if not signature_valid:
                reasons.append("manifest_signature_invalid")
            expected = {_MANIFEST_PATH, _ATTESTATION_PATH, *(entry.path for entry in manifest.entries)}
            if set(names) != expected:
                reasons.append("archive_entry_set_mismatch")
            for entry in manifest.entries:
                content = archive.read(entry.path)
                if len(content) != entry.size_bytes or _digest(content) != entry.sha256:
                    reasons.append("entry_hash_mismatch")
                    break
                if any(marker in content.lower() for marker in _FORBIDDEN_PUBLIC_MARKERS):
                    reasons.append("private_field_marker")
                    break
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, zipfile.LargeZipFile):
        if not reasons:
            reasons.append("pack_unreadable")
    if not reasons:
        reasons.append("verified")
    return PackVerification(
        valid=reasons == ["verified"],
        pack_sha256=pack_sha256,
        release_id=release_id,
        entry_count=entry_count,
        signature_valid=signature_valid,
        reason_codes=tuple(reasons),
    )
