from __future__ import annotations

import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from chalktrace.sample import LESSONS, unsigned_lesson_proof_card
from chalktrace.verification.proof import sign_proof_card

ROOT = Path(__file__).resolve().parent.parent
EXPECTED = ROOT / "sample_course" / "expected"
KEY_ID = "chalktrace-product-sample-2026-07"


def main() -> None:
    """Create public release evidence for every released lesson; the one-time private key is never persisted."""

    private_key = Ed25519PrivateKey.generate()
    signed_cards = {
        spec.lesson_id: sign_proof_card(unsigned_lesson_proof_card(spec), private_key, KEY_ID)
        for spec in LESSONS
    }
    flagship = signed_cards[LESSONS[0].lesson_id]
    if any(card.attestation is None for card in signed_cards.values()):
        raise RuntimeError("Signing did not produce an attestation")
    EXPECTED.mkdir(parents=True, exist_ok=True)
    (EXPECTED / "proof-card.json").write_text(
        flagship.model_dump_json(indent=2) + "\n", encoding="utf-8"
    )
    additional = {
        lesson_id: json.loads(card.model_dump_json())
        for lesson_id, card in signed_cards.items()
        if lesson_id != LESSONS[0].lesson_id
    }
    (EXPECTED / "proof-cards.json").write_text(
        json.dumps(additional, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    assert flagship.attestation is not None
    (EXPECTED / "trusted-release-keys.json").write_text(
        json.dumps({KEY_ID: flagship.attestation.public_key}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
