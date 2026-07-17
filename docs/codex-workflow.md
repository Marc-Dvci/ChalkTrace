# GPT-5.6 Sol, Codex, and human collaboration record

## Planning with GPT-5.6 Sol

The product was planned with GPT-5.6 Sol using Deep Research in the ChatGPT app. The planning work:

1. researched the education problem, hackathon rules, judging categories, and competitive landscape;
2. explored product concepts beyond a conventional tutoring chat interface;
3. developed proof-carrying learning objects and challengeable adaptation as the central thesis;
4. mapped correctness, answer leakage, prompt injection, accessibility, privacy, and claim-honesty risks;
5. compared architecture and verification strategies;
6. shaped the judge journey around one causal moment: a successful challenge changing the future learning path.

GPT-5.6 Sol informed the plan. It did not make the entrant’s final product or authority decisions.

## Building with Codex

Codex served as the implementation and verification collaborator across multiple sessions. It:

1. converted the product thesis into a normative engineering contract and explicit trust boundaries;
2. implemented strict Pydantic contracts and the public/private answer separation;
3. implemented the exact-hash, policy-complete publication gate and attributable verifier evidence;
4. built Ed25519 ProofCards, trusted release-key verification, session-signed DecisionCards, and tamper tests;
5. built the deterministic pedagogy, protected hint ladder, learning estimate, adaptive selection, challenge propagation, and cache revocation;
6. built the FastAPI application and the React/TypeScript learner workspace;
7. added property-based physics verification, accessibility interaction tests, service-worker policy tests, security headers, dependency audits, SBOM, and container hardening;
8. ran backend, integration, typing, lint, frontend, production-build, security, and release-gate checks;
9. verified every judge-facing claim against executable evidence and rewrote the submission story around the product that actually ships.

## Human decisions

The entrant retained control over the material choices:

- chose course-native adaptive education as the initial theme;
- rejected an early broad generate-everything strategy and narrowed the release to one complete source → lesson → verification → adaptation → challenge loop;
- chose ProofCards plus **Challenge this claim** as the signature product interaction;
- required deterministic code to own grading, publication, hint transitions, eligibility, and withdrawal effects;
- prioritized a polished, immediately understandable learner workspace over a generic chat surface;
- selected the final scope, accepted implementation tradeoffs, and owns submission, deployment, and public claims.

The most important human pushback changed the implementation strategy: instead of trying to simulate an entire AI learning platform with many shallow features, the project would prove one category-defining primitive all the way through. Every major UI surface now supports that single story.

## Core build-session evidence

`docs/codex-feedback-ids.txt` records the three main Codex build sessions:

- Session 1: `019f5fcb-5f69-7892-a338-08c0c7c62573`
- Session 2: `019f6020-605c-71a3-848d-8aabf1385f62`
- Session 3: `019f6097-19af-7292-976c-0182284223d4`

It also records a fourth supporting session, `019f679f-8104-7f73-8ca4-f22046a6170f`, in which Codex verified the finished repository, claims, and release evidence.

Together with the implementation, tests, planning record, and release reports, these IDs distinguish product planning, human decisions, Codex engineering work, and measured application behavior.
