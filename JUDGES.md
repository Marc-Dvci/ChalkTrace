# ChalkTrace judge dossier

## The learning system that refuses to teach what it cannot prove

**A learner tells ChalkTrace it is wrong. ChalkTrace checks, agrees, and rebuilds her learning path in front of her.**

The system claims a misconception may recur on Midterm 2. The learner challenges it. ChalkTrace rereads the exact source it cited, finds the source supports the misconception but says nothing about the exam, withdraws its own claim, drops its planning weight from `0.18` to `0.00`, switches the next activity to a graph transfer, and revokes the stale cached copy. Then try an unrelated reason: it escalates and changes nothing. State never moves on unverifiable argument.

![ChalkTrace learner workspace](docs/figures/chalktrace-product.png)

## Fast judge route

1. **Learn:** manipulate the synchronized motion model, graph, and sign table; submit the misconception answer. The diagnosis cites the 1981 study documenting that exact error.
2. **Switch lessons:** three released lessons, each with its own signed proof over its own bytes.
3. **ProofCard:** inspect seven exact-hash checks and the trusted Ed25519 release attestation.
4. **Build & verify:** inspect the ambiguous item and answer-leaking hint that never published.
5. **Evidence trace:** follow source → objective → representation → verification → learner evidence → next action.
6. **Challenge:** the moment above. The exact challengeable claim classes and outcomes are tabled in the [README challenge scope](README.md#challenge-scope-exactly).
7. **Instructor:** review the challenge queue, coverage, bottlenecks, and source health after the withdrawal.

Optional on your own machine: `uv run chalktrace ingest sample_course/materials/nasa-newtons-laws-excerpt.md` — or point it at **any course file you own** — and watch real material become content-addressed spans and a gated, quarantined candidate. Add `--propose` with an `OPENAI_API_KEY` and the live GPT-5.6 course architect drafts a lesson from your spans, persisting a hash-bound proposal trace (model, provider response id, candidate hash) next to the bundle — the draft stays quarantined like everything else.

## Judging categories

### Technological implementation

- Seven computed, attributable verification results bind to the exact candidate hash and active policy — for each of three released lessons independently (21/21 checks, three distinct object hashes, one domain-agnostic gate).
- Mirrored Python and TypeScript domain implementations each pass the same 2,048 sign and pre-reversal cases; their source/test hashes are bound into the executable-correctness evidence.
- The only publication gate fails closed on missing, duplicated, stale, indeterminate, failed, or tampered evidence.
- Ed25519 ProofCards are verified against a trusted release-key registry.
- Canonical answers and private rationales remain server-side and are scanned out of public projections.
- Session-signed DecisionCards expose eligibility, alternatives, uncertainty, policy, and selected reasons.
- Challenge outcomes expose cited-span-only verifier evidence and propagate through bounded process-local dependency state and offline cache revocation; out-of-scope reasons escalate without mutation.
- A deterministic ingestion pipeline (`chalktrace ingest`) turns any course file into content-addressed spans and a quarantined candidate under its own fail-closed policy; quarantined candidates cannot publish.
- Live GPT-5.6 lesson proposals run through a narrow typed provider boundary that fails closed on refusal, incomplete output, unknown source bindings, and timeouts — and each proposal persists a key-free, hash-bound trace artifact proving what the model saw and produced.
- A committed 50-candidate corpus exercises the gate end to end: 30/30 seeded defects blocked, 20/20 clean candidates published, recomputed by the release gate itself.
- The release includes typed backend/frontend contracts, property tests, security headers, an explicit offline allowlist, SBOM, dependency audit, Docker hardening, and an optional disabled-by-default seven-tool MCP surface.

### Design

The interface is a learning workspace, not a chat transcript. Five coherent views make the technical thesis visible: **Learn** (three released lessons), **Course map**, **Build & verify**, **Evidence trace**, and **Instructor**. JSDOM contracts cover keyboard navigation, dialog focus management, and live status regions; a separate Chromium release script exercises the core flow and checks horizontal overflow at 390 px and 320 px. Reduced-motion behavior is source-checked.

The submission is governed by the V2 product contract. V3 files are labeled experimental research scope and are not required to evaluate the working judge path or its release claims.

### Potential impact

- **The errors it targets are documented, not invented.** Every misconception ChalkTrace diagnoses is bound to a documented misconception family from peer-reviewed physics-education research, shown to the learner with a resolvable DOI: [Trowbridge & McDermott (1981)](https://doi.org/10.1119/1.12525) for direction/sign and Δv/Δt errors, [Beichner (1994)](https://doi.org/10.1119/1.17449) — the TUG-K study of 895 students — for graph-as-picture and slope/height confusion. The release gate fails if any diagnosable misconception lacks a citation. The citations document the family, not our items, and the product says so on screen. See [docs/misconception-evidence.md](docs/misconception-evidence.md).
- **Runs on real course material.** The released, verified lessons bind two public-domain NASA instructional regions — license and attribution are shown in the product — alongside the synthetic deterministic fixture, under the same seven-check proof pipeline.
- **Ingestion works today, on any file.** `uv run chalktrace ingest <your-course.md>` turns real material into content-addressed spans and a gated, quarantined candidate. Judges can test it on material they own without touching the release.
- **Measured content integrity.** On a committed 50-candidate evaluation corpus with seeded defect classes, the publication gate blocked **all 30 defective candidates** (ambiguous answers, answer-leaking hints, schema and citation defects) and published **all 20 clean ones** — zero false publishes, zero false blocks. The result is deterministic: `uv run python scripts/gate_yield_eval.py` recomputes it, and the release gate fails if the committed report drifts.
- **The adoption loop is a product surface.** The Instructor view shows coverage, prerequisite bottlenecks, source health, and the challenge review queue — bind approved regions, release only verified activities, review challenges, observe withdrawals before the next learner receives the plan.
- **Why it matters at scale:** one wrong practice item in a 1,200-seat course is 1,200 wrong learning events. Every blocked candidate in the corpus is that class of defect, stopped before any learner saw it. The beachhead is engineering and science course teams running high-enrollment, assessment-aligned practice; the same primitives extend to vocational, certification, onboarding, and regulated professional education.
- **The adoption path is written down, not implied.** [docs/pilot-playbook.md](docs/pilot-playbook.md) is a two-week course-team pilot built only from shipped surfaces — day-by-day actions, measurable acceptance criteria, and the scale-up path from pilot to term-long deployment and new domains.

### Quality of the idea

Most AI education products optimize the response. ChalkTrace optimizes whether an activity deserves to enter the learner’s future at all. Its novel product loop is:

**Challenge → verify → uphold or withdraw → rebuild the path**

## GPT-5.6 Sol, Codex, and human ownership

GPT-5.6 Sol in ChatGPT Deep Research was used to plan the product, research the problem and competition, explore the architecture and risks, and develop the judging strategy. Codex built and verified the working repository across three recorded core sessions.

The human entrant chose the education theme, rejected a broad generate-everything strategy in favor of one complete vertical slice, selected ProofCards plus the challenge interaction as the product signature, and required deterministic code to own consequential authority.

## Release evidence

- [README and reproducible setup](README.md)
- [Normative product contract](docs/CHALKTRACE_PRODUCT_ENGINEERING_SPEC_V2.md)
- [Codex collaboration record](docs/codex-workflow.md)
- [Release verification report](reports/release/LOCAL_AUDIT.md)
- [Rule-by-rule compliance review](reports/release/OVERVIEW_RULE_AUDIT.md)
- [External submission checklist](docs/submission-checklist.md)

> **Product thesis:** Models propose. Evidence publishes. Learners can challenge what shapes their path.
