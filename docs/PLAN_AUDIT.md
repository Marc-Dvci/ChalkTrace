# ChalkTrace v0 → v2 audit

**Audit date:** July 14, 2026  
**Outcome:** Preserve the core “source-to-decision trust chain”; replace the contest-limited architecture with proof-carrying content, challenge/withdrawal, multimodal evidence, educator workflow, heterogeneous verification, and hosted-first judge access.

## What v0 already did exceptionally well

- Chose a precise Education user and course-specific problem.
- Rejected the generic-chat pattern in favor of interactive practice.
- Made source provenance, fail-closed verification, deterministic pedagogy, answer protection, and offline truth explicit invariants.
- Included a coherent demo story, adversarial fixtures, evaluation metrics, privacy boundaries, and a realistic cost ledger.
- Correctly selected current GPT-5.6 Sol/Terra/Luna roles and the Responses API.

## Material v0 issues corrected

| Finding | Risk | v2 correction |
|---|---|---|
| Localhost was the primary judge path | Judges may not install or test; design score depends on video alone | Hosted zero-account demo is primary; local and Docker are fallbacks |
| Product breadth was constrained by a seven-day MVP and one motion explorer | Conflicts with the instruction to plan the best unconstrained product; weak long-term impact | Audited representation grammar, domain packs, multimodal ingestion, educator loop, institutional deployment |
| “Triple blind” calls to two tiers of the same GPT-5.6 family were described as independent verification | Correlated model failures can pass unanimously | Risk-based heterogeneous checks: formal/executable solvers, metamorphic/property tests, browser/a11y/security, adversarial GPT-5.6, human high-risk approval |
| Static “signed demo outputs” had no asymmetric trust design | A local bundled secret could forge its own proof | Ed25519 ProofCards with public verification key, release attestation, reproducible manifest |
| Verification ended at publication | Source/model/policy changes or user discoveries could leave bad content active | Challenge, continuous reverification, withdrawal propagation, offline revocation |
| Source support was mostly text-span oriented | Scanned notes, handwriting, diagrams, and recorded explanations are common | Region/timestamp-addressed multimodal provenance and confidence review |
| Learner-only workflow limited credible adoption | Educators need authorship, approval, corrections, and standards export | Course-owner studio, signed approval events, QTI/LTI/xAPI export |
| Append-only was sometimes stronger than the actual local threat model | Device owners can edit files; “immutable” would be misleading | Hash-chained tamper evidence and signed checkpoints with explicit limits |
| Offline grading protection language risked implying DRM | A determined device owner can inspect local logic | Promise answer protection in the interface, not secrecy from the device owner |
| Rules coverage omitted in-period work separation and unrestricted judging access | Eligibility/testability failure | Both are explicit release blockers in the rules contract |
| Product metrics could dominate learning evidence | Completion is not efficacy | Delayed recall/transfer and preregistered comparative study requirements |
| “MVP non-goals” permanently excluded useful capabilities | Artificial compromise under an unconstrained mandate | Capabilities are sequenced by dependency/risk, not deleted from the product |

## Key implementation risks to audit continuously

1. A demo fixture must never bypass the real publication gate.
2. A ProofCard must not expose private answer/rationale data.
3. A challenge withdrawal must affect new sessions and cache manifests atomically.
4. A model verifier must never be counted as a formal proof.
5. Course files are untrusted data and cannot grant tool authority.
6. Local, hosted, and institutional adapters must share domain conformance tests.
7. “Offline,” “verified,” “mastered,” and “deleted” must have precise UI definitions.
8. Claims in the video must bind to the exact release hash judges run.

## Plan quality conclusion

V2 is stronger for every judging dimension without discarding v0's best insight. The memorable innovation is now defensible in one sentence and implemented as a real domain primitive: every learning object carries receipts, and every learner can force the system to re-open the case.
