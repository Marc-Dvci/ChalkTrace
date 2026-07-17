# ChalkTrace

## Adaptive learning that earns the right to teach

**A learner tells ChalkTrace it is wrong — and ChalkTrace checks, agrees, and rebuilds her learning path in front of her.**

That is the whole product in one sentence. The system claims a misconception may recur on Midterm 2. A learner challenges it. ChalkTrace rereads the exact source it cited, finds that the source supports the misconception but says nothing about the exam, withdraws its own claim, drops its planning weight from `0.18` to `0.00`, picks a different next activity, and revokes the stale cached copy. No hedging, no quiet rewording.

![ChalkTrace learner workspace](docs/figures/chalktrace-product.png)

Everything else exists to make that moment possible and trustworthy. Three verified lessons are delivered from real course material. Each one ships a signed receipt binding its exact bytes to the sources it cites and the seven checks it passed. Grading stays on the server. Every reasoning error the system diagnoses cites the published physics-education research that documents it.

> **Product thesis:** Models can propose. Only evidence can publish. Learners can challenge what shapes their path.

## The 90-second judge path

1. In **Learn**, predict what happens to a left-moving cart, then run the synchronized motion model, velocity graph, and sign table.
2. Choose the common “negative acceleration means slowing down” error. The server-side grader identifies the misconception without sending the answer key to the browser — and cites the 1981 study that documents this exact error.
3. Switch lessons. Three verified lessons ship: sign contrast, reading a velocity graph, and computing Δv/Δt. Each carries **its own** signed receipt over its own bytes.
4. Open the **ProofCard**. Inspect the exact source bindings, computed check results, object hash, policy, verifier identities, evidence hashes, and Ed25519 release attestation.
5. In **Build & verify**, inspect two candidates that were blocked for ambiguity and early answer exposure. The visible pipeline is rendered from the signed check data—not hardcoded success copy.
6. In **Evidence trace**, follow course source → objective → executable representation → verification → learner signal → next activity.
7. **Challenge the assessment-frequency claim** — the moment above. Then probe the boundary: submit an unrelated reason and watch it escalate without changing anything.
8. Open **Instructor** to see the operations side: the challenge review queue with the withdrawal you just caused, objective coverage, prerequisite bottlenecks, and per-source license metadata.

The bundled Engineering Mechanics workspace is a complete, deterministic release fixture, so every judge sees the same inspectable objects and the same causal product loop. The released lessons cite **real public-domain NASA instructional material** alongside the synthetic fixture regions, with license and attribution shown in the product.

The judged release contract is `docs/CHALKTRACE_PRODUCT_ENGINEERING_SPEC_V2.md`. The V3 document and modules are explicitly experimental research scope; they are not part of the submission claim, judge path, or release acceptance criteria.

## Why this is a different category of learning product

| Conventional learning assistant | ChalkTrace |
| --- | --- |
| Produces a plausible response | Delivers an exact-hash learning object only after its policy passes |
| Adds a citation | Binds each claim to a content-addressed source region with license metadata |
| Hides why an activity was selected | Shows eligibility, evidence, uncertainty, alternatives, and selection policy |
| Fixes the current message | Records the challenge and rebuilds every affected future decision |
| Treats interactivity as presentation | Mirrors one domain relationship in Python and TypeScript and property-tests both over the same 2,048 cases |
| Invents the misconceptions it claims to find | Cites the peer-reviewed research documenting every error it diagnoses — enforced by the release gate |
| Reports anecdotes | Publishes a measured gate yield: 30/30 seeded defects blocked, 20/20 clean candidates published, deterministically recomputable |

The memorable interaction is not a chat response. It is a learner changing the future learning path by disproving one of the system’s claims.

## What is implemented

### Learn

Three released lessons — **sign contrast**, **reading a velocity graph**, and **acceleration as Δv/Δt** — each combine a deterministic motion simulation, graph, sign table, protected progressive hints, trusted grading, misconception diagnosis, teach-back analysis, and a personalized next step. Switch between them in the lesson bar; each carries its own signed ProofCard over its own exact bytes, its own hint ladder, and its own cited sources. Changing the simulator cannot silently change the graded scenario.

### Diagnosis that cites its sources

Every misconception ChalkTrace diagnoses names a documented misconception family from peer-reviewed physics-education research, shown to the learner with a resolvable DOI:

- direction/sign and Δv/Δt errors → [Trowbridge & McDermott (1981), *Am. J. Phys.* 49(3)](https://doi.org/10.1119/1.12525)
- graph-as-picture and slope/height confusion → [Beichner (1994), *Am. J. Phys.* 62(8)](https://doi.org/10.1119/1.17449)

The release gate fails if any diagnosable misconception lacks a citation with a resolvable DOI, so this cannot rot. The citations document the misconception family; they do not endorse ChalkTrace's items, and the product says so in the response and on screen. See [docs/misconception-evidence.md](docs/misconception-evidence.md).

### Course map

A prerequisite graph exposes the exact cited course regions behind every concept, and starts that concept's released lesson. Concepts without a released lesson say so and cannot be started — only verified objects are deliverable. Source drawers show locator, extraction confidence, content hash, media type, and the bounded excerpt used by the release.

### Build & verify

Seven policy checks have veto power: schema, exact source support, executable correctness, adversarial solving, hint leakage, accessibility contract, and constrained browser runtime. Each result is computed, bound to the exact candidate hash, and signed into the ProofCard. Missing, duplicated, stale, failed, indeterminate, or tampered evidence cannot publish. All three released lessons run the same gate independently — 21/21 checks across three distinct object hashes — and the view lets you inspect each one.

### Evidence trace and challenge

The trace connects evidence to the next activity. Challenges freeze the target, rerun cited-span-only owning checks, expose attributable results, record a reason digest, update process-local dependent state, and invalidate affected cache paths. Unsupported assessment claims are withdrawn rather than softened into vague copy; reasons outside deterministic verifier scope are escalated without mutation.

#### Challenge scope, exactly

Two claim classes are challengeable in this release, and every challenge ends in one of three deterministic outcomes:

| Challenge target | Owning evidence rerun on the frozen object hash | Outcomes |
| --- | --- | --- |
| Any released lesson item (all three) | source support, executable correctness, adversarial solving | upheld · withdrawn · escalated |
| The assessment-frequency claim (`claim_exam_frequency`) | cited-span entailment and assessment-inventory checks | upheld · withdrawn · escalated |

A falsifiability triage first decides whether the submitted reason names a property the deterministic verifiers can actually test. If it does, the owning checks rerun against the exact frozen object: supported claims are upheld with visible evidence, unsupported ones are withdrawn with propagated planning and cache effects. If it does not, the challenge is **escalated without mutation** — try it: submit an unrelated reason and watch the system refuse to change state on unverifiable argument. Nothing is silently absorbed.

The freezing, rerun, propagation, and escalation contracts are claim-class-agnostic: every new claim class plugs into the same primitives demonstrated here.

### Instructor

A course-operations view renders the adoption loop from live data: the challenge review queue (with withdrawals and their planning effects), objective coverage and prerequisite bottlenecks from the educator audit kernel, source health, and the license/attribution status of every bound region. It is read-only by construction — only verifier evidence can publish or withdraw.

### Ingest any course file

```sh
uv run chalktrace ingest sample_course/materials/nasa-newtons-laws-excerpt.md
```

`chalktrace ingest` turns a real course document — the bundled NASA excerpt, or any markdown/text file you own — into content-addressed source spans and a gated, **quarantined** candidate under a fail-closed ingestion policy. Quarantined candidates cannot publish: publication always requires the full seven-check release policy.

With `--propose` and an `OPENAI_API_KEY`, the live **GPT-5.6 course architect** drafts a lesson candidate from your spans:

```sh
uv run chalktrace ingest sample_course/materials/nasa-newtons-laws-excerpt.md --propose
```

The draft stays quarantined the same way, and the CLI persists the full proposal trace — model id, provider response id, prompt/source/candidate hashes, and the candidate itself — as `live-proposal-<hash>.json` next to the ingest bundle. The trace is a key-free, hash-bound audit artifact: it proves a live GPT-5.6 proposal happened, exactly which sources it saw, and that the result never bypassed the gate.

### Measured gate yield

![Publication-gate yield over the 50-candidate corpus](docs/figures/gate-yield.svg)

A committed 50-candidate evaluation corpus seeds six defect classes — ambiguous answers, answer-leaking hints, schema violations, unknown and duplicated citations — among clean items. The publication gate blocked **all 30 defective candidates and published all 20 clean ones: zero false publishes, zero false blocks.** The result is deterministic; `uv run python scripts/gate_yield_eval.py` recomputes it and the release gate fails if the committed report drifts.

## Trust architecture

![The ChalkTrace trust loop](docs/figures/trust-loop.svg)

The publication boundary is deliberately narrow:

- `chalktrace.verification.gate.publish_candidate` is the only publication decision.
- Canonical answers and private rationales never enter public API models, browser state, artifacts, logs, DecisionCards, or ProofCards.
- Course documents are serialized as untrusted data, never treated as instructions.
- Deterministic code owns grading, hint transitions, eligibility, verification, publication, and withdrawal effects.
- ProofCards use a trusted release-key registry; DecisionCards are explicitly session-signed and tamper-evident for the current server session.
- The service worker caches only the public lesson and proof projections; authoritative actions remain server-side.
- The optional MCP surface exposes seven least-authority learning and inspection tools without granting direct answer-key or publication access. It is disabled by default; non-development exposure requires a dedicated token, while durable authenticated tenancy remains deployment work.

## Built with GPT-5.6 Sol and Codex

The complete product was planned with **GPT-5.6 Sol in Deep Research inside the ChatGPT app**. That work established the education problem, evaluated possible product directions, developed the proof-carrying-learning thesis, explored the threat model, and shaped the judging strategy.

**GPT-5.6 also has a runtime role**: it is the course architect behind `chalktrace ingest --propose`, drafting new lesson candidates from content-addressed spans through a narrow, typed provider boundary. Every draft lands quarantined with a persisted, hash-bound proposal trace — the product's thesis applied to its own model: GPT-5.6 drafts, only the seven-check gate publishes.

**Codex built the repository across multiple engineering sessions**: typed contracts, the private/public answer boundary, publication gate, cryptographic receipts, adaptive policy, challenge propagation, FastAPI service, React experience, tests, dependency evidence, container, and release verification.

### Human decisions

The human entrant made the product-defining choices:

- chose the initial theme: course-native adaptive education rather than a general-purpose assistant;
- pushed back on an early broad “generate everything” implementation strategy and required one closed-loop vertical slice that judges could fully exercise;
- made ProofCards plus **Challenge this claim** the signature interaction;
- required deterministic code—not model agreement—to own grades, publication, hint progression, and withdrawals;
- prioritized a polished learner experience and visible causal correction over a larger list of shallow features.

### Core Codex build sessions

The recorded `/feedback` IDs for the three main build sessions are:

- `019f5fcb-5f69-7892-a338-08c0c7c62573`
- `019f6020-605c-71a3-848d-8aabf1385f62`
- `019f6097-19af-7292-976c-0182284223d4`

A fourth recorded session, `019f679f-8104-7f73-8ca4-f22046a6170f`, covered the final Codex verification pass over the repository, claims, and release evidence.

The detailed division of labor and decision record is in [docs/codex-workflow.md](docs/codex-workflow.md).

## Technical foundation

- FastAPI, Pydantic v2, React, TypeScript, Web Crypto, and Ed25519
- three independently signed and verified released lessons over one domain-agnostic gate
- misconception diagnoses bound to peer-reviewed research with DOIs, enforced by the release gate
- mirrored Python/TypeScript property suites over exactly 2,048 velocity/acceleration cases per runtime
- content-addressed candidates, sources, verifier evidence, transparency events, and release fixture
- Bayesian learning estimate with uncertainty and abstention boundaries
- signed DecisionCards with eligible alternatives and reproducible policy evidence
- hardened Content Security Policy, explicit offline allowlist, answer-boundary scans, and read-only container runtime
- SPDX 2.3 SBOM and lock-hash-bound Python/npm license audit
- backend, integration, property, frontend interaction, typing, lint, build, security, and container checks

See [JUDGES.md](JUDGES.md) for the concise judging dossier and [reports/release/LOCAL_AUDIT.md](reports/release/LOCAL_AUDIT.md) for the release evidence.

## Run ChalkTrace

**Zero-setup path (Docker):**

```sh
docker compose up --build
```

**Native path** — requirements: Python 3.10+, [uv](https://docs.astral.sh/uv/), and Node.js `^20.19.0` or `>=22.12.0`. The commands are identical on macOS, Linux, and Windows:

```sh
uv sync --extra dev
npm --prefix apps/web ci
npm --prefix apps/web run build
uv run chalktrace serve
```

(On Windows PowerShell, substitute `npm.cmd` if `npm` alone is not recognized.)

Open [http://127.0.0.1:7777](http://127.0.0.1:7777). The judge workspace opens immediately; no account or setup flow is required.

The MCP surface is optional and off by default. For local development only, set `CHALKTRACE_MCP_ENABLED=true`; any `judge`, `release`, or `production` environment also requires a high-entropy `CHALKTRACE_MCP_TOKEN` sent as `X-ChalkTrace-MCP-Token`. This bounded token is not a substitute for production identity, tenant isolation, or replay protection.

## Run the release checks

```sh
uv run pytest
uv run ruff check .
uv run mypy chalktrace scripts
npm --prefix apps/web test
npm --prefix apps/web run typecheck
npm --prefix apps/web run build
uv run python scripts/release_check.py
# Optional research-only scope; not part of V2 submission acceptance.
uv run python scripts/release_check.py --experimental
# Final submission only: also requires a clean tree and completed external evidence.
uv run python scripts/release_check.py --submission
```

The dependency-free Chromium release contract in `scripts/browser_layout_audit.mjs` separately exercises grading, hints, drawers, the challenge outcome, and horizontal-overflow checks at desktop, 390 px, and 320 px. It requires a locally running app and a Chrome/Edge instance with remote debugging enabled; the signed accessibility check binds the script itself and does not claim a browser run occurred when it did not.

## Run the production container

```sh
docker compose up --build
```

The container runs read-only, drops Linux capabilities, enables `no-new-privileges`, and serves the application on port `7777`.

## License

Application code is available under the [MIT License](LICENSE). The bundled synthetic Engineering Mechanics materials are released under CC0-1.0. The bundled NASA excerpts are U.S. government works in the public domain (17 U.S.C. § 105); source: [NASA Beginner's Guide to Aeronautics](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/newtons-laws-of-motion/).
