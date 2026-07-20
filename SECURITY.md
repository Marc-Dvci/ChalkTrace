# Security policy

## Reporting a vulnerability

Please open a private security advisory in the repository. Include the affected version, minimal
reproduction, impact, and any known mitigation. Do not include real learner data, credentials,
session tokens, invitation codes, answer keys, or signing keys.

## Security model

ChalkTrace's local product provides:

- Argon2id password hashing;
- random sessions and invitations stored only as digests;
- HTTP-only, SameSite Strict cookies and Secure cookies in production-like modes;
- organization and course authorization on every protected operation;
- durable SQLite transactions with foreign keys and parameterized queries;
- safe, bounded PDF and LMS archive extraction;
- strict structured parsing of model proposals;
- separate public candidate and server-only grading records;
- exact-hash verification before owner-only publication;
- durable Ed25519 product signatures;
- same-origin CSP, no-store protected APIs, and an explicit service-worker allowlist; and
- durable challenge, withdrawal, and audit records.

## Deployment boundaries

The Docker Compose profile is for local HTTP use. Production deployments must provide HTTPS,
backups, secret rotation, database access controls, rate limiting, monitoring, and an incident
response process. The built-in SQLite layer is not a claim of horizontally scaled or highly
available storage.

MCP is disabled by default. If enabled outside development it requires a high-entropy token, but
that token is not a replacement for end-user identity or fine-grained authorization.

The project has not completed FERPA, COPPA, GDPR, institutional accessibility, penetration-test,
or regulated-domain certification. Do not use real learner records until the relevant legal,
privacy, retention, consent, and operational reviews are complete.

## Public/private answer boundary

Canonical answer identifiers and private grading rationales may exist only in server-side private
storage and the private grader process. They must not appear in public API models, browser state,
ProofCards, audit metadata, logs, cache entries, screenshots, or exported artifacts.

If that boundary may have been crossed, treat it as a security incident: stop publication, revoke
affected cache entries, rotate exposed material where possible, and preserve only redacted audit
evidence.
