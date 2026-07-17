# ChalkTrace pilot playbook

A concrete two-week pilot for the beachhead audience: a course team running high-enrollment, assessment-aligned practice in an engineering or science course. Everything below uses product surfaces that exist in this release — nothing depends on roadmap work.

## Why a course team would run this

One wrong practice item in a 1,200-seat course is 1,200 wrong learning events. The published gate yield (30/30 seeded defects blocked, 20/20 clean candidates published, deterministically recomputable) measures exactly that defect class being stopped before delivery. The pilot turns that measurement into the team's own numbers, on the team's own material.

The reasoning errors the released lessons target are not ours to assert: they are the documented misconception families of physics-education research ([Trowbridge & McDermott 1981](https://doi.org/10.1119/1.12525); [Beichner 1994](https://doi.org/10.1119/1.17449), the TUG-K study of 895 students), cited in-product with resolvable DOIs. A course team can check the diagnosis against the literature before trusting a single learner-facing decision. See [misconception-evidence.md](misconception-evidence.md).

## Week 1 — bind sources and gate the item bank

| Day | Action | Product surface |
| --- | --- | --- |
| 1–2 | Ingest the course's owned documents (lecture notes, problem sets) into content-addressed spans | `chalktrace ingest <file>` |
| 2–3 | Optionally draft new candidates from those spans with the live GPT-5.6 course architect; every draft lands quarantined with a persisted proposal trace | `chalktrace ingest <file> --propose` |
| 3–5 | Run the team's existing practice items through the publication gate; triage every block by its attributable check result | Build & verify view, gate evidence |

**Week 1 exit numbers:** items published vs. blocked, each block attributed to a named check; % of bound regions carrying complete license/attribution metadata.

## Week 2 — release, challenge, review

| Day | Action | Product surface |
| --- | --- | --- |
| 6–8 | Release verified activities to one course section; every delivered activity carries an inspectable ProofCard | Learn view, ProofCard drawer |
| 8–10 | Learners challenge consequential claims; supported withdrawals propagate to plans and caches automatically | Challenge flow, Evidence trace |
| 8–10 | Instructors review the challenge queue daily; escalated challenges get a human decision within 48 hours | Instructor view |

**Week 2 exit numbers:** challenges submitted, split by outcome (upheld / withdrawn / escalated); escalation triage time; coverage and prerequisite bottlenecks from the educator audit.

## Acceptance criteria

The pilot succeeds if, on the team's own material:

1. every delivered activity carries a verifiable ProofCard bound to the team's approved source regions;
2. the gate blocks seeded or naturally occurring defective items with attributable reasons and zero false publishes;
3. the public projection scan shows zero answer-key or private-rationale exposure;
4. every escalated challenge receives a human decision within the 48-hour SLA;
5. instructors can answer, from the Instructor view alone, "which objectives are under-covered and which sources are unhealthy."

## From pilot to term-long deployment

The pilot's instrumentation is already the measurement rail for the next phase. Signed DecisionCards, challenge outcomes, and the coverage audit record every consequential decision with its evidence — a term-long deployment turns that same trail into learning-outcome measurement without new plumbing.

New subject areas onboard through the verifier-qualification recipe the physics domain demonstrates end to end: an executable property suite over generated cases, adversarial solving, and hash-bound evidence. The gate, challenge, propagation, and instructor surfaces are domain-agnostic — each new domain supplies its oracle and inherits the rest.

## What each side supplies

- **Course team:** owned/licensed course files, an existing practice item bank, one instructor hour per day for queue review.
- **ChalkTrace:** ingestion, gating, release, challenge, and instructor surfaces as shipped in this repository; the deterministic evidence trail for every decision made during the pilot.

## Exit decision

Proceed to a term-long deployment when the five acceptance criteria hold for two consecutive weeks and the team's blocked-item triage shows the gate catching defects the team's own review missed.
