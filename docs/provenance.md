# Build provenance

## Contest period

The official submission period is July 13, 2026 09:00 PT through July 21, 2026 17:00 PT. This repository was created as the Build Week project. The v0 planning files are preserved and marked as a baseline; the v2 plan and application implementation are in-period work.

Before submission, attach the public repository commit chronology and the core Codex session `/feedback` ID. If any external component is later imported, enumerate its pre-existing state and isolate the in-period extension in this document.

## Sample data

The mechanics lecture and quiz feedback are original synthetic text. No real learner record, institution name, instructor content, past exam, trademarked interface, music, or third-party course asset is included.

## Local research datasets

The untracked `datasets/data/` tree was added on 2026-07-14 and is not part of the bundled sample or
release container. Aggregate checksums and counts are recorded in
`reports/release/education-dataset-audit.json`; raw learner/question rows are never emitted by the
audit. The configured ASSISTments, Eedi, and EdNet Kaggle mirrors all report `Unknown` license.
Canonical ASSISTments requests attribution; canonical EdNet states CC BY-NC 4.0 research; Eedi's
official competition terms require explicit acceptance. These files were not used to train a
submission model and remain blocked pending authoritative exact-file provenance and contest-use
authorization.

## Proof attestation

`sample_course/expected/proof-card.json` was signed once with an ephemeral Ed25519 private key. Only the raw public key and signature are committed. The private key was not written to the workspace and cannot be reconstructed from repository data. Any modification to the canonical ProofCard payload invalidates the signature and the test suite.

This is a development/release-evidence key for the sample, not an institutional identity certificate.
