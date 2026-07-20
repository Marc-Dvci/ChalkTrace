# Product audit

**Date:** 2026-07-20
**Scope:** local ChalkTrace product tree

## Result

The implemented local workflow passes its correctness, privacy-boundary, tenant, persistence,
publication-gate, and build tests. Two external validations remain operationally unverified:
current package-advisory queries and a hands-on assistive-technology/browser-layout pass.

## Verified locally

- `uv run pytest`: **196 passed**.
- `uv run ruff check .`: **passed**.
- `uv run mypy chalktrace`: **passed for 65 source files**.
- `npm --prefix apps/web test`: **21 passed**.
- `npm --prefix apps/web run typecheck`: **passed**.
- `npm --prefix apps/web run build`: **passed**.
- `uv lock --check`: **passed for 92 resolved packages**.
- `docker compose config`: **passed**; the read-only service mounts its named state volume at
  `/app/.chalktrace`.
- `uv run python scripts/release_check.py`: **passed** with three signed sample lessons, eight
  course-publication checks, 2,048 physics cases, and zero classification errors in 50 verifier
  corpus cases.
- Production web output: 0.79 kB HTML, 66.68 kB CSS, and 265.97 kB JavaScript before
  compression.

The covered product path includes:

- text PDF extraction, scanned-PDF rejection, LMS HTML/QTI extraction, traversal rejection, and
  long-document preservation;
- Argon2id and digest-only session behavior;
- organization ownership, educator-created courses, learner source restrictions, and cross-tenant
  denial;
- import, private drafting, educator review, wrong-review rejection, owner-only publication,
  proof verification, durable challenge resolution, and state recovery after application restart;
- recursive checks that draft and publication responses do not expose the private grading field;
- all existing adaptive-learning, evidence, hint, challenge, MCP, and ProofCard behavior; and
- frontend interaction, API-boundary, responsive-component, type, and production-build tests.

## Security audit

- Protected course and authentication routes return `Cache-Control: no-store`.
- Production-like modes use Secure cookies and disable development CORS origins.
- Course documents are parsed as inert data with bounded archive and XML defenses.
- Public draft projections use an explicit allowlist and omit private answers and educator notes.
- Publication recomputes all eight checks for the exact stored candidate and then calls the single
  verification gate.
- The product signing key and SQLite state use a durable, Git-excluded directory; Docker mounts it
  as a named volume while retaining a read-only root filesystem.
- Python and npm dependency locks were refreshed after adding the maintained import and password
  libraries.

The Python and npm advisory services could not be queried from this environment because network
approval was unavailable. This is not represented as a vulnerability-scan pass. Run `pip-audit`
and `npm audit --omit=dev` in a network-enabled release environment.

## Accessibility audit

Keyboard focus styles, skip navigation, dialog focus trapping/restoration, live status regions,
alerts, field labels, text-plus-color status, reduced motion, forced colors, and mobile layout rules
are present and covered proportionally by source and DOM tests. The file-upload control forwards
visible focus to its styled label.

A headless Edge process could not remain available in this execution sandbox, so the DevTools
layout script was not completed here. Automated checks do not substitute for keyboard-only,
screen-reader, zoom, contrast, and touch testing on the deployed environment.

## Claim boundaries

- Supported input formats are named explicitly; OCR is not implemented.
- SQLite provides durable local state, not horizontal scale or high availability.
- OpenAI output has proposal authority only and is not required for deterministic drafting.
- No institutional, child-directed, privacy-regulatory, penetration-test, or accessibility
  certification is claimed.
- Dependency-advisory and hands-on accessibility validation remain release-operator actions.
