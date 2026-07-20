# ChalkTrace — Devpost write-up

## Project name

ChalkTrace — learning activities that earn the right to teach.

## Category

Education.

## One-line description

ChalkTrace turns an educator's own course files into source-bound practice that cannot reach a
learner until the exact published object passes deterministic checks and an independent educator
reviews it — and learners can challenge any claim that shapes their path.

## Inspiration

Generated tutoring content has an asymmetric failure mode: a polished activity can still be wrong,
weakly sourced, answer-leaking, or badly matched to the learner, and it fails quietly. One wrong
practice item in a 1,200-seat course is 1,200 wrong learning events. I wanted to answer a stricter
question than "can a model write a lesson?" — **what must an AI learning system prove before an
activity is allowed to shape a learner's future?**

That produced two product primitives: proof-carrying learning objects, and challengeable adaptation.

## What it does

ChalkTrace is a durable, multi-organization course studio plus a signed sample learning workspace.

An educator registers, creates a course, and imports their own material — text-bearing PDFs, IMS
Common Cartridge / Canvas `.imscc`, Moodle `.mbz`, ZIP, QTI/XML, HTML, Markdown, or plain text.
The upload is parsed as inert data behind archive-traversal, symlink, zip-bomb, and XML defenses,
then split into content-addressed source regions. A lesson candidate — drafted deterministically or
proposed by GPT-5.6 — carries a public activity and a **separate, server-only grading contract**.
Learners and browsers never receive canonical answers or private grading rationales.

Publication runs an eight-check policy against the exact candidate bytes: schema, source support,
executable correctness, adversarial solvability, hint leakage, accessibility, runtime safety, and an
**independent educator review** where an authorized educator solves and approves the draft. Only an
organization owner performs the final publish, and only through a single verification gate. A
released lesson receives an Ed25519 ProofCard bound to its exact hash and every computed check.

Learners then practice against a synchronized motion model, staged hints, and server-side grading —
and can **challenge** any claim. A supported challenge withdraws the claim, drops its planning
weight to zero, rebuilds the dependent rationale, and revokes the stale cached projection in front
of the learner. Every account, course, draft, publication, attempt, challenge, and audit event is
stored durably in SQLite and survives restart.

## What's new in this release

Earlier, the trust architecture was demonstrated on a fixed sample. This release makes it a real
product an institution can actually run:

- **Accounts, organizations, and roles** — Argon2id passwords, digest-only sessions, owner /
  educator / learner roles, expiring invitations, and fail-closed cross-organization isolation.
- **Durable storage** — courses, imports, drafts, private grading contracts, publications,
  attempts, challenges, and audit events persist across restarts.
- **Real ingestion** — genuine PDF and LMS-package extraction, not a text-only skeleton, with an
  explicit boundary: scanned PDFs require OCR first.
- **A complete review-to-publication workflow** — educator review is a required, enforced check,
  and final publication is owner-only through the exact-object gate.

## How it works

ChalkTrace separates proposal from authority. A candidate enters a strict typed contract; each check
evaluates the exact candidate hash and records its verifier identity, version, and evidence digest.
`publish_candidate` is the only publication boundary — missing, duplicate, stale, indeterminate,
failed, or tampered evidence blocks delivery. The engineering-mechanics verifier runs 2,048
generated velocity/acceleration cases in Python, mirrored by the TypeScript implementation that
drives the learner simulation, and both hashes are part of the correctness evidence. On a committed
50-candidate corpus with seeded defects, all 30 defective candidates are blocked and all 20 clean
candidates publish — zero false publishes, zero false blocks, deterministically recomputable by the
release gate.

## How I used GPT-5.6 and Codex

GPT-5.6 planned the product — researching the problem, shaping the proof-carrying-learning thesis,
and mapping risk — and has a runtime role as the course architect behind `chalktrace ingest
--propose`, drafting candidates from content-addressed spans through a narrow, fail-closed provider
boundary. Every draft lands quarantined with a hash-bound proposal trace, and still has to pass all
eight checks and educator review before it can publish: the product's own thesis applied to its own
model. Codex implemented and verified the repository — the contracts, trust boundary, cryptographic
and verification kernels, adaptive policy, the durable studio, the web product, and the tests.

## The product moment

A learner challenges an assessment-frequency claim. ChalkTrace checks the cited source, agrees the
claim is unsupported, withdraws it, zeroes its planning influence, rebuilds the rationale, and
revokes the stale projection — and rebuilds her path in front of her. Trust is an interaction, not a
disclaimer.

## Scope

ChalkTrace runs as a durable local product on SQLite; it is the right persistence layer for a course
team and a single institution, and horizontal scale is a deliberate next step, not a hidden claim.
Model output has proposal authority only. The public/private answer boundary is enforced in code and
covered by tests and public-projection scans.

## What's next

Richer ingestion adapters and new subject domains, each earning release authority through the same
verifier-qualification recipe physics proves end to end. The first adoption target is an engineering
or science course team running high-enrollment assessment practice; the concrete two-week rollout is
written up in [docs/pilot-playbook.md](pilot-playbook.md).
