# ChalkTrace release verification report

**Verification date:** 2026-07-16

**Scope:** exact local contest tree after final implementation pass and release re-signing

**Result:** **PASS**

## Release identity

- Fixture projection: `sha256:d613314d8aef08aa74e94363b0613ee40f88583778e0c04a173aaee8b9042f50`
- ProofCard: `proof_motion_sign_v3`
- ProofCard attestation: valid against the committed trusted release-key registry
- Rebuilt container image: `sha256:7ecaa0c473f1aa5a86b06ba333d6dd9f27dc4d5fed10d02c04649049849106cb`
- Verification policy: exactly seven required checks
- Executable domain cases: exactly 2,048

The fixture hash covers the current public synthetic demo projection. The final repository commit/tag remains an external release identity and must be recorded after the tree is committed.

## Validation results

| Check | Command/evidence | Result |
| --- | --- | --- |
| Backend/unit/integration/property tests | `uv run pytest` | 171 passed |
| Python lint | `uv run ruff check .` | passed |
| Python static typing | `uv run mypy chalktrace scripts` | passed across 63 source files |
| Web interaction/property tests | `npm --prefix apps/web test` | 17 passed |
| TypeScript typing | `npm --prefix apps/web run typecheck` | passed |
| Production web build | `npm --prefix apps/web run build` | passed; 18 modules transformed |
| npm vulnerability audit | `npm audit --audit-level=high` | 0 vulnerabilities |
| Python vulnerability audit | `pip-audit -r requirements.lock --disable-pip` | no known vulnerabilities |
| Dependency license/SBOM audit | `scripts/audit_dependency_licenses.py` | 51 Python + 165 npm packages, 0 exceptions |
| Exact release gate | `scripts/release_check.py` | passed, 0 failures |
| Browser product-flow audit | `scripts/browser_layout_audit.mjs` | 7/7 interactions passed |
| Responsive layout audit | desktop 1440px + mobile 390px/320px across all four views | no document overflow or escaped elements in any of the ten layout snapshots |
| Container build | `docker compose build` | passed from hash-locked Python dependencies and npm lock |
| Container smoke | health, ProofCard verification, assessment challenge | `ok`, proof valid, challenge withdrawn, cache revoked |

## Verification and trust

- All seven ProofCard results are computed from candidate, source, domain, hint, frontend, and browser-policy evidence, then compared with freshly recomputed repository evidence before acceptance.
- Every check binds the exact object hash, policy, verifier identity/version, evidence references, and evidence digest.
- The UI derives publication state and pass counts from ProofCard data plus signature verification.
- A changed candidate, changed source, stale policy, tampered evidence, failed/indeterminate result, or untrusted self-signature blocks publication in focused tests.
- The public demo projection contains no canonical answer, correct-choice field, or private rationale.
- DecisionCards are session-signed and the UI labels that scope accurately.
- The cited-span-only assessment-frequency challenge exposes attributable failures, persists its process-local withdrawal, changes planning weight to zero, rebuilds the rationale, increments state, and revokes the cached demo projection. Unrelated reasons escalate without mutation.

## Security, accessibility, and release checks

- Course data is delimited as untrusted input and unknown source bindings fail closed.
- Provider-boundary tests cover structured success, refusal, incomplete output, unknown source IDs, and timeout.
- CSP, same-origin policies, permission denial, no-referrer, `nosniff`, and authoritative-response `no-store` behavior are implemented.
- The service worker caches only canonical public projections and cacheable static assets; session-qualified `no-store` responses are never stored, and the UI derives readiness from actual cache entries.
- Dialog focus/escape/restore, radiogroup keys, tabs, live regions, skip navigation, visible focus, responsive reflow, and reduced motion are implemented and automatically tested or checked.
- The Docker service runs read-only, drops capabilities, uses `no-new-privileges`, installs hash-verified locked dependencies, carries the exact read-only ProofCard evidence set, and fails verification closed rather than returning 500 if evidence is missing.
- MCP is disabled by default, uses bounded process-local state, shares challenge withdrawals with the browser projection, and requires a dedicated token whenever enabled outside development.
- Raw datasets, model weights, local caches, and temporary audit profiles are excluded from release contexts.

## Competition-story evidence

- README and judge materials explicitly document GPT-5.6 Sol in ChatGPT Deep Research for planning and research.
- Codex’s implementation and verification contribution and all four recorded `/feedback` IDs — three main build sessions plus the final verification session — are documented in the README and workflow record.
- Human decisions identify the initial theme, strategy pushback, signature interaction, and deterministic authority boundary.
- The normative v2 contract now describes only the working contest release.
- Runtime copy and submission documents no longer claim provider-verified lineage for the declared fixture.
- The release makes no measured learning-gain claim.

## External release evidence

Thirteen individually listed external actions remain in `docs/submission-checklist.md`: repository access, hosted deployment/monitoring, cross-platform clean-room runs, hands-on assistive-technology review, hosted security/offline checks, optional hosted MCP verification if shown, video and IP review, release tag/hash, the single Devpost `/feedback` selection, Devpost fields, live-rule recheck, and final submission confirmation.
