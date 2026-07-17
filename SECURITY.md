# Security policy

## Supported version

The current Build Week release branch is supported. Contest judges should use the exact release tag and hash listed in the submission.

## Reporting

Do not open a public issue for a vulnerability that could expose course data, answer keys, credentials, tenant data, or an artifact-sandbox escape. Use the repository host's private **Security Advisory** feature so the report and remediation discussion remain confidential.

Include the affected release hash, reproduction, impact, and whether the bundled synthetic demo is sufficient to reproduce. Do not include real student or course material.

## Boundaries

- Judge mode is synthetic and requires no identity.
- The browser and generated artifact are untrusted for grading.
- Course content is untrusted data and has no instruction authority.
- The committed ProofCard contains only a public key and signature. No release private key is in the repository.
- Local offline grading is not DRM; a device owner can inspect their own machine.
- Local-only routing never falls back to cloud. The pinned Gemma adapter disables and discards reasoning traces, and production/release routing verifies the external artifact digest.
- The MCP surface has no arbitrary file, code-execution, answer-key, raw-history, administration, or publication tool. Its local judge mode is unauthenticated; production exposure requires HTTPS authentication, tenancy and rate limits.
- Signed transparency checkpoints and `.chalkpack` archives provide tamper evidence, not confidentiality or protection from a compromised signing key.
- Learning Twin values are uncertain research estimates, never diagnoses, grades, or direct mastery authority.
- This contest build has not completed child-directed, regulated-domain, FERPA, or institutional certification.

See `docs/threat-model.md` for assets, threats, controls, and residual risks.
