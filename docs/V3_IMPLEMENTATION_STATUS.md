# ChalkTrace V3 implementation status

Audit date: 2026-07-14  
Authority: V2 remains the normative trust contract. V3 expands the implementation but cannot weaken V2 invariants.

This matrix prevents architecture, interfaces, and research lanes from being mistaken for qualified production capabilities.

| Capability | State | Local evidence | Claim boundary / remaining work |
|---|---|---|---|
| Exact-hash publication gate and ProofCards | Implemented and release-gated | `verification/`; gate and attestation tests | A signature attests evidence; it does not prove educational truth by itself. |
| Hybrid model registry/router | Implemented policy kernel | `models/`; routing, health-elimination, digest-cache tests | Cloud models and unpinned gpt-oss entries still need environment health and task qualification. |
| Low-resource Gemma 4 GGUF profile | Implemented external route, provisionally smoke-tested | Exact size/SHA-256, exact-runtime probe, reasoning boundary, 15-case content-addressed qualification and `/api/v1/model-plane` | 12/15 correct (95% CI 54.8–93.0%); weights are user-managed and broad quality/license review remains open. |
| Reasoning-trace boundary | Implemented fail-closed adapter | Gemma/text-generation-webui option, mocked transport/BOM tests, and adversarial marker tests | Backend-specific changes require conformance retesting. No hidden trace is persisted or shown. |
| Model execution BOM | Implemented | Artifact, quantization, engine/runtime, prompt, hardware and route record | Runtime versions must be configured honestly by operators. |
| Learning Twin | Implemented inspectable baseline | Bayesian MD-IRT, beta states, misconception decay, assistance, transfer, representation and exposure tests | Added interaction data is rights-blocked and no held-out calibration result exists. Neural tracing remains a challenger, not authority. |
| Memory scheduler | Implemented transparent DSR baseline | Review/lapse property tests | It is FSRS-compatible, not represented as fitted upstream FSRS-7. |
| DecisionCards and active policy | Implemented | Ed25519 binding, hard constraints, deterministic replay, exploration-gate tests | Bounded exploration is disabled without calibration, overlap and shadow approval. |
| Off-policy evaluation | Implemented estimator kernel | IPS, SNIPS, doubly robust, ESS/weight/subgroup tests | Production use needs real logged propensities, delayed outcomes and predeclared guardrails. |
| Evidence fusion | Implemented provider-neutral cascade | Exact/BM25/graph/model-score lineage, rights, contradiction and abstention tests | Dense/reranker scores are inputs until a course-specific tournament qualifies weights. |
| Teach-back | Implemented for derived text | Atomic claim alignment, misconception rule, Socratic question, raw-retention tests and PWA | OCR, speech, Realtime and drawing adapters are not bundled or claimed complete. |
| CEGIS | Implemented generic loop | Version/hash lineage, missing/stale verifier, rebuild/restart tests | Only installed domain verifiers count. LLM critics never gain publication authority. |
| Physics domain pack | Implemented | Exact 2,048 generated safe-horizon cases and mutant-kill test | Other domain packs (Lean, Z3, chemistry, programming sandbox) remain future integrations. |
| ProofBench | Implemented harness | Per-task/subgroup quality, calibration, abstention, latency/cost and contamination tests | No public leaderboard or large released dataset is claimed. |
| Challenge flywheel | Implemented policy artifacts | Regression, invalidation, rights/privacy/consent-gated hard-negative tests | No learner data is automatically used for training. |
| Educator intelligence | Implemented graph audit kernel | Coverage, evidence, accessibility, bottleneck and transitive-impact tests | Semantic contradiction detection needs qualified evidence producers and educator review. |
| Institutional privacy | Implemented governance kernel | Cohort suppression and reviewed-mechanism budget tests | No claim of deployed secure aggregation, federated learning, or formal DP mechanism. |
| Transparency log | Implemented | Hash chain, signed Merkle checkpoint, inclusion and tamper tests | This is tamper evidence, not a blockchain or protection from a signing-key compromise. |
| `.chalkpack` | Implemented deterministic builder/verifier | Reproducibility, signature, hash, traversal and private-marker tests | Browser installation/revocation delta transport is not complete. |
| MCP / ChatGPT tools | Optional streamable HTTP server, disabled by default | Seven annotated tools, bounded state, shared challenge state, mount/token, and answer/session leakage tests | Production HTTPS, identity authorization, durable tenancy and directory review remain external. |
| Realtime voice and local OCR/speech | Contract/research lane only | V3 architecture and teach-back derived-data boundary | No runtime or quality evidence; do not claim implemented. |
| Federated learning, ZK proofs, WebGPU, credentials | Research lane only | V3 threat and authority boundaries | Not implemented and not a release claim. |

## Audit conclusions

- Correctness: every new pure kernel has proportional positive, negative, tamper, abstention, or mutation tests.
- Security/privacy: public answer boundaries remain unchanged; MCP has no direct publication or arbitrary file/code tools; raw teach-back media is absent from the implemented request path.
- Accessibility: the PWA additions use labels, focus-visible controls, status/alert regions, responsive layouts, and inherited reduced-motion/high-contrast behavior. NVDA and VoiceOver certification remains external.
- Contest evidence: the local model benchmark is reported with its tiny-sample interval and remains provisional. Hosted access, assistive-technology certification, learning gain, secure aggregation, and submission steps are marked complete only with corresponding evidence.
