# ChalkTrace V3 — Intelligence, Verification, and Local-First Product Contract

**Status:** Implementation and research expansion governed by the normative V2 trust contract; V2 wins on conflict  
**Date:** 2026-07-14  
**Product thesis:** A learning system should not merely generate plausible help. It should preserve the evidence behind every learning object, estimate what it does not know, choose actions under explicit constraints, and let learners falsify its claims.

This specification deliberately ignores delivery-time constraints. It describes the strongest product we would build with a large engineering and research organization. It does not convert unrun experiments into claims: every learned component begins as a challenger or shadow service and earns authority through a versioned evaluation gate.

## 1. Product invariants

These are release-blocking, not aspirations.

1. **Models propose; policy decides.** No language, embedding, reranking, OCR, speech, knowledge-tracing, or recommendation model may publish content, award mastery, reveal an answer, or bypass a constraint.
2. **No silent degradation.** A route records the requested and selected capabilities. If the selected provider cannot satisfy a required capability, privacy boundary, context length, evidence policy, or quality gate, the request fails explicitly.
3. **Every consequential decision is replayable.** Inputs, eligible alternatives, estimates, uncertainty, constraints, policy version, seed, and result are captured in a signed `DecisionCard` without private answers or hidden reasoning.
4. **Every published object is proof-carrying.** Candidate bytes, source spans, checks, tool evidence, model bill of materials, policy, and attestation are bound by content hashes.
5. **Verification is heterogeneous.** Model agreement is evidence, never proof. Executable, formal, source, browser, accessibility, privacy, and human checks remain distinct.
6. **Uncertainty causes abstention.** Unsupported citations, weak retrieval margins, out-of-distribution learners, and model disagreement narrow the action set or escalate to a human.
7. **Raw learner media is ephemeral by default.** Derived, consented claims may persist; voice, camera, handwriting, and free text expire unless the user explicitly saves them.
8. **Learning claims require delayed evidence.** Completion, time-on-task, and model confidence are not described as learning gains.
9. **Local means local.** A local-only route cannot send prompts, source spans, embeddings, learner state, telemetry, or failure traces to a cloud service.
10. **A challenge improves the system.** Every valid challenge produces a regression artifact, invalidates affected content, and can become a privacy-reviewed hard negative or pairwise preference example.

## 2. Complete product surface

### 2.1 Learner workspace

- multimodal course import with exact page, region, time, and speaker locators;
- editable curriculum, prerequisite, contrast, misconception, and evidence graphs;
- prediction, manipulation, construction, teach-back, explanation, debugging, and transfer activities;
- voice, drawing, photographed work, typed work, and accessible text equivalents;
- uncertainty-aware “Why this now?” explanations and alternative safe activities;
- progressive, server-authoritative help with fresh independent transfer;
- challenge, correction, withdrawal, export, deletion, and offline operation;
- learner-controlled privacy and compute profiles.

### 2.2 Educator intelligence

- course-wide coverage, contradiction, source drift, assessment alignment, prerequisite bottleneck, misconception, and accessibility maps;
- item health with difficulty, discrimination, ambiguity, exposure, challenge, correction, and assistance leakage evidence;
- cohort impact graph connecting source defects and prerequisite gaps to downstream objectives and assessments;
- intervention workbench showing affected learners only under approved aggregation thresholds;
- counterfactual policy comparison before rollout;
- signed approvals, withdrawals, course packs, QTI/LTI/xAPI exports, and printable fallbacks.

### 2.3 Research and operations

- provider-neutral ProofBench suites and trace replay;
- shadow and canary model comparison with paired outputs;
- calibrated offline policy evaluation and guarded online experiments;
- privacy ledger, model/data lineage, reproducibility manifests, Merkle transparency log, and signed `.chalkpack` bundles;
- regression flywheel from challenges, educator edits, verification failures, and production drift.

## 3. Hybrid model plane

### 3.1 Provider contract

All providers implement a Responses-compatible internal contract:

```text
request: task, messages/evidence, required capabilities, privacy mode,
         structured-output schema, latency/cost budget, hardware profile,
         quality floor, retention class, trace policy
response: typed output or explicit refusal/failure, usage, timing,
          provider/model/backend identity, artifact hashes, route decision
```

Supported provider classes are OpenAI cloud, OpenAI-compatible local servers, specialized local inference services, and deterministic tools. Providers expose health and capability probes. A registry, not application call sites, owns model aliases.

### 3.2 Default routing portfolio

| Workload | Preferred route | Local/private route | Authority |
|---|---|---|---|
| course architecture and falsification | GPT-5.6 Sol | strongest qualified local reasoning model | proposal only |
| representation and lesson construction | GPT-5.6 Terra/Sol | qualified gpt-oss or Gemma profile | proposal only |
| high-volume classification | GPT-5.6 Luna after parity gate | qualified local instruct model | proposal only |
| source OCR and visual layout | qualified multimodal/OCR service | PaddleOCR-VL-class local service after evaluation | spans with confidence |
| speech | OpenAI Realtime/transcription | local Whisper-class service | transcript with timestamps |
| dense retrieval | current held-out winner | Qwen3/EmbeddingGemma-class local profile | candidate retrieval only |
| reranking | current held-out winner | Qwen3 reranker-class local profile | candidate ranking only |
| safety screening | policy service | qualified safeguard model plus rules | cannot approve publication |
| formal/executable verification | domain tools | identical local tools | can pass its named check only |

Model names are configuration defaults, never hard-coded assumptions about quality. Every model must pass task-specific held-out gates, calibration checks, license review, adversarial tests, and hardware measurements before a route becomes `qualified`.

### 3.3 Hardware profiles

Profiles are explicit and user-selectable. Auto-routing may select a smaller profile only when all required capabilities remain satisfied.

| Profile | Target | Default generative model | Behavior |
|---|---:|---|---|
| `edge-8gb` | 8 GB system RAM, CPU-first | external `gemma-4-E4B-it-IQ4_XS.gguf` | short structured tasks, bounded context/concurrency, no background preload |
| `local-16gb` | 16 GB+ RAM or suitable accelerator | qualified `gpt-oss-20b` quantization | standard private workspace |
| `workstation` | modern discrete GPU | best qualified local portfolio | OCR, speech, embeddings, reranking, generation |
| `datacenter-80gb` | 80 GB-class accelerator | `gpt-oss-120b`-class route after gate | large local reasoning and batch evaluation |
| `cloud` | networked | GPT-5.6 task routes | strongest managed path with explicit consent |

The supplied low-resource artifact is registered by reference, never copied into the repository:

```yaml
model_id: local/gemma-4-e4b-it-iq4-xs
format: gguf
quantization: IQ4_XS
path: ./models/gemma-4-E4B-it-IQ4_XS.gguf
size_bytes: 4715414208
sha256: c932975bbc2f16ac87bae60078d3c7190871a3e8468566166103e0924981f183
target_profile: edge-8gb
license_status: review-required
```

The runtime refuses an attested route when the configured file differs in size or digest. Digest verification is cached against path, size, and modification time; release or institutional modes require a full digest. The adapter targets a user-managed OpenAI-compatible local server so ChalkTrace does not couple itself to one launcher.

Reasoning-capable local models are invoked with `enable_thinking=false`, `preserve_thinking=false`, and a zero/none reasoning budget when supported. The adapter consumes only the backend's final-content field, never stores `reasoning_content`, rejects unfinished or reasoning-only output, and scans the purported final answer for known thinking/channel markers. A reasoning trace is private transient computation, not product content, telemetry, evidence, or a learner explanation.

### 3.4 Route policy

The deterministic router filters in this order:

1. data residency and privacy;
2. required modalities, tool use, schema support, and context;
3. verified model artifact and provider health;
4. task-specific quality qualification and safety policy;
5. hardware and memory envelope;
6. latency, energy, and monetary budget;
7. stable deterministic tie-break.

The route produces a `ModelRouteDecision` listing eliminated alternatives and reason codes. Cloud fallback is opt-in. Local failure never leaks data to cloud.

## 4. Probabilistic Learning Twin

The twin is an evidence model, not a personality profile or psychological diagnosis.

### 4.1 State

- multi-dimensional ability posterior over course objectives;
- item difficulty and discrimination posteriors with hierarchical course priors;
- misconception evidence with confidence, decay, and source type;
- memory stability, difficulty, retrievability, and scheduled review state;
- representation exposure, assistance, response latency bands, and transfer distance;
- data sufficiency, calibration cohort, drift, and out-of-distribution flags;
- achieved mastery events, which remain distinct and monotone.

### 4.2 Estimation

- a Bayesian multi-dimensional IRT baseline updates ability and item parameters;
- an uncertainty-aware temporal knowledge-tracing challenger learns sequences;
- an FSRS-compatible memory scheduler estimates retrievability and review timing;
- hierarchical priors prevent false precision for sparse learners and new items;
- posterior predictive checks, Brier score, ECE, coverage, subgroup error, and abstention rate are continuously measured.

Learned estimates may influence a candidate feature only after beating declared baselines on learner-level held-out splits. They never set mastery or eligibility directly.

### 4.3 DecisionCards

Every planning action records:

- exact eligible and rejected alternatives;
- expected delayed recall/transfer gain and interval;
- estimated success probability and interval;
- information gain, cognitive load, review urgency, assessment value, representation distance, and misconception relevance;
- hard constraints and risk flags;
- selected policy, exploration propensity, seed, and model versions;
- counterfactual: the best alternative and why it lost;
- learner-facing explanation generated from reason codes, not hidden reasoning;
- content hash, timestamp supplied by the caller, and Ed25519 attestation.

The constrained optimizer owns the action. It may only select current, verified, prerequisite-ready content and must stay inside configured success, load, accessibility, and safety ranges.

## 5. Safe active learning

The objective balances expected delayed learning gain, information gain, review urgency, assessment value, prerequisite unlocking, cognitive load, and repetition/representation costs.

The initial production policy is deterministic. Candidate policies advance through:

1. replay on immutable traces;
2. shadow decisions with no learner effect;
3. off-policy evaluation using logged propensities, inverse-propensity weighting, and doubly robust estimates;
4. guarded canary rollout with sequential stopping and rollback;
5. bounded contextual Thompson sampling only for interchangeable, verified, low-risk alternatives.

No exploration is permitted for restricted domains, accessibility accommodations, publication checks, grading, mastery gates, answer disclosure, privacy settings, or when confidence/overlap is inadequate.

## 6. Multimodal teach-back

The product captures a learner’s explanation as typed text, voice, handwriting/photo, drawing, diagram manipulation, code, or domain-native artifact.

Processing is a staged claim pipeline:

1. local or consented transcription/OCR with region/time confidence;
2. claim and relation extraction into typed, inspectable propositions;
3. alignment to course claims, notation, and sources;
4. contradiction, omission, causal-order, unit, and transfer checks;
5. Socratic diagnostic selection from deterministic reason codes;
6. optional educator review for low confidence or high stakes.

The system critiques the submitted reasoning, never infers emotion, attention, character, or disability. Raw media expires after derivation unless saved by the learner.

## 7. Evidence fusion

Retrieval is a verification-aware cascade, not “vector search then answer”:

1. exact identifiers, formulas, quotations, and locators;
2. lexical/BM25 retrieval;
3. dense semantic and visual retrieval;
4. curriculum/evidence graph expansion;
5. cross-encoder reranking;
6. source-version and contradiction analysis;
7. minimal sufficient evidence selection;
8. claim-level entailment with calibrated abstention;
9. citation completeness and locator validation.

Each stage emits typed scores and lineage. Weak margins, conflicting versions, missing rights, or unsupported claims prevent publication. Non-commercial or research-only weights may be evaluated but cannot enter a distributable product route.

## 8. Counterexample-guided generation and falsification council

Content construction follows a CEGIS loop:

```text
immutable candidate -> independent verifiers -> typed counterexamples
-> new candidate built from specification + counterexamples -> restart every check
```

Verifiers never repair candidates in place. Domain packs provide independent evidence:

- Lean/proof assistants for formal mathematics;
- SymPy/numeric property tests and units for mathematics and science;
- Z3/SMT for logical constraints and generated cases;
- compile/run/mutation/metamorphic tests for programming;
- browser protocol, accessibility tree, sandbox, network, and replay tests for interactions;
- source entailment, contradiction, and alternate-assumption audits for conceptual content.

A GPT-5.6 falsification council may assign architect, domain critic, source critic, accessibility critic, and adversarial learner roles. It exchanges only typed claims, evidence references, and counterexamples. Votes have no publication authority.

## 9. Learning-data flywheel and ProofBench

Every challenge, edit, rejection, and drift event can produce:

- a permanent regression fixture;
- a retrieval hard negative;
- a before/after pair for preference evaluation;
- a model/prompt invalidation edge;
- a benchmark case with rights and privacy labels.

Instructor edits may train local adapters only with explicit rights and cohort policy. There is no per-learner fine-tuning. Dataset manifests record origin, consent, license, redaction, split membership, hashes, and contamination checks.

ProofBench is a provider-neutral JSONL benchmark and runner covering extraction, retrieval, citations, contradictions, reasoning, ambiguity, hints, grading, artifacts, accessibility, privacy, route behavior, knowledge estimation, planning, challenges, and withdrawal. It reports quality, calibration, abstention, latency, energy where available, and cost without collapsing them into one opaque score.

## 10. Open interfaces

### 10.1 Narrow MCP surface

The MCP server exposes least-authority tools:

- `search_course_evidence`;
- `get_verified_activity`;
- `submit_attempt`;
- `get_next_hint`;
- `explain_decision`;
- `challenge_claim`;
- `verify_proof_card`.

It never exposes private answer keys, unrestricted file access, raw learner history, generic code execution, direct publication, or administration. Each call has a workspace capability and audit event.

### 10.2 Portable bundles

A `.chalkpack` is a reproducible ZIP profile containing signed manifests, public learning objects, source permissions/locators, verification evidence, policy/model BOMs, graph data, accessible fallbacks, revocations, and optional encrypted private projections. File order, timestamps, compression settings, and canonical JSON are fixed for reproducible hashes.

The append-only transparency service batches public-safe event hashes into a Merkle tree and signs checkpoints. Inclusion proofs show membership and consistency; they do not reveal learner content and are not described as blockchain.

## 11. Privacy-preserving institutional learning

- pseudonymous learner IDs are scoped per workspace;
- aggregation enforces minimum cohorts and suppresses sparse slices;
- updates are clipped and accompanied by an explicit privacy budget ledger;
- approved federated calibration can use secure aggregation and central or distributed differential privacy;
- local model and retrieval adapters remain on device unless separately exported;
- fairness slices cover calibration, error, abstention, assistance, and accessibility outcomes rather than demographic prediction;
- privacy budget exhaustion stops the release, never silently weakens privacy.

Cryptographic secure aggregation and formal differential-privacy guarantees must be supplied by a reviewed implementation and threat model. A simulated average plus noise may be used in tests but must not be labeled secure aggregation.

## 12. Moonshot research lanes

These lanes are implemented behind explicit experimental flags and evidence gates:

- browser-resident WebGPU inference and proof checking;
- zero-knowledge proofs that a grading policy ran on committed inputs without publishing private answers;
- federated retrieval adapters and course-specific rerankers;
- graph neural curriculum representations as challengers to explicit graph heuristics;
- synthetic learner simulators and adversarial learner agents for coverage, never impact claims;
- model disagreement maps that route uncertain regions to educators;
- formally verified policy kernels and portable verifiable credentials;
- speech/translation alignment that preserves authoritative course terminology and source locators.

## 13. Explicit non-goals

- webcam emotion, attention, or engagement surveillance;
- engagement-maximizing recommenders, streak coercion, or addictive avatars;
- model voting presented as verification;
- generic chatbot wrappers;
- arbitrary generated JavaScript in the trusted path;
- black-box knowledge tracing with authority over learners;
- per-student fine-tuning or biometric profiling;
- blockchain branding without a concrete trust need;
- unverified generated media as instructional authority;
- claimed learning gains without delayed controlled evidence.

## 14. Implementation map

```text
chalktrace/
  models/          registry, manifests, providers, router, diagnostics
  learning/        Bayesian state, memory, policy, signed DecisionCards
  retrieval/       evidence index, fusion, contradiction and support
  multimodal/      ephemeral submissions and typed teach-back claims
  cegis/           immutable candidates, verifiers, counterexamples, rebuild loop
  evals/           ProofBench cases, runner, metrics, route comparisons
  flywheel/        privacy-reviewed regression and preference artifacts
  educator/        course health, item health, bottleneck and impact graph
  privacy/         aggregation contracts, cohort gates, privacy ledger
  packs/           reproducible `.chalkpack` builder and verifier
  trace/           Merkle log, checkpoints, inclusion proofs
  mcp/             least-authority tool adapter
```

The first finished vertical slice exposes all of these as real typed domain services and read-only/intentionally scoped API surfaces, with deterministic sample evidence and tests. External model/OCR/speech/formal-tool services remain adapters with honest health states until configured. The UI must make availability, route, uncertainty, provenance, and policy visible without turning the learner experience into an engineering dashboard.

## 15. Audit and promotion gates

Every subsystem ships with unit, property, contract, integration, adversarial, and privacy tests proportional to risk. Release promotion requires:

- deterministic replay and canonical serialization;
- mutation-tested fail-closed policy conditions;
- exact model artifact identity and license decision;
- provider capability and no-silent-fallback tests;
- held-out quality/calibration reports with confidence intervals;
- route parity and failure-injection tests;
- OOD/abstention and sparse-data tests for the learner twin;
- challenge-to-regression and invalidation tests;
- Merkle inclusion/consistency and bundle reproducibility tests;
- minimum-cohort and privacy-budget exhaustion tests;
- answer-key, prompt-injection, path/symlink, tenant, sandbox, and log-leakage tests;
- keyboard, screen-reader, reduced-motion, zoom, contrast, and offline tests;
- dependency, model-weight, dataset, and generated-asset license/SBOM review;
- an honest limitations report distinguishing working code, configured integrations, experimental challengers, and unevaluated research lanes.

## 16. Architecture decisions added in V3

- **ADR-009 — Hybrid routing is a policy decision.** Provider calls cannot select their own fallback.
- **ADR-010 — Model artifacts are supply-chain dependencies.** Hash, format, quantization, source, license, backend, and measured hardware belong in the BOM.
- **ADR-011 — Learning state is probabilistic; educational authority is constrained.** Estimates expose uncertainty while deterministic rules preserve safety and auditability.
- **ADR-012 — Evidence retrieval is a lineage-preserving cascade.** Dense similarity alone cannot support a claim.
- **ADR-013 — Generation is counterexample-guided.** Failed candidates are immutable and every rebuild restarts verification.
- **ADR-014 — Experiments earn authority gradually.** Shadow, offline evaluation, canary, then bounded exploration.
- **ADR-015 — Challenges are first-class data-quality events.** They drive invalidation and regression under privacy/rights review.
- **ADR-016 — Transparency is cryptographic but modest.** Signed Merkle checkpoints and reproducible packs prove precise properties without inflated immutability claims.
