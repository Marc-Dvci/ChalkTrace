from __future__ import annotations

import base64
import os
from contextlib import suppress
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    PublicFormat,
    load_pem_private_key,
)


class ProductSigner:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._private_key = self._load_or_create()
        public = self._private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        self.public_key = base64.b64encode(public).decode("ascii")
        self.key_id = "chalktrace-local-" + self.public_key[:12].replace("/", "_")

    def _load_or_create(self) -> Ed25519PrivateKey:
        if self.path.exists():
            loaded = load_pem_private_key(self.path.read_bytes(), password=None)
            if not isinstance(loaded, Ed25519PrivateKey):
                raise ValueError("The configured product signing key is not Ed25519")
            return loaded
        private_key = Ed25519PrivateKey.generate()
        encoded = private_key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption())
        descriptor = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            os.write(descriptor, encoded)
        finally:
            os.close(descriptor)
        with suppress(OSError):
            os.chmod(self.path, 0o600)
        return private_key

    @property
    def private_key(self) -> Ed25519PrivateKey:
        return self._private_key
