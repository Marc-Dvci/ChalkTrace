# ChalkTrace

ChalkTrace turns course files into source-bound lessons that cannot publish until the exact public
candidate passes deterministic checks and an educator independently reviews it.

The application includes a durable multi-organization course studio and a signed sample learning
workspace. It is designed around one hard boundary: learners and browsers never receive canonical
answers or private grading rationales.

## What works

- Account registration, Argon2id authentication, HTTP-only sessions, organization roles, course
  roles, and expiring invitations.
- Durable SQLite storage for courses, imports, drafts, private grading contracts, publications,
  attempts, challenges, audit events, and sample-session state.
- Import of text-bearing PDF, IMS Common Cartridge/Canvas `.imscc`, Moodle `.mbz`, ZIP, QTI/XML,
  HTML, Markdown, text, CSV, JSON, and YAML.
- Archive traversal, symbolic-link, expansion, entry-count, and compression-ratio defenses;
  hardened XML and non-executing HTML extraction.
- Deterministic local drafting and optional structured OpenAI drafting.
- Separate public candidate and server-only grading contract.
- Eight-check course publication policy, including source resolution, answer uniqueness, hint
  leakage, accessibility, runtime safety, and independent educator review.
- Owner-only final publication through the exact-object verification gate.
- Durable Ed25519 ProofCards and an in-product verification action.
- Learner attempts, durable challenges, educator resolution, and withdrawal from delivery.
- A sample adaptive-learning workspace with staged hints, signed decisions, evidence traces, and
  challenge-driven plan revision.

Scanned PDFs require OCR before import. SQLite is the supported local persistence layer; the code
does not claim multi-node database scaling or institutional compliance certification.

## Run locally

Requirements: Python 3.12, [uv](https://docs.astral.sh/uv/), Node.js 24, and npm.

```powershell
uv sync --extra dev --locked
npm.cmd --prefix apps/web ci
npm.cmd --prefix apps/web run build
uv run chalktrace serve
```

Open [http://127.0.0.1:7777](http://127.0.0.1:7777), choose **Course studio**, and create an
account. Then:

1. create a course;
2. import a supported course file;
3. create a deterministic draft or an OpenAI draft;
4. solve the draft independently and record review notes;
5. publish the exact approved version as an organization owner; and
6. verify its signed proof or resolve any learner challenge.

Local state and the product signing key are stored under `.chalktrace/`, which is excluded from
Git.

### Optional OpenAI drafting

Copy `.env.example` to `.env` and set:

```dotenv
OPENAI_API_KEY=your-key
CHALKTRACE_OPENAI_ARCHITECT_MODEL=gpt-5.6-sol
```

The key stays server-side. Course material is serialized as untrusted data, model output is parsed
against a strict schema, and a model draft still needs all deterministic checks and educator
review. The deterministic drafting path needs no API key.

### Docker

```powershell
docker compose up --build
```

The compose file mounts a named volume at `/app/.chalktrace`, so accounts, courses, lesson state,
and the signing identity survive container replacement. The local compose profile uses HTTP and a
non-Secure development cookie. Set `CHALKTRACE_ENVIRONMENT=production` only behind HTTPS.

## Architecture

```text
course upload
    │
    ▼
safe PDF / LMS extraction ──► content-addressed source regions ──► SQLite
    │
    ▼
local or OpenAI proposal ──► public candidate + server-only grading contract
    │
    ▼
seven automated exact-object checks ──► independent educator solve/review
    │
    ▼
publish_candidate (eight-check policy) ──► Ed25519 ProofCard ──► learner delivery
                                                             │
learner challenge ──► durable review ──► uphold / reject / withdraw
```

Key modules:

- `chalktrace/ingest/documents.py`: safe course-file extraction.
- `chalktrace/product/database.py`: durable identity, tenant, course, review, and challenge state.
- `chalktrace/product/generation.py`: deterministic and OpenAI lesson proposals.
- `chalktrace/product/publication.py`: exact-source checks and the eight-check gate policy.
- `chalktrace/verification/gate.py`: the only publication boundary.
- `chalktrace/api/app.py`: authenticated product API and sample delivery API.
- `apps/web/src/Studio.tsx`: writable course studio.
- `apps/web/src/App.tsx`: learner sample, proof inspection, and evidence traces.

The normative contract is
[`docs/PRODUCT_ENGINEERING_SPEC.md`](docs/PRODUCT_ENGINEERING_SPEC.md).

## Verification

```powershell
uv run pytest
uv run ruff check .
uv run mypy chalktrace
npm.cmd --prefix apps/web test
npm.cmd --prefix apps/web run typecheck
npm.cmd --prefix apps/web run build
uv run python scripts/release_check.py
```

The tests cover PDF and course-package import, malicious archive paths, complete long-document
chunking, tenant isolation, password/session protection, private-answer non-disclosure, failed
review, exact gated publication, signature validation, restart persistence, challenge resolution,
sample learning behavior, accessibility, and offline-cache policy.

## Security and privacy

- Course documents are untrusted data and are never executed as instructions.
- Passwords use Argon2id; session and invitation tokens are stored only as SHA-256 digests.
- Course authorization is enforced server-side on every operation.
- Draft API projections are explicit allowlists and exclude the private answer and review notes.
- Authentication and course responses use `Cache-Control: no-store`.
- Production-like modes disable development CORS and use Secure cookies.
- CSP limits scripts, connections, objects, frames, and workers to the application origin.
- The service worker caches only explicitly approved anonymous sample responses.
- Every publish action recomputes all checks for the stored candidate bytes.

See [`SECURITY.md`](SECURITY.md) for reporting and deployment boundaries and
[`docs/threat-model.md`](docs/threat-model.md) for the trust model.

## License

Code is available under the [MIT License](LICENSE). Sample-course material carries its own source
and attribution metadata where applicable.
