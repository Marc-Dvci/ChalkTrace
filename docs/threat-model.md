# ChalkTrace threat model

## Protected assets

- Account credentials, session and invitation secrets, and the product signing key.
- Organization and course isolation.
- Private grading contracts and educator review records.
- Course documents and extracted source regions.
- The integrity of candidate hashes, verifier results, ProofCards, attempts, challenges, and
  withdrawals.

## Trust boundaries

1. Browser to same-origin API.
2. Uploaded PDF or LMS package to the extraction pipeline.
3. Extracted course data to deterministic or OpenAI generation.
4. Public candidate to private grading contract.
5. Draft storage to educator review.
6. Verification results to `publish_candidate`.
7. Publication transaction to learner delivery.
8. Local process to SQLite and the Ed25519 key file.

## Threats and controls

| Threat | Control | Failure behavior |
|---|---|---|
| Credential theft | Argon2id; HTTP-only cookies; Secure production cookies; no token logging | Reject invalid or expired sessions |
| Cross-tenant access | Organization-scoped queries and course role checks | Return not found or forbidden |
| CSRF or hostile origin | SameSite Strict; production CORS disabled; same-origin form policy | Browser does not attach an accepted cross-site session |
| Archive traversal or decompression bomb | Path/symlink checks, entry and expansion limits, compression-ratio guard | Reject the whole package |
| XML entity or script execution | `defusedxml`; HTML text extraction; no markup rendering | Treat content only as inert text |
| Prompt injection in course files | Source JSON labeled untrusted; developer instruction has priority; strict proposal schema | Reject malformed or ungrounded proposal |
| Answer leakage | Separate private database field; explicit public projections; no answer fields in ProofCards | Block publication or fail privacy tests |
| Wrong or ambiguous answer | Private contract resolution, exact evidence quote, uniqueness and adversarial checks | Candidate stays blocked |
| Model self-approval | Model has proposal authority only; educator solve and server comparison required | Educator-review check is indeterminate |
| Candidate swapped after checks | All checks bind candidate hash, policy, verifier identity, version, and evidence hash | Publication gate rejects mismatch |
| Unauthorized publication | Owner role check and transactional state transition | Return forbidden; no publication row |
| Proof forgery or stale proof | Persistent Ed25519 identity, trusted-key verification, exact candidate hash | Verification returns invalid |
| Challenge ignored | Durable queue, resolution audit, withdrawal timestamp | Open challenge remains visible; withdrawal removes delivery |
| Sensitive browser caching | Protected API `no-store`; service worker explicit anonymous allowlist | Protected response is not cached |
| Database corruption or loss | Foreign keys, WAL, transactions, durable volume; operator backups required | Fail closed; restore from operator backup |

## Residual risks

- SQLite supports local durability, not multi-node availability.
- PDF parsing and model calls are resource-intensive; an internet-facing deployment needs request
  rate limits, job isolation, quotas, and monitoring.
- Text extraction does not provide OCR or guarantee semantic fidelity for every publisher format.
- Automated accessibility checks require hands-on assistive-technology validation before an
  institutional rollout.
- The optional MCP token is a narrow operator control, not a complete identity system.
