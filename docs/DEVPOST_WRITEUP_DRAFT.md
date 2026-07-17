# Devpost write-up draft — ChalkTrace

## Project name

ChalkTrace — Adaptive learning that earns the right to teach

## Category

Education

## One-line description

ChalkTrace turns course evidence into adaptive interactive practice whose sources, verification, grading boundary, and next-step decisions are inspectable and challengeable.

## Inspiration

Generated tutoring content has an asymmetric failure mode: a polished activity can still be wrong, weakly sourced, ambiguous, answer-leaking, or poorly matched to the learner. ChalkTrace starts from a stricter question: **what must an AI learning system prove before an activity is allowed to shape a learner’s future?**

That led to two new product primitives: proof-carrying learning objects and challengeable adaptation.

The moment I built everything around: **a learner tells ChalkTrace it is wrong, and ChalkTrace checks, agrees, and rebuilds her learning path in front of her.**

## What it does

![The ChalkTrace learner workspace](https://raw.githubusercontent.com/Marc-Dvci/ChalkTrace/main/docs/figures/chalktrace-product.png)

ChalkTrace opens directly into a complete Engineering Mechanics workspace:

- **three released lessons** — sign contrast, reading a velocity graph, and computing Δv/Δt — each carrying its own signed proof over its own exact bytes, its own hint ladder, and its own cited sources;
- a course prerequisite map with exact content-addressed source regions — including **real public-domain NASA instructional material** with license and attribution shown in-product;
- a synchronized motion model, velocity graph, sign table, prediction, and graded question;
- **misconception diagnoses that cite the published research documenting them**, with resolvable DOIs shown to the learner;
- protected progressive hints and server-side grading without an answer key in browser state;
- deterministic misconception diagnosis and an uncertainty-bearing personalized next step;
- session-signed DecisionCards exposing eligible alternatives, policy, and selection reasons;
- a Build & verify view showing the ambiguous and answer-leaking candidates that never published;
- an Ed25519 ProofCard binding the exact delivered object to seven computed checks;
- an Evidence trace connecting course source to the next adaptive action;
- a challenge flow that withdraws an unsupported assessment-frequency claim, changes its planning weight from `0.18` to `0.00`, switches the selected next activity to a graph transfer, rebuilds the dependent rationale, and revokes the stale cached projection;
- an Instructor view rendering the adoption loop from live data: challenge review queue, coverage, prerequisite bottlenecks, and source health;
- a `chalktrace ingest` command that turns any real course file into content-addressed spans and a gated, quarantined candidate — with optional live GPT-5.6 lesson proposal;
- a measured publication-gate yield: on a committed 50-candidate corpus with seeded defects, all 30 defective candidates were blocked and all 20 clean ones published — zero false publishes, zero false blocks, deterministically recomputable;
- offline access to previously opened public lesson and proof projections;
- an optional, disabled-by-default seven-tool least-authority MCP surface for local inspection.

## How it works

![The ChalkTrace trust loop](https://raw.githubusercontent.com/Marc-Dvci/ChalkTrace/main/docs/figures/trust-loop.png)

ChalkTrace separates proposal from authority. A candidate enters a strict typed contract, then seven separately attributable checks evaluate the exact candidate hash: schema, source support, executable correctness, adversarial solving, hint leakage, accessibility contract, and constrained browser runtime. Every check records its verifier identity, version, evidence references, and evidence digest.

`publish_candidate` is the only publication boundary. Missing, duplicate, stale, indeterminate, failed, or tampered evidence blocks delivery. A successful release receives an Ed25519 ProofCard verified against a trusted release-key registry.

The Engineering Mechanics verifier runs exactly 2,048 generated velocity/acceleration cases in Python. A mirrored TypeScript implementation that drives the learner-facing simulation passes the same 2,048-case suite; the implementation and test hashes are part of the executable-correctness evidence.

Canonical answers and private rationales remain behind the trusted server boundary. They never enter public API contracts, browser state, logs, artifacts, DecisionCards, or ProofCards.

Adaptation is also inspectable. The learning estimate exposes uncertainty and abstention state. The selection policy only considers verified, prerequisite-ready, accessible activities, and its DecisionCard records the alternatives and reason codes. A challenge uses only the target's exact cited spans, returns attributable check evidence, and propagates a supported withdrawal through bounded process-local plans and cache state. A reason that does not name a deterministic property is escalated without changing the object.

## The product moment

The learner challenges an assessment-frequency claim. ChalkTrace discovers that the cited quiz supports a misconception but not how often it appears on the exam. The claim is not quietly rephrased: it is withdrawn, its planning influence becomes zero, the rationale is rebuilt, and the stale projection is revoked.

**Challenge → verify → withdraw or uphold → rebuild the path**

## How GPT-5.6 Sol was used

GPT-5.6 Sol in Deep Research inside the ChatGPT app planned the product. It researched the problem and competition, explored product and architecture directions, developed the proof-carrying-learning thesis, mapped risks, and shaped the judging strategy.

GPT-5.6 also has a runtime role: it is the course architect behind `chalktrace ingest --propose`, drafting new lesson candidates from content-addressed source spans through a narrow, fail-closed provider boundary. Every draft lands quarantined, with a persisted, hash-bound proposal trace (model id, provider response id, prompt/source/candidate hashes) — the product's own thesis applied to its own model: GPT-5.6 drafts, only the seven-check gate publishes.

## How Codex was used

Codex built and verified the working repository across three main sessions. It implemented the contracts, trust boundary, verification and cryptographic kernels, adaptive policy, challenge propagation, API, web product, tests, dependency evidence, Docker release, and the final release verification.

The core `/feedback` IDs are:

- `019f5fcb-5f69-7892-a338-08c0c7c62573`
- `019f6020-605c-71a3-848d-8aabf1385f62`
- `019f6097-19af-7292-976c-0182284223d4`

## Human decisions

The entrant chose the education theme, pushed back on a broad generate-everything implementation strategy, required one complete vertical slice, made ProofCards plus the challenge interaction the product signature, and kept consequential authority in deterministic code.

## Challenges

The hardest engineering problem was making every consequential transition evidence-preserving. A rebuilt candidate must invalidate old checks. A helpful hint must not expose the answer too early. An adaptive estimate must show its uncertainty. A withdrawn claim must stop influencing future plans. A cached public projection must not outlive the evidence that justified it.

The solution was to make evidence part of the product state: immutable source bindings, candidate hashes, verifier hashes, signatures, reason digests, dependency changes, state versions, and cache revocation paths are all inspectable.

## Accomplishments

- A polished non-chat learning experience where the trust architecture is visible and usable.
- Seven computed policy checks with exact-hash evidence and a fail-closed publication gate.
- A 2,048-case executable verifier tied to the interactive artifact.
- Real public-domain course material released through the same proof pipeline as the synthetic fixture.
- A measured gate yield — 30/30 seeded defects blocked, 20/20 clean candidates published — that the release gate recomputes deterministically.

![Publication-gate yield over the 50-candidate corpus](https://raw.githubusercontent.com/Marc-Dvci/ChalkTrace/main/docs/figures/gate-yield.png)

- A working ingestion path from any course file to a gated, quarantined candidate.
- Trusted ProofCard attestations and session-signed adaptive DecisionCards.
- A challenge that causally changes the future learning path, and an Instructor view that shows the operations side of that loop.
- A private-answer boundary covered by tests and public-projection scans.
- A reproducible release with typing, lint, backend/web tests, SBOM, dependency audit, security policy, and hardened container.

## What I learned

Trust becomes much more compelling when it is an interaction rather than a disclaimer. The strongest moment is not showing that a check passed; it is letting a learner disprove a system claim and watching every dependent decision update.

I also learned that model agreement is not publication authority. Typed contracts, executable domain rules, adversarial cases, source hashes, accessibility checks, and cryptographic receipts create complementary evidence that can be inspected and falsified.

The sharpest lesson came from turning the thesis on my own work. A system that invents the misconceptions it claims to find is grading its own homework, exactly the failure it was built to prevent. So every misconception ChalkTrace diagnoses now names a documented misconception family from peer-reviewed physics-education research — [Trowbridge & McDermott (1981)](https://doi.org/10.1119/1.12525) for direction/sign and Δv/Δt errors, [Beichner (1994)](https://doi.org/10.1119/1.17449) for graph-as-picture and slope/height confusion — and the release gate fails if any diagnosable misconception lacks a resolvable DOI. Those papers document the misconception family, not my items, and the product states that scope on screen rather than borrowing their authority.

## What’s next

The next product milestone is expanding the audited representation grammar and richer ingestion adapters (PDF, LMS exports) while preserving the same publication and challenge contracts. Each new subject earns release authority through the same verifier-qualification recipe the physics domain proves end to end: an executable property suite, adversarial cases, and hash-bound evidence plugged into the domain-agnostic gate.

The first adoption target is an engineering or science course team managing high-enrollment assessment practice. The workflow the product already demonstrates end to end: bind approved sources — real ones, with license metadata — verify activities through the gate that measurably blocks defective candidates, let learners challenge consequential claims, and review the outcomes in the Instructor queue. One wrong practice item in a 1,200-seat course is 1,200 wrong learning events; the measured gate yield shows exactly that class of defect being stopped before any learner sees it.

That adoption path is written down as a concrete two-week pilot — day-by-day actions, measurable acceptance criteria, and the scale-up path to term-long deployment and new domains — in [docs/pilot-playbook.md](https://github.com/Marc-Dvci/ChalkTrace/blob/main/docs/pilot-playbook.md). It uses only surfaces that ship in this repository.
