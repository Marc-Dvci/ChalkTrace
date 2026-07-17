from __future__ import annotations

import zipfile
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from chalktrace.packs import build_chalkpack, verify_chalkpack


def build(path: Path, key: Ed25519PrivateKey):
    return build_chalkpack(
        output_path=path,
        release_id="release-test",
        created_at="2026-07-14T12:00:00Z",
        files={
            "course/lesson.json": b'{"title":"Signed motion"}',
            "proofs/card.json": b'{"proof_id":"proof_1"}',
        },
        private_key=key,
        key_id="test-pack-key",
        transparency_root="sha256:" + "a" * 64,
    )


def test_pack_bytes_are_reproducible_and_signature_verifies(tmp_path: Path) -> None:
    key = Ed25519PrivateKey.generate()
    first = build(tmp_path / "one.chalkpack", key)
    second = build(tmp_path / "two.chalkpack", key)
    assert first.pack_sha256 == second.pack_sha256
    assert (tmp_path / "one.chalkpack").read_bytes() == (tmp_path / "two.chalkpack").read_bytes()
    verification = verify_chalkpack(tmp_path / "one.chalkpack")
    assert verification.valid is True
    assert verification.signature_valid is True


def test_changed_entry_cannot_reuse_manifest_signature(tmp_path: Path) -> None:
    key = Ed25519PrivateKey.generate()
    source = tmp_path / "source.chalkpack"
    build(source, key)
    tampered = tmp_path / "tampered.chalkpack"
    with zipfile.ZipFile(source) as original, zipfile.ZipFile(tampered, "w") as changed:
        for info in original.infolist():
            content = original.read(info.filename)
            if info.filename == "course/lesson.json":
                content = b'{"title":"Tampered"}'
            changed.writestr(info, content)
    verification = verify_chalkpack(tampered)
    assert verification.valid is False
    assert "entry_hash_mismatch" in verification.reason_codes


def test_unsafe_path_and_private_answer_marker_are_rejected(tmp_path: Path) -> None:
    key = Ed25519PrivateKey.generate()
    for files in (
        {"../escape.json": b"{}"},
        {"lesson.json": b'{"correct_choice_id":"secret"}'},
    ):
        try:
            build_chalkpack(
                output_path=tmp_path / "bad.chalkpack",
                release_id="bad",
                created_at="2026-07-14T12:00:00Z",
                files=files,
                private_key=key,
                key_id="key",
            )
        except ValueError:
            pass
        else:
            raise AssertionError("Unsafe public pack input must be rejected")
