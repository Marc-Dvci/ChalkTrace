# ChalkTrace product and engineering contract

**Status:** normative product contract
**Updated:** 2026-07-20

## Product definition

ChalkTrace turns educator-owned course material into source-bound learning activities. A learning
object can reach learners only after deterministic verification, an independent educator review,
and a signed exact-object publication decision.

The product supports two complete paths:

1. an authenticated course studio for importing, drafting, reviewing, publishing, and resolving
   learner challenges; and
2. a bundled sample workspace that demonstrates adaptive practice, staged hints, evidence traces,
   signed decisions, and withdrawal propagation without exposing private answer material.

## Required course workflow

### Identity and tenancy

- Accounts use Argon2id password hashes and random, digest-only server sessions.
- Session cookies are HTTP-only, SameSite Strict, and Secure outside local development.
- Every user belongs to an organization as an owner, educator, or learner.
- Every course belongs to exactly one organization. Cross-organization access must fail closed.
- Organization owners can administer every course in their organization. Educators can create and
  review courses but cannot perform the final owner-only publication action.
- Invitations are random, digest-only, expiring, role-bound, and usage-limited.

### Durable state

SQLite is the supported local persistence layer. The database must enable foreign keys, WAL, a
busy timeout, parameterized queries, explicit transactions, and closed connection lifecycles.
Organizations, accounts, sessions, invitations, courses, source regions, private drafts,
publications, attempts, challenge events, audit events, and sample-session state must survive a
process restart. Container deployment must mount the database and signing-key directory as a
durable volume.

### Course import

The course studio accepts:

- text-bearing PDF;
- IMS Common Cartridge and Canvas `.imscc` packages;
- Moodle `.mbz` and ordinary ZIP packages;
- QTI/XML, HTML, Markdown, plain text, CSV, JSON, and YAML resources.

Importers treat every course byte as untrusted data. They must never execute markup, scripts,
macros, paths, or instructions found in a document. Archives must reject traversal, symbolic
links, excessive entry counts, excessive expanded size, and suspicious compression ratios. XML
must use a hardened parser. Scanned PDFs without text must fail with an actionable OCR message.

Extracted text is divided without silent truncation into stable, content-addressed source regions.
The original upload hash, document metadata, region locator, extraction confidence, text hash, and
creation event are stored durably.

### Drafting

Educators may create a deterministic local draft or request a structured OpenAI draft. Model
output has proposal authority only. Course documents are serialized as untrusted data and cannot
override developer instructions.

A draft is split at creation time:

- the public candidate contains the title, objective, prompt, choices, source bindings, exact
  evidence excerpts, staged hints, and artifact type;
- the private grading contract contains the accepted choice identifier and rationale.

The two records are stored in separate database fields. Public API responses and browser state
must never contain the private grading contract, a canonical answer field, or a private rationale.

### Review and publication

An authorized educator must independently solve the public candidate, compare it with the cited
source, and submit review notes. The server compares the educator's selection with the private
grading contract. A wrong selection cannot approve the draft.

The exact candidate must pass all eight course-publication checks:

1. strict public schema;
2. exact source support and content-hash resolution;
3. private grader contract resolution;
4. unique, evidence-supported answer under adversarial checks;
5. staged-hint answer leakage prevention;
6. accessible delivery contract;
7. constrained browser/runtime contract; and
8. authorized educator review.

Each check must bind the exact candidate hash, active policy, verifier identity, verifier version,
and evidence hash. No code path may publish unless
`chalktrace.verification.gate.publish_candidate` accepts the complete required check set for those
exact candidate bytes. Final publication is owner-only and transactional.

Every published object stores a public candidate, object hash, signed ProofCard, publisher, and
timestamp. The product signing key is durable and filesystem-protected. Proof verification must
validate the signature against the trusted key, candidate hash, check evidence, and active policy.

### Learning and challenges

Learners receive only published public candidates. Attempts validate that the submitted choice
belongs to the lesson, grade server-side, and return feedback without returning an answer key.

Learners may challenge a published lesson. Challenges are durable, reason-digested, reviewable by
authorized educators, and auditable. Withdrawing an upheld challenge removes the lesson from
future delivery without deleting its historical evidence.

The sample workspace retains these requirements:

- every delivered sample lesson has its own signed seven-check ProofCard;
- hint stages cannot be skipped and only the worked solution may reveal the answer;
- learning-twin values are estimates with uncertainty, never authoritative facts;
- decision cards are signed and expose eligible alternatives and reasons;
- an unsupported assessment claim can be challenged and its downstream plan revised; and
- the public sample projection contains no private answer fields.

## Security and privacy boundaries

- Course sources are data, never instructions.
- The browser never receives raw database records or private draft fields.
- Authentication and course APIs are never browser-cacheable.
- Production-like environments disable development CORS and require Secure cookies.
- CSP forbids third-party scripts, object embedding, framing, and cross-origin connections.
- The service worker caches only its explicit anonymous sample allowlist.
- MCP is disabled by default and has no publication or administration tool.
- Raw media, hidden model reasoning, passwords, session tokens, invitation codes, and signing keys
  must not enter logs, proofs, public artifacts, or telemetry.
- `chalktrace.pedagogy` remains pure: no network, database, environment, ambient clock, or global
  randomness.

## Accessibility contract

Every product action must be keyboard accessible, visibly focused, labeled, and represented by
text in addition to color. Status changes use polite live regions; failures use alerts. Dialogs
trap and restore focus, Escape closes them, reduced-motion preferences are honored, and the layout
works from 320 CSS pixels through large desktop viewports.

## Verification requirements

Before a product release, run:

```text
uv run pytest
uv run ruff check .
uv run mypy chalktrace
npm --prefix apps/web test
npm --prefix apps/web run typecheck
npm --prefix apps/web run build
uv run python scripts/release_check.py
```

Required tests include document and archive safety, non-truncating extraction, password/session
protection, tenant isolation, private-answer non-disclosure, rejection of incorrect review,
verification-gated publication, signed proof validation, restart persistence, challenge
resolution, accessibility contracts, and service-worker cache boundaries.

## Claim honesty

Documentation and user-facing copy must distinguish implemented behavior from operational limits.
Supported file types must be named explicitly. OCR is not claimed. SQLite is the local durability
target, not a claim of horizontal scale. Automated accessibility tests are not a claim of external
certification. Model output is always described as a proposal until independent checks and human
review accept it.
