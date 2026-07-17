# Build Week submission checklist

## Implemented and verified locally

- [x] Education category and product thesis are explicit.
- [x] GPT-5.6 Sol Deep Research planning, Codex implementation, and human decisions are documented in README and judge materials.
- [x] All three main Codex `/feedback` IDs are recorded exactly.
- [x] Judge flow opens without an account and uses synthetic CC0 course material.
- [x] Learn, Course map, Build & verify, Evidence trace, ProofCard, and challenge/withdrawal flows are implemented.
- [x] Seven policy checks are computed from exact candidate/source/repository evidence rather than hardcoded UI status.
- [x] ProofCard trust registry, exact object/source/policy binding, verifier attribution, evidence hashes, and tamper tests pass.
- [x] Private answers and rationales are absent from public API projections, browser contracts, artifacts, DecisionCards, and ProofCards.
- [x] Challenge withdrawal persists across reload/reset within the bounded server process, changes planning weight, changes the selected next activity, rebuilds rationale, and invalidates the affected cached projection.
- [x] Learning estimate, session-signed DecisionCards, eligibility constraints, and policy guardrails are covered by tests.
- [x] Keyboard paths, focus-managed dialogs, and status announcements are covered by JSDOM interaction tests; reduced-motion behavior is source-checked.
- [x] A dependency-free Chromium release script exercises the core product flow and fails on horizontal overflow at desktop, 390 px, and 320 px; execution remains a release-run step, not an implied ProofCard claim.
- [x] Security/cache headers, service-worker allowlist, answer-boundary scans, and container hardening are covered by tests or release checks.
- [x] Dependency-license evidence is bound to Python/npm lock hashes and an SPDX 2.3 SBOM is generated.
- [x] Seven-tool least-authority MCP surface is implemented, disabled by default, bounded, and token-guarded whenever enabled outside development.
- [x] README setup, judge dossier, Devpost draft, timed demo script, screenshot, rule audit, and local release audit exist.

## External release blockers — require real evidence

- [ ] Create/push the public repository, or share private access with both required judging addresses.
- [ ] Deploy the account-free hosted judge URL and monitor it through August 5, 2026 17:00 PT.
- [ ] Run clean-room native and Docker setup on Windows, macOS, and Linux.
- [ ] Complete hands-on browser accessibility review with NVDA and VoiceOver.
- [ ] Complete hosted CSP, caching, and offline checks against the exact deployed release.
- [ ] If MCP is shown externally, deploy it over HTTPS with production authentication and verify it through MCP Inspector and ChatGPT developer mode.
- [ ] Record a public YouTube demo under three minutes with English audio/captions.
- [ ] Verify the video contains no unauthorized trademarks, music, student data, or third-party course content.
- [ ] Record the exact release tag/hash in the video description, Devpost text, and hosted deployment.
- [ ] Select the single `/feedback` ID required by the Devpost form from the three recorded core sessions, based on which contains the majority of submitted functionality.
- [ ] Fill the Devpost project description and Education category.
- [ ] Re-open the live rules immediately before submission and record reviewer/time.
- [ ] Submit before July 21, 2026 17:00 PT and verify the final immutable submission.

## Final claim checklist

Every narrated or written claim must map to a visible product action or checked release artifact:

- exact course source regions and content hashes;
- GPT-5.6 Sol Deep Research planning contribution;
- concrete Codex implementation contribution and core session evidence;
- human theme, strategy, and authority decisions;
- candidate rejection changing publication status;
- trusted grading and protected progressive hints;
- misconception-based next action and session-signed DecisionCard;
- ProofCard’s computed checks and trusted signature;
- challenge withdrawal and dependency/cache effects;
- offline behavior limited to cached public lesson/proof projections;
- local-model, dataset, teach-back, MCP, transparency, and `.chalkpack` statements limited to the tested kernels actually shown.
