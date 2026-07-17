# ChalkTrace threat model

## Scope

This review covers the contest vertical slice and the v2 target architecture. Trust boundaries are the course source, GPT-5.6 response, browser client, representation runtime, API, private grader, verification gate, ProofCard signer, local/cache storage, hosted tenant, and release pipeline.

## Assets

- course sources and exact locators;
- learner attempts, accommodations, and misconception evidence;
- private answer keys and rationales;
- OpenAI and release-signing credentials;
- published object and ProofCard integrity;
- model-call budget;
- hosted filesystem, tenant data, and release provenance.

## Primary threats and controls

| Threat | Required control | Contest evidence |
|---|---|---|
| Indirect prompt injection in a course file | Delimited source data, developer authority, no document-driven tools, suspicious-span review | Gateway prompt and v2 ingestion contract |
| Model emits malformed or unsafe output | Strict Structured Outputs plus semantic checks; candidate remains unpublished | `OpenAIGateway`; live endpoint returns `candidate_only` |
| Publication bypass | One exact-hash, exact-check-set, fail-closed gate; no model/admin direct boolean | `verification/gate.py` and mutation-oriented tests |
| Wrong or ambiguous item | Source checks, executable/domain cases, adversarial solver, rejection on disagreement | Rejection gallery and ProofCard checks |
| Hint/feedback reveals answer | Versioned server state, staged help, item-aware leak checks | Hint API and linear-state tests |
| Browser forges correctness | Artifact reports action only; trusted API owns key and grade | Public/private sample boundary and API tests |
| Private answer reaches DOM/API | Separate public models, payload search, no grader initialization | `assert_public_payload_has_no_key`; integration test |
| ProofCard forged, substituted, or altered | Ed25519 detached attestation, trusted release-key registry, exact object/source/check bindings | Bundle, source/artifact tamper, stale-check, and untrusted self-sign tests |
| Stale challenged object remains active | Bounded process-local session withdrawal, dependency diff, reset-safe plan revision, cache deletion | API projection persistence and service-worker/browser contract tests |
| Path or tenant escape | Canonical containment, no macro execution, isolated tenants and repository contracts | Target architecture; not claimed complete in sample slice |
| Cost abuse | Disabled-by-default live route, server-held key, independent high-entropy route token | API authorization tests; production rate limiting remains deployment work |
| Sensitive logs | Structured redaction; no source text, learner free text, key, or private answer by default | No production telemetry added in sample slice |
| Supply-chain compromise | Lockfiles, vulnerability scans, lock-bound license audit and SPDX inventory | Dependency report, SPDX 2.3 SBOM, npm/pip audits; image signing remains external release work |
| Local model substitution | Pinned size/SHA-256, cached full digest in production/release, model execution BOM | Gemma artifact diagnostic and routing tests |
| Reasoning trace reaches learner/log | Thinking-disabled request, final-channel-only parser, marker rejection, no trace telemetry | Adversarial Gemma/text-generation-webui boundary tests |
| MCP authority escalation | Disabled by default; dedicated token required outside development; narrow typed tools, bounded state, required impact annotations, no publish/file/code/admin tools | Mount/auth, tool-set, state, annotation and answer/session leakage tests |
| Adaptive policy harms learner | Verified eligibility constraints, calibration/overlap/shadow exploration gate, signed DecisionCard | Decision and off-policy guardrail tests |
| Raw teach-back media persists | Implemented endpoint accepts derived text only; explicit retention status | Teach-back domain and API privacy tests |
| Portable pack traversal/tamper | Canonical paths, fixed archive profile, signed canonical manifest, exact entry hashes | Reproducibility, traversal, signature-reuse and tamper tests |

## Residual risks

1. The browser app is not a security boundary against a determined learner; the answer-protection promise covers the ordinary learning interface.
2. The sample service worker deletes withdrawn demo projections, but it does not apply signed revocation deltas to a complete offline pack. The UI does not claim that unfinished transport is active.
3. The sample server uses process-local session state. Production requires durable, authenticated, tenant-scoped state and replay protection.
4. A GPT-5.6 adversarial pass is correlated evidence, not formal proof. Executable and human checks remain necessary by risk class.
5. A one-time release signature proves attestation by that key, not educational truth. The ProofCard exposes which checks produced the claim.
6. The optional MCP surface has a deployment token but no durable tenant isolation, identity-level authorization, or replay protection and must not be exposed as an institutional service unchanged.
7. PaddleOCR, speech/Realtime, federated learning, secure aggregation and a formally reviewed DP mechanism are design lanes, not shipped controls.

## Release tests

- dependency and secret scan;
- exact answer-key search over browser build and public responses;
- ProofCard tamper test;
- publication check mutation test;
- forged choice and unknown/withdrawn item tests;
- CSP/sandbox and postMessage fuzzing when the iframe runtime lands;
- path/symlink and parser bomb tests when ingestion lands;
- clean-room Docker/native tests;
- withdrawal and offline-revocation drill before claiming the full offline pack.
