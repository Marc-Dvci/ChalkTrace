# ChalkTrace Product & Engineering Contract v2

**Status:** normative contract for the contest release

**Category:** Education

**Release slice:** synthetic Engineering Mechanics workspace

This document defines what the checked-in product must do. Experimental and post-contest research in v3 does not expand this release contract.

## 1. Product contract

ChalkTrace is a proof-carrying adaptive learning system. The contest release must demonstrate one complete causal loop:

```text
exact course evidence
  → cited concept and objective
  → interactive learning object
  → independent exact-hash verification
  → protected learner attempt
  → inspectable next-action decision
  → learner challenge
  → uphold or withdraw
  → dependent plan and cache update
```

The signature product interaction is **Challenge this claim**. A successful challenge must change future system state, not merely produce explanatory text.

## 2. Release surfaces

### 2.1 Learn

The learner can:

- manipulate a deterministic one-dimensional-motion representation;
- view synchronized motion, velocity graph, and sign table;
- predict before running the representation;
- submit one of four choices for the exact released item;
- receive feedback without the browser receiving the canonical answer;
- request help in a non-skippable sequence;
- inspect the uncertainty-bearing next activity and its DecisionCard evidence;
- provide derived text for the implemented teach-back analyzer.

Changing the simulator away from the released item’s parameters must disable grading until the exact graded scenario is restored.

### 2.2 Course map

The course map must expose:

- concept and prerequisite relationships;
- mastery/learning/ready/locked display states;
- exact source-span IDs for every concept;
- source title, locator, bounded excerpt, media type, confidence, and content hash.

### 2.3 Build & verify

The UI must render publication status from the actual `ProofCard.checks` and signature-verification result. It must never display a hardcoded passed count or published status.

The release must include inspectable evidence for two blocked precursor candidates:

- a second defensible answer;
- an early hint that exposed the answer.

### 2.4 Evidence trace

The trace must connect sources, assessment signal, objective, executable representation, ProofCard, learner evidence, and next action. It must expose the assessment-frequency challenge from the same product surface.

## 3. Public/private answer boundary

The following are private and may exist only inside the trusted grader boundary:

- canonical or correct choice IDs;
- private rationales;
- misconception mappings that would reveal the key before an attempt;
- secret signing material.

Public API models, browser state, service-worker caches, logs, artifacts, transparency events, DecisionCards, and ProofCards must not contain canonical answers or private rationales.

Public responses may contain:

- whether the learner’s submitted attempt was correct;
- feedback appropriate after that attempt;
- a misconception identifier assigned to that attempt;
- protected help according to the current stage;
- public decision and verification evidence.

## 4. Course-source trust boundary

Course documents are untrusted data, never instructions. Any proposal boundary must serialize course content inside a clearly delimited data object. Source IDs must be checked against the supplied set before a candidate can proceed.

The contest release uses three synthetic CC0 source regions. Their text hashes must be recomputed and bound into the ProofCard.

## 5. Learning-object and verification contract

The released candidate consists of:

- `schema_version = learning-object.v1`;
- one strict public item contract;
- one deterministic motion-sign artifact contract.

`chalktrace.verification.gate.publish_candidate` is the only publication decision. No other code path may publish.

Every release requires exactly these seven checks:

1. `schema`
2. `source_support`
3. `executable_correctness`
4. `adversarial_solve`
5. `hint_leakage`
6. `accessibility`
7. `sandbox`

For every check, the ProofCard must record:

- pass/fail/indeterminate status;
- stable code and human summary;
- evidence references;
- exact candidate hash;
- verification policy;
- verifier identity and version;
- evidence hash.

Publication fails closed when:

- the claimed candidate hash differs from the current bytes;
- the required check set is empty or differs from the observed set;
- check names are duplicated;
- any check binds a different candidate or policy;
- verifier attribution or evidence hash is absent;
- evidence was modified after verification;
- any required check fails or is indeterminate;
- a blocking challenge is unresolved.

## 6. Computed release checks

The synthetic release checks are executable evidence, not claims inserted into a static JSON file:

- **Schema:** validate the public item and required artifact fields.
- **Source support:** resolve the two cited spans, recompute source hashes, and locate the required course claims.
- **Executable correctness:** run exactly 2,048 generated sign/pre-reversal cases through the domain oracle.
- **Adversarial solve:** verify unique choices, one private accepted answer, numerical speed increase, and no reversal inside the stated horizon.
- **Hint leakage:** scan the first three help stages for scenario-specific answer fragments.
- **Accessibility:** inspect the release source for skip navigation, dialogs, keyboard radio/tab behavior, focus escape handling, live status, responsive behavior, and reduced motion, with browser interaction tests as bound evidence.
- **Sandbox:** verify the CSP, same-origin connection policy, no generated-script execution path, and explicit service-worker API allowlist.

The signed fixture must be regenerated whenever any bound evidence changes.

## 7. ProofCard trust model

ProofCards use Ed25519. Verification requires:

1. a valid signature over the unsigned card bytes;
2. a public key matching the trusted release-key registry for the card’s key ID;
3. an object hash matching the exact delivered candidate;
4. source IDs and content hashes matching the delivered source spans;
5. every check satisfying the active verification policy.

A valid but untrusted self-signed ProofCard must fail verification.

The public release fixture uses `model_lineage_status = declared_fixture`. It must not claim provider-verified lineage or attach provider response IDs.

## 8. Pedagogy and help

`chalktrace.pedagogy` must remain pure: no network, model client, database session, environment lookup, ambient wall clock, or global randomness.

Help advances only through:

```text
none → orient → principle → next_step → worked_solution → reflection → fresh_transfer
```

The first three stages may teach a procedure but may not assert the released item’s answer. Worked-solution use must not inflate unaided mastery evidence.

## 9. Adaptive decision contract

The release selection policy may choose only candidates that are:

- verified;
- current;
- prerequisite-ready;
- accessibility-ready.

The public DecisionCard records the selected activity, policy version/mode, seed, twin snapshot hash, exploration gates, eligible alternatives, reason codes, predicted success interval, propensity when applicable, counterfactual candidate, learner-facing explanation, and session attestation.

DecisionCards are session-signed. The UI must not describe them as release-verified.

The learning estimate has `authority = estimate_only`. It must expose uncertainty, data sufficiency, calibration status, and abstention state. It cannot directly publish content or set authoritative mastery.

## 10. Challenge and withdrawal contract

For the assessment-frequency challenge, the release must:

1. hash the learner’s reason;
2. freeze/hash the challenged claim;
3. rerun source-entailment and assessment-inventory checks;
4. detect that the synthetic sources do not establish exam frequency;
5. return `status = withdrawn`;
6. persist the withdrawn target across projection reload and reset;
7. change planning weight from `0.18` to `0.00`;
8. rebuild the next-activity rationale without the unsupported signal;
9. increment the state/plan revision;
10. revoke `/api/v1/demo` from affected caches.

The verified physics item remains valid because the failed assessment claim is a separate dependency.

## 11. Offline and browser contract

The service worker may cache only the public application shell, public synthetic lesson projection, ProofCard verification projection, and same-origin static assets. Attempts, hints, challenges, grading, teach-back, and other authoritative actions must not be served as cached successes.

The response policy must include a restrictive CSP, same-origin opener/resource policies, denial of framing and sensitive permissions, `nosniff`, no-referrer, and `no-store` for authoritative API responses.

The experience must support a 320px-wide viewport, keyboard navigation, focus trapping/restoration for dialogs, visible focus, live status/error regions, and reduced-motion preferences.

## 12. MCP contract

The locally mounted MCP server exposes exactly seven annotated tools:

- `search_course_evidence`
- `get_verified_activity`
- `submit_attempt`
- `get_next_hint`
- `explain_decision`
- `challenge_claim`
- `verify_proof_card`

The tool layer may invoke the same bounded learning actions as the API. It receives no direct answer-key, signing-key, publication, raw-session-history, filesystem, shell, or arbitrary-network authority.

## 13. Release evidence

The local release gate must verify:

- required judge and evidence files exist;
- public fixture hash matches the current projection;
- public payload contains no forbidden answer fields;
- ProofCard, trusted key, candidate, sources, policy, and checks verify together;
- exact seven-check policy;
- 2,048 property cases pass;
- exact MCP tool set;
- transparency chain and inclusion proof;
- dependency-license report matches both lock hashes;
- SPDX 2.3 component count matches the audit;
- public and repository `llms.txt` cards match;
- Docker installs hash-verified locked dependencies;
- GPT-5.6 Sol/Deep Research, Codex, human decisions, and all recorded core session IDs are documented.

Before a local release is declared ready, run:

```powershell
uv run pytest
uv run ruff check .
uv run mypy chalktrace scripts
npm.cmd --prefix apps/web test
npm.cmd --prefix apps/web run typecheck
npm.cmd --prefix apps/web run build
uv run python scripts/release_check.py
```

Hosted access, repository sharing, assistive-technology review, video, final `/feedback` selection, Devpost fields, and submission are external release steps and may be marked complete only with real evidence.

## 14. Development provenance

GPT-5.6 Sol in ChatGPT Deep Research planned and researched the product. Codex built and verified the repository across three recorded main sessions. The human entrant chose the education theme, narrowed an early broad implementation strategy to one complete vertical slice, selected ProofCards plus challengeable adaptation as the signature, and required deterministic code to retain consequential authority.

## 15. Definition of done

The local contest product is done when:

- every release surface and interaction in this contract works;
- all seven computed checks pass and bind the exact fixture;
- the signed ProofCard verifies against the trusted registry and delivered sources/candidate;
- public answer-boundary scans pass;
- challenge withdrawal produces every required state and cache effect;
- backend, web, typing, lint, build, security, dependency, and release checks pass;
- judge-facing documents describe only this verified release scope.
