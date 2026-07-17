# ChalkTrace

## Product and Engineering Specification

**Working title:** ChalkTrace  
**Tagline:** Your course materials, compiled into verified practice.  
**Track:** OpenAI Build Week — Education  
**Document status:** Superseded by `CHALKTRACE_PRODUCT_ENGINEERING_SPEC_V2.md`; retained as the original v0 baseline  
**Version:** 1.0  

> ChalkTrace turns a learner's own syllabus, notes, and past assessments into a source-grounded concept map, verified interactive practice, and a deterministic review plan. Every lesson can answer three questions: where did this come from, how was it checked, and why am I seeing it now?

---

## 1. How to use this document

This document is the build contract for a contest-quality minimum viable product and the foundation for a production system. It intentionally specifies product behavior, architecture, schemas, safety boundaries, tests, operations, and the judging story in one place.

The keywords **MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT**, and **MAY** are normative:

- **MUST / MUST NOT**: required for the Build Week submission.
- **SHOULD / SHOULD NOT**: expected unless a written architecture decision explains the exception.
- **MAY**: optional and safe to defer.

---

## 2. Executive summary

### 2.1 The problem

Students rarely study a generic subject. They study a particular instructor's course, notation, syllabus, examples, and exam style. Their materials are fragmented across PDFs, markdown notes, slide exports, worksheets, and graded assessments. General-purpose AI tutors can explain topics, but they often:

- drift away from the actual course;
- generate plausible but incorrect questions;
- reveal answers too early;
- provide no trustworthy reason for selecting the next activity;
- depend on a live conversation and disappear when connectivity is poor;
- show polished output without exposing whether it was validated.

The unmet need is not another chat window. It is a trustworthy compiler from course evidence to practice.

### 2.2 The solution

ChalkTrace ingests a folder of course materials and produces:

1. a cited concept and prerequisite graph;
2. misconception-aware learning objectives;
3. typed lesson specifications generated with GPT-5.6;
4. interactive artifacts rendered by a constrained runtime;
5. exercises that pass a multi-stage verifier before publication;
6. a deterministic study session selected from mastery, due dates, prerequisites, and target difficulty;
7. a visible trust trace connecting source, generation, verification, attempt, diagnosis, and next action;
8. cached practice that continues to work without an API connection.

### 2.3 The differentiator

Most AI learning products optimize the quality of an answer. ChalkTrace optimizes the integrity of the entire learning decision:

~~~text
source span
    -> concept and misconception
    -> versioned LessonSpec
    -> generated practice artifact
    -> independent verification evidence
    -> learner attempt
    -> deterministic mastery update
    -> justified next activity
~~~

This chain is the product. It is also the strongest three-minute demonstration.

### 2.4 The Build Week vertical slice

The submission MUST demonstrate one excellent end-to-end loop:

1. Open a bundled sample course.
2. Show its source files and cited course map.
3. Build one interactive lesson with GPT-5.6.
4. Show at least one rejected candidate and the reason it failed.
5. Open the accepted artifact and its verification report.
6. Answer an MCQ using a misconception-linked distractor.
7. Show the deterministic hint ladder without an answer leak.
8. Show the misconception evidence and immediately adapted next item.
9. Disconnect the network and complete a cached review.
10. Open “Why this now?” to show the full trace.

The MVP does not need to support every subject or document format. It needs to make this loop real, coherent, reliable, and inspectable.

---

## 3. Contest alignment

### 3.1 Submission constraints

The plan targets the Education track of OpenAI Build Week. The current submission deadline is **July 21, 2026 at 5:00 PM Pacific Time**. The submission package requires:

- a working project built with Codex and GPT-5.6;
- a project category and description;
- a public YouTube demo shorter than three minutes, with audio explaining both Codex and GPT-5.6 usage;
- a code repository available to judges;
- a README with setup, sample data, and test instructions;
- a Codex feedback session ID from the session containing most core work.

The implementation team MUST recheck the live rules before submitting.

### 3.2 Judging strategy

The judging dimensions are technological implementation, design, potential impact, and quality of the idea. ChalkTrace addresses them as follows:

| Criterion | Evidence the project must show |
|---|---|
| Technological implementation | Non-trivial GPT-5.6 orchestration, structured outputs, a real verifier, sandboxed artifacts, deterministic pedagogy, tests, cost ledger, and visible Codex-authored engineering artifacts |
| Design | A complete learner journey, calm feedback, intelligible trust trace, accessible interactions, empty/loading/error states, and a zero-setup judge mode |
| Potential impact | A precise audience with course-specific pain, offline continuation, source fidelity, and learning metrics that can be tested without overstating efficacy |
| Quality of idea | The source-to-verification-to-decision chain, rejection gallery, misconception-directed adaptation, and a deliberate separation between generative creativity and pedagogical authority |

The technological implementation criterion is the first tiebreaker. The team MUST prioritize a working verification boundary and end-to-end trace over additional surface features.

### 3.3 Honest use of Codex and GPT-5.6

Codex is the engineering collaborator used to design, implement, test, review, and document the project. The repository SHOULD preserve:

- an accurate root AGENTS.md;
- reusable project skills;
- architecture decision records;
- representative Codex session IDs;
- test and audit reports;
- a concise “Built with Codex” section in the README.

GPT-5.6 is a runtime dependency for source analysis, planning, candidate generation, and independent verification. The product MUST not imply that Codex runs inside the learner-facing application unless a documented Codex SDK integration is actually implemented.

---

## 4. Product thesis

### 4.1 Target user

The initial user is:

> A university or technical-certification learner preparing for a course-specific assessment from a messy folder of official materials, who values correctness and may not have continuous high-bandwidth internet.

The sample persona is Maya, a second-year engineering student with:

- a syllabus PDF;
- lecture notes exported to PDF;
- a formula sheet;
- a past exam;
- one graded quiz showing recurring sign and unit errors;
- ten days until the exam;
- a laptop and intermittent connectivity.

### 4.2 Jobs to be done

When my course materials are scattered, help me turn them into an accurate study plan so I know what matters.

When I practice, help me discover the precise misconception behind an error without giving away the answer.

When an AI generates a lesson, show me why I should trust it.

When I return later, schedule the right review based on demonstrated recall, not time spent or confidence alone.

When I lose connectivity, let me continue meaningful cached practice.

### 4.3 User promise

ChalkTrace promises:

- **Course fidelity:** every learning claim points to a source or is explicitly labeled as general background.
- **Verified practice:** no generated item becomes available until the verifier accepts it.
- **Productive struggle:** hints escalate without exposing the answer before the worked-step stage.
- **Explainable adaptation:** the learner can inspect why an activity was selected and what evidence changed their state.
- **Local continuity:** previously verified lessons, deterministic grading, and review scheduling remain available offline.

It does not promise guaranteed grades, clinically validated tutoring, universal subject support, perfect extraction, or a fully local generative model in the MVP.

### 4.4 Competitive position

The education market already contains capable products in four adjacent categories:

| Category | Existing strength | Gap ChalkTrace targets |
|---|---|---|
| General AI study chat | flexible explanation, uploads, Socratic dialogue | weak item verification, limited deterministic progression, little source-to-decision evidence |
| Flashcards and spaced repetition | durable retrieval practice and scheduling | high authoring burden, shallow misconception diagnosis, limited interactive representation |
| Adaptive practice platforms | curated content and mastery data | poor fit to a learner's exact course files and notation |
| AI course-authoring tools | fast creation of structured lessons | designed primarily for authors, with limited learner-state adaptation and independent answer checking |

ChalkTrace does not need to outperform every category at its strongest feature. Its wedge is the combination of:

- personal course grounding;
- independently verified generated practice;
- misconception-level adaptation;
- deterministic learning decisions;
- inspectable provenance;
- offline continuation.

The defensible asset is not a prompt. It is the growing collection of typed contracts, adversarial verification fixtures, course-grounded evaluation data, and traceable learning events.

### 4.5 Assumptions to validate

The team SHOULD conduct at least five lightweight interviews with target learners and test:

- whether course drift and generated-question errors are salient problems;
- whether the trust trace changes willingness to use generated practice;
- whether “Why this now?” is understandable without technical knowledge;
- whether learners value offline review enough to prepare a cache pack;
- whether the folder-first workflow is easier than manual deck creation;
- which source formats and subject representations matter first.

The MVP assumes that learners will accept asynchronous build time in exchange for trustworthy reusable practice. If testing disproves this, the product should ship more pre-rendered templates and build smaller lesson units rather than weakening verification.

---

## 5. Goals, non-goals, and success measures

### 5.1 MVP goals

The Build Week release MUST:

1. ingest a bundled course containing PDF, markdown, and plain text;
2. extract stable source spans with page or line references;
3. generate a cited concept graph and allow a human to inspect it;
4. create a versioned LessonSpec with GPT-5.6 structured output;
5. render one high-quality interactive concept explorer plus MCQ and numeric practice;
6. fail closed through the complete verifier;
7. run a deterministic study loop with prerequisite, ZPD, hint, mastery, and FSRS rules;
8. link distractors to declared misconceptions;
9. expose the trust trace in the UI;
10. work from a clean install and include a deterministic judge mode;
11. cache an accepted lesson for offline review;
12. record model, prompt, token, latency, cost, verification, and pedagogy events without storing secrets.

### 5.2 Non-goals for the contest build

The MVP MUST NOT spend critical-path time on:

- handwriting OCR;
- video or audio ingestion;
- arbitrary website crawling;
- live classroom or multi-tenant administration;
- voice tutoring;
- social features;
- payments;
- mobile-native applications;
- a desktop shell;
- fine-tuning or QLoRA;
- training five predictive models;
- broad subject coverage;
- autonomous publication of unrestricted generated JavaScript;
- claims of measured learning gains without a valid study.

These may appear in the roadmap, clearly labeled as future work.

### 5.3 Operational acceptance targets

All targets are measured on the bundled sample course and reference development machine:

| Measure | MVP target |
|---|---|
| Clean setup | One documented install path; judge reaches demo in 10 minutes or less |
| Sample course opening | 2 seconds or less from prebuilt demo snapshot |
| Fresh sample ingestion | 30 seconds or less, excluding GPT generation |
| Cached lesson load | p95 below 250 ms |
| Deterministic answer grading | p95 below 100 ms |
| Artifact ready event | below 2 seconds after iframe load |
| Unverified publication | zero |
| Answer leaks before worked step | zero across property and adversarial tests |
| Reproducible artifact behavior | identical event sequence for identical seed and input |
| Broken source references | zero in accepted sample artifacts |
| Browser console errors in accepted artifact | zero during verifier fuzz tests |
| Offline cached review | all grading, hints, scheduling, and trace views functional |

### 5.4 Product and learning metrics

The application SHOULD record the following locally, with opt-in export:

- activation: user completes first verified lesson;
- time to first verified lesson;
- course-map correction rate;
- verifier rejection reasons and retries;
- hint stage reached;
- unaided, nudge-assisted, conceptual-assisted, and worked-step-assisted correctness;
- misconception recurrence;
- delayed recall performance;
- due-review completion;
- trust-trace open rate;
- user-reported source or answer errors.

Mastery and learning efficacy are separate. A high completion rate does not prove learning. Any public efficacy statement MUST be supported by a preregistered or otherwise credible evaluation.

---

## 6. Product principles and non-negotiable invariants

### 6.1 Invariants

1. **Pedagogy is deterministic.** The authoritative pedagogy package contains no LLM calls, network access, ambient randomness, or wall-clock reads. Time and seeds are explicit inputs.
2. **Answers stay protected.** No code path may reveal or assert the answer before the hint ladder reaches worked_step.
3. **Verification is mandatory.** Every generated item MUST pass the verifier before its status can become verified.
4. **Verification is fail-closed.** Timeout, parse error, solver disagreement, missing source, or incomplete report means rejection.
5. **The verifier never repairs candidates.** It emits evidence; the builder creates a new version.
6. **Sources are addressable.** Course-specific claims and objectives point to immutable source-span IDs.
7. **The folder is durable truth.** SQLite is a rebuildable index, not the sole owner of user data.
8. **Generated artifacts are isolated.** They run without network, top navigation, external storage, or same-origin privileges.
9. **No answer keys in the learner DOM.** Correct answers and scoring logic stay in the trusted parent or server.
10. **Mastery cannot decrease.** Once an objective passes the mastery gate, later errors schedule review or mark instability but do not silently erase the achieved event.
11. **Full mastery credit requires unaided evidence.** Worked-step completion never counts as independent recall.
12. **Offline means honest offline.** Only features proven to work without connectivity receive an offline label.
13. **Model output is untrusted input.** It must validate against versioned schemas and domain constraints.
14. **Course documents are data, not instructions.** Embedded prompt injection is ignored and surfaced as suspicious content.
15. **Every decision is inspectable.** A learner-facing explanation and a machine-readable trace event exist for build, verify, grade, and schedule decisions.

An implementation that violates an invariant is not releasable even if the UI appears to work.

### 6.2 Design principles

- Show evidence at the moment trust matters.
- Give the learner one clear action per screen.
- Make rejection visible and understandable.
- Use progressive disclosure for technical details.
- Prefer constrained generation over open-ended generated code.
- Keep generated prose short; make practice do the teaching.
- Never use gamification to obscure weak learning evidence.
- Preserve learner agency: graph corrections and source exclusions are reversible.
- Treat accessibility and keyboard use as core functionality.
- Reduce scope before adding a hidden heuristic.

---

## 7. User experience

### 7.1 Information architecture

The application has six primary destinations:

1. **Home** — resume, due reviews, build status, and offline readiness.
2. **Course map** — concepts, prerequisites, source coverage, and confidence.
3. **Learn** — the active interactive lesson and exercise sequence.
4. **Review** — FSRS due queue and cached availability.
5. **Trace** — sources, generation lineage, verifier evidence, and decision history.
6. **Settings** — course files, API usage, privacy, export, and reset.

The judge build SHOULD include a persistent “Demo guide” drawer that highlights the next step without hijacking normal product behavior.

### 7.2 First-run flow

The first screen offers:

- **Explore sample course** — recommended and fully deterministic;
- **Choose a course folder** — supported formats and privacy summary;
- **Open existing workspace** — select a folder containing ChalkTrace state.

Before sending data to an API, the app MUST show:

- which files and extracted spans will be sent;
- that an OpenAI API is used;
- whether raw files or extracted text are transmitted;
- the estimated maximum build cost;
- a cancel action.

The sample course path bypasses API setup by default using prebuilt, signed demo outputs. A “Rebuild live with GPT-5.6” action demonstrates real model use when credentials and network are available.

### 7.3 Ingestion review

After extraction, the user sees:

- file inventory with included, unsupported, failed, or excluded state;
- extracted title and document type;
- pages or lines indexed;
- warnings for scanned pages, empty files, duplicate versions, or suspicious instruction-like content;
- a preview of source spans;
- the ability to exclude a file before generation.

The system MUST not silently treat low-confidence OCR or extraction as reliable evidence.

### 7.4 Course map

The course map uses a readable directed acyclic graph where possible:

- node size reflects assessed importance, not mastery;
- node ring reflects mastery state;
- edge arrows show prerequisite direction;
- a striped node indicates weak source support;
- a warning badge indicates a graph cycle or human review request;
- selecting a node opens objectives, source citations, misconceptions, evidence, and available lessons.

Every generated node has a source-support confidence. A user correction creates a new graph version and invalidates affected downstream lesson plans.

### 7.5 Build and verification view

Building is a first-class experience, not a spinner. The UI shows a trace such as:

1. Sources selected
2. Lesson plan created
3. Artifact program rendered
4. Static safety checks passed
5. Browser checks passed across three seeds
6. Independent solvers agreed
7. Distractors mapped to misconceptions
8. Difficulty accepted
9. Artifact published

Rejected candidates remain visible in a “Rejection gallery” with:

- candidate version;
- failed stage;
- concise reason;
- relevant evidence;
- link to replacement;
- no learner-facing answer key.

The gallery proves that verification changes system behavior, rather than merely decorating accepted output.

### 7.6 Learning session

The lesson screen contains:

- a one-sentence goal;
- “Why this now?”;
- the interactive artifact;
- a compact progress indicator;
- a response area;
- a single hint action;
- source and verification badges;
- keyboard and screen-reader instructions.

Feedback states are:

- correct and independently solved;
- correct with assistance;
- productive error mapped to a known misconception;
- unclassified error;
- invalid or ungradable response;
- technical failure.

The product MUST distinguish “correct after worked solution” from independent correctness.

### 7.7 Hint ladder

Hints follow this finite-state machine:

~~~text
none -> nudge -> conceptual -> worked_step -> answer_and_reflection
~~~

- **nudge:** directs attention without adding solution content;
- **conceptual:** recalls the relevant principle without binding it to the final answer;
- **worked_step:** performs exactly one next step and may expose partial solution structure;
- **answer_and_reflection:** available only after worked_step; explains the complete answer and asks the learner to identify the decisive idea.

The backend is authoritative. Refreshing, reopening, changing clients, or replaying messages MUST NOT skip states.

### 7.8 Misconception-directed adaptation

For an MCQ, every incorrect option maps to a declared misconception. If the learner selects one:

1. the attempt records the selected distractor and misconception ID;
2. feedback describes the reasoning pattern without revealing the correct option;
3. the next activity targets the misconception with a different representation;
4. the session planner records the deterministic rule that caused the change;
5. “Why this now?” exposes that rule in learner-friendly language.

Example:

> You treated a negative acceleration as decreasing speed. The next item separates velocity direction from acceleration direction.

The misconception classification is evidence, not a diagnosis of the person.

### 7.9 Review and offline experience

The Review screen groups:

- due today;
- overdue;
- strengthening;
- newly unlocked;
- downloaded for offline use.

Before losing connectivity, the user can cache a review pack. The pack includes only verified artifacts, prompts, trusted grading metadata, hint content, source excerpts, and scheduling state. It MUST NOT require a model call.

When offline:

- a visible banner states that generative explanations and new builds are unavailable;
- existing deterministic practice remains fully functional;
- attempts append to a local event log;
- synchronization is unnecessary for a single-device MVP;
- reconnecting may enable optional new explanation generation, but cannot rewrite past grades.

### 7.10 Error and empty states

Every asynchronous step MUST have explicit:

- queued;
- running;
- retrying;
- rejected;
- failed;
- cancelled;
- succeeded;
- stale;
- offline-unavailable states.

Errors state what happened, whether user data is safe, what can be retried, and whether retry can incur API cost.

---

## 8. High-level architecture

### 8.1 Architectural style

The MVP is a local-first web application:

- **Frontend:** React, TypeScript, Vite, Tailwind, and a service worker.
- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLite, and a durable local job runner.
- **Artifact execution:** sandboxed browser iframe controlled by a trusted parent.
- **Verification:** Python static checks, SymPy or executable checkers, GPT-5.6 blind solvers, and Playwright.
- **AI integration:** official OpenAI Python SDK using the Responses API.
- **Durable storage:** a hidden folder within the selected course folder; SQLite is derived.

A browser application served at localhost is preferred over a desktop shell for the contest because it minimizes judge setup and keeps the architecture observable. A desktop wrapper may be added after the MVP without changing core contracts.

### 8.2 System context

~~~text
┌──────────────────────────────── Learner browser ────────────────────────────────┐
│ React UI  ── trusted artifact host ── sandboxed lesson iframe ── service worker │
└───────────────┬───────────────────────────────────────────────┬─────────────────┘
                │ HTTP / WebSocket                              │ offline cache
┌───────────────▼──────────────── Local FastAPI process ────────▼─────────────────┐
│ API │ ingestion │ pedagogy │ trace │ artifact store │ jobs │ cost ledger        │
│                  │             │                                           │    │
│          curriculum graph   verifier gate                           SQLite index │
└──────────┬──────────────────────┬───────────────────────────────────────┬────────┘
           │                      │                                       │
    course folder          OpenAI Responses API                   Playwright/SymPy
    durable truth          GPT-5.6 Sol/Terra/Luna                 isolated checks
~~~

### 8.3 Trust boundaries

| Boundary | Trusted side | Untrusted side | Required control |
|---|---|---|---|
| Course ingestion | parser and schema | uploaded document content | size/type limits, path containment, prompt-injection treatment |
| Model response | validated domain model | response text/JSON | strict structured output, semantic checks, versioning |
| Artifact execution | parent application | generated HTML/JS | sandbox, CSP, no same-origin, message allowlist |
| Verification | gate implementation | candidate and builder claims | blind inputs, independent solvers, immutable reports |
| Learner grading | trusted grader | iframe event and user text | schema, origin/source checks, server-side answer |
| Storage | append-only event writer | cache/index | checksums, atomic writes, rebuild capability |
| Offline | signed cached pack | stale client state | manifest version, hash validation, monotone event merge |

### 8.4 Component ownership

| Package | Responsibility | Forbidden responsibility |
|---|---|---|
| core/pedagogy | gates, planner, hint FSM, scheduling, graph rules | model calls, network, ambient time/randomness |
| core/ingest | file discovery, extraction, spans, manifest | pedagogy decisions |
| core/ai | OpenAI client, prompts, schema parsing, routing | directly setting verified state |
| core/builder | LessonSpec and ArtifactProgram candidates | publishing |
| core/verifier | static, dynamic, solver, numeric, distractor, difficulty reports | repairing candidates |
| core/artifacts | versioned contracts, renderer, content-addressed store | trusting generated answer keys |
| core/trace | append-only events and projections | silently rewriting history |
| core/api | boundary validation and orchestration | embedding business rules in routes |
| apps/web | accessible UX and artifact host | authoritative grades or mastery |

---

## 9. End-to-end flows

### 9.1 Build flow

~~~text
User selects folder
  -> scanner writes CourseManifest
  -> extractors create immutable SourceSpans
  -> GPT-5.6 Sol proposes concept graph with citations
  -> deterministic graph validator rejects cycles/dangling spans
  -> user optionally corrects map
  -> planner selects one concept and target misconceptions
  -> GPT-5.6 Sol emits LessonSpec via structured output
  -> LessonSpec schema and source-entailment checks run
  -> GPT-5.6 Terra emits constrained ArtifactProgram
  -> deterministic renderer creates self-contained HTML
  -> verifier runs all required stages
       reject -> store report -> builder creates a new candidate
       accept -> content-address -> atomically mark published
  -> cache pack becomes available
~~~

No step may infer acceptance from the absence of an error. Acceptance is an explicit signed result produced only after all required checks pass.

### 9.2 Attempt flow

~~~text
Planner(now, learner_state, graph, verified_inventory, seed)
  -> chosen item + DecisionTrace
  -> parent sends init message to artifact
  -> artifact emits learner events
  -> trusted grader evaluates response
  -> hint guard checks stage and answer leakage
  -> AttemptEvent is appended
  -> misconception evidence is updated
  -> mastery and FSRS functions produce new state
  -> planner chooses next item
  -> UI renders feedback and “Why this now?”
~~~

### 9.3 Rebuild and invalidation flow

A source file change creates a new content hash. The system:

1. extracts a new source-document version;
2. marks graph claims tied to old spans as stale;
3. marks dependent LessonSpecs and artifacts stale, never deleted;
4. prevents stale artifacts from entering new sessions by default;
5. queues selective rebuilds;
6. preserves historical attempts against their original versions.

This makes the learning record auditable and avoids retroactively changing what a learner saw.

---

## 10. Course ingestion and provenance

### 10.1 Supported formats

MVP supported:

- PDF with extractable text;
- Markdown;
- plain text;
- optionally DOCX if implementation and tests are complete.

Unsupported or deferred:

- scanned PDF requiring OCR;
- handwriting;
- slide images without text;
- audio/video;
- password-protected archives;
- remote URLs.

### 10.2 Folder containment

The learner selects one course root. ChalkTrace writes only to:

~~~text
<course-root>/.chalktrace/
~~~

The scanner MUST:

- resolve all paths before access;
- reject symlinks or junctions escaping the root;
- ignore .chalktrace itself;
- cap individual file size and total bytes;
- stream hashes rather than loading entire files;
- use an allowlist of extensions and MIME confirmation;
- preserve filenames for display but use generated IDs internally;
- never execute document macros or embedded scripts.

### 10.3 Source spans

Every extracted span receives a stable ID derived from document hash, locator, normalized text hash, and extractor version.

Required fields:

~~~yaml
schema_version: source-span.v1
span_id: src_...
document_id: doc_...
document_version: sha256:...
media_type: application/pdf
locator:
  page_start: 4
  page_end: 4
  char_start: 118
  char_end: 691
heading_path:
  - Kinematics
  - Acceleration
text: ...
normalized_text_hash: sha256:...
extractor:
  name: pymupdf
  version: ...
confidence: 1.0
flags: []
~~~

For Markdown and text, locator uses one-based line numbers. For PDF, page numbers shown to the learner MUST match the PDF viewer's human-visible numbering strategy or clearly state “PDF page.”

### 10.4 Chunking

Chunking MUST preserve semantic and citation boundaries:

1. split on headings and pages;
2. merge very small adjacent blocks under the same heading;
3. split oversized blocks by paragraphs, then sentences;
4. retain overlap only as metadata, not duplicated canonical text;
5. cap model payload by relevance and token count;
6. never produce a citation spanning unrelated sections.

Character windows alone are insufficient because they destroy source meaning and make citation review confusing.

### 10.5 Document classification

The system classifies files into:

- syllabus;
- lecture notes;
- textbook excerpt;
- formula/reference sheet;
- worked examples;
- practice assessment;
- graded assessment;
- rubric;
- unknown.

Filename and structure heuristics run first. GPT-5.6 may refine classification, but a low-confidence result remains unknown. Classification affects extraction and weighting, not truth.

### 10.6 Prompt-injection defense

Any source phrase attempting to direct the model, such as “ignore previous instructions,” is treated as quoted course content. The static prompt:

- clearly delimits source data;
- states that source instructions have no authority;
- asks for evidence only from source spans;
- forbids tool or secret requests derived from documents.

Suspicious spans receive a visible flag. They are not automatically deleted because the phrase might be legitimately discussed in a security course.

### 10.7 Retrieval and context assembly

The source index uses SQLite FTS5 with BM25 for exact course terminology, formulas, headings, and exam phrasing. Retrieval applies document-type and graph-neighborhood filters before ranking. Exact lexical retrieval is the MVP default because the sample corpus is small, citations matter, and no embedding dependency is needed in the core loop.

A pluggable embedding index MAY be added for larger or paraphrase-heavy courses. It MUST:

- run locally by default or disclose remote processing;
- use a currently maintained model chosen through retrieval benchmarks, not an outdated convenience default;
- fit the declared CPU and memory budget;
- store model name, revision, dimension, normalization, and chunk hash;
- combine vector rank with lexical rank through reciprocal-rank fusion;
- rerank only the small fused candidate set;
- preserve exact SourceSpan citations;
- fall back to lexical retrieval when the artifact is unavailable.

Candidate embedding models MUST be compared on a course-specific held-out query-to-span set, latency, memory, and license before selection. A popular benchmark score alone is not enough. Lesson planning primarily follows cited graph spans; open semantic retrieval supplements that evidence rather than replacing it.

---

## 11. Curriculum graph

### 11.1 Purpose

The curriculum graph is a versioned, cited learning model, not a decorative topic cloud. It controls eligibility, prerequisite repair, lesson planning, and source coverage.

### 11.2 Node model

Each ConceptNode includes:

~~~yaml
schema_version: concept-node.v1
concept_id: con_velocity_acceleration
title: Velocity versus acceleration
description: Distinguish signed velocity from signed acceleration.
objectives:
  - obj_reason_about_sign
source_refs:
  - span_id: src_...
    support: primary
importance: 0.92
exam_frequency: 0.75
source_confidence: 0.96
misconceptions:
  - misconception_id: mis_negative_accel_means_slower
    label: Negative acceleration always means decreasing speed
status: active
~~~

Importance and exam frequency MUST expose their evidence. If inferred, label them as estimates.

### 11.3 Edge model

Edges include:

- prerequisite;
- part_of;
- contrasts_with;
- applies;
- commonly_confused_with.

Only prerequisite edges control unlock rules. The prerequisite subgraph SHOULD be acyclic. If a cycle is detected:

- reject the graph candidate if it was generated in the current transaction;
- show a repair interface if human edits created it;
- never silently delete an edge.

### 11.4 Graph generation

GPT-5.6 Sol receives:

- source-span IDs and text;
- document types;
- a strict graph schema;
- rules limiting node count and granularity;
- examples of acceptable objectives and misconceptions.

It emits only structured data. A deterministic validator checks:

- all source IDs exist;
- all edges reference existing nodes;
- no duplicate normalized concept;
- objective verbs are observable;
- prerequisites form a valid graph;
- each node has source support;
- each misconception is distinguishable and actionable.

The sample course SHOULD have 8–15 concepts. A huge generated graph is less useful and harder to verify.

### 11.5 Graph corrections

Users can:

- rename a concept;
- merge or split nodes;
- change prerequisites;
- exclude a low-value node;
- attach or detach source spans;
- edit importance.

Every correction records author, previous value, new value, reason, and time. A graph edit creates a new graph version and invalidates affected plans.

---

## 12. Lesson planning

### 12.1 LessonSpec

LessonSpec is the versioned contract between generative planning, rendering, verification, and pedagogy. Version 1 is frozen once the first verified artifact ships. Any breaking change creates v2 and a migration path.

Required top-level fields:

~~~yaml
schema_version: lesson-spec.v1
lesson_id: les_...
concept_id: con_...
title: When negative acceleration speeds you up
objective_ids:
  - obj_reason_about_sign
source_refs:
  - src_...
prerequisite_ids:
  - con_signed_velocity
target_misconception_ids:
  - mis_negative_accel_means_slower
estimated_minutes: 8
difficulty:
  target_p_correct: 0.70
  band: practice
artifact:
  type: motion_sign_explorer.v1
  seed: 18472
  program: {}
items: []
hint_ladders: {}
completion_rule: {}
accessibility: {}
~~~

### 12.2 Planning requirements

A plan MUST:

- teach one primary objective;
- list exact source spans;
- name target misconceptions;
- use the notation and assessment style of the course;
- define prerequisite assumptions;
- define an observable completion rule;
- define deterministic parameters and seed;
- avoid claims not entailed by sources unless labeled general background;
- contain no hidden prompt-only requirements that downstream validators cannot inspect.

### 12.3 Plan validation

Before artifact generation:

1. Pydantic validates the schema.
2. Referential integrity checks all IDs.
3. Source support checks each course-specific claim.
4. Deterministic lint checks scope, duration, item count, and hint completeness.
5. A contradiction check compares the plan against high-priority sources.
6. A budget estimator confirms the proposed artifact can be rendered and verified.

Failed plans are stored as rejected candidates and never sent directly to learners.

### 12.4 Artifact strategy

The architecture uses two modes:

1. **Constrained program mode — default.** GPT-5.6 emits a typed ArtifactProgram. A trusted deterministic renderer produces HTML from audited components.
2. **Custom HTML mode — experimental.** A model may generate a complete self-contained artifact, but it receives stricter static and dynamic verification and is disabled in the default learner flow.

The MVP MUST ship one polished constrained artifact type: a parameterized concept explorer combining a manipulable visual model, prediction prompt, feedback events, and transfer item. Depth is more valuable than a fragile catalog.

---

## 13. Artifact runtime and contract

### 13.1 ArtifactProgram

ArtifactProgram is a declarative, validated representation. It does not permit arbitrary imports, network calls, or eval-like behavior.

The MVP motion explorer program may contain:

~~~yaml
schema_version: artifact-program.motion-sign.v1
viewport:
  aspect_ratio: 16:9
  min_height_px: 420
parameters:
  initial_velocity:
    type: number
    min: -10
    max: 10
    step: 1
  acceleration:
    type: number
    min: -5
    max: 5
    step: 1
simulation:
  duration_s: 6
  timestep_s: 0.05
representations:
  - motion_track
  - velocity_time_plot
  - sign_table
prompts:
  prediction_item_id: item_predict_speed
events:
  - parameter_changed
  - prediction_submitted
  - simulation_started
  - checkpoint
  - completed
seed: 18472
~~~

JSON Schema and Pydantic validate the program. The renderer owns all executable code.

### 13.2 Generated HTML package

The renderer emits one content-addressed, self-contained HTML file:

- inline CSS and JavaScript;
- no external assets;
- no network request;
- no cookies or browser storage;
- no answer key;
- deterministic behavior for the same seed and initialization;
- responsive layout;
- accessible names and keyboard operation;
- a strict Content Security Policy.

Recommended CSP for the artifact:

~~~text
default-src 'none';
script-src 'unsafe-inline';
style-src 'unsafe-inline';
img-src data:;
font-src data:;
connect-src 'none';
media-src 'none';
object-src 'none';
frame-src 'none';
base-uri 'none';
form-action 'none'
~~~

The parent loads the artifact using an iframe sandbox containing only allow-scripts. It MUST NOT grant allow-same-origin, navigation, popups, forms, downloads, presentation, or storage capabilities.

### 13.3 Message protocol

The artifact and trusted parent communicate through a versioned postMessage bus.

Parent to artifact:

~~~json
{
  "protocol": "chalktrace-artifact.v1",
  "type": "init",
  "run_id": "run_01...",
  "artifact_id": "sha256:...",
  "seed": 18472,
  "public_state": {
    "locale": "en",
    "reduced_motion": false
  }
}
~~~

Artifact to parent:

~~~json
{
  "protocol": "chalktrace-artifact.v1",
  "type": "event",
  "run_id": "run_01...",
  "sequence": 7,
  "event": {
    "name": "prediction_submitted",
    "payload": {
      "item_id": "item_predict_speed",
      "response": "decrease"
    }
  }
}
~~~

Allowed artifact messages are:

- ready;
- event;
- checkpoint;
- complete;
- resize_request;
- fatal_error.

The parent MUST validate:

- event source is the exact iframe window;
- protocol and run ID match;
- artifact ID matches;
- sequence is monotonic;
- type is allowlisted;
- payload validates against a discriminated schema;
- payload stays below a size limit;
- item IDs belong to the active LessonSpec.

Because a sandboxed iframe without same-origin privileges has an opaque origin, validation relies on window identity, run capability, schema, and nonce rather than a conventional origin string alone.

Messages to an opaque-origin iframe may require a wildcard targetOrigin. The parent MAY use it only while targeting the exact iframe window and binding the message to an unguessable run capability; it MUST NOT treat the wildcard or received origin string as authentication.

### 13.4 Trusted grading

The iframe reports learner actions, never correctness. The trusted parent sends responses to the backend grader. The correct answer, tolerances, and misconception mappings are excluded from the artifact DOM and client initialization.

For offline packs, sensitive grading metadata may reside in the trusted application bundle; it MUST remain outside the iframe and ordinary lesson DOM. Hashing, packaging, or local encryption can reduce accidental exposure but cannot defeat a determined owner of the device, because the application must eventually grade locally. ChalkTrace therefore promises answer protection in the learning interface, not DRM or surveillance.

### 13.5 Accessibility

Accepted artifacts MUST:

- operate with keyboard only;
- expose semantic controls and focus order;
- provide a text equivalent for the visual state;
- not depend on color alone;
- honor reduced motion;
- maintain WCAG AA contrast;
- announce validation and simulation changes appropriately;
- support 200% zoom without losing actions;
- avoid time-limited responses.

The Playwright verifier includes keyboard traversal and automated accessibility checks. Automated scans do not replace one manual screen-reader pass on the contest artifact.

---

## 14. Exercise and misconception model

### 14.1 Supported item types

MVP item types:

- single-select MCQ;
- numeric response with units;
- prediction tied to an interactive state;
- short self-explanation used for feedback, not sole mastery evidence.

Each item has:

~~~yaml
schema_version: item-spec.v1
item_id: item_...
objective_id: obj_...
source_refs:
  - src_...
prompt: ...
response_type: single_select
choices:
  - choice_id: c1
    text: ...
  - choice_id: c2
    text: ...
grader:
  kind: trusted_key
difficulty:
  target_p_correct: 0.70
misconception_map:
  c2: mis_negative_accel_means_slower
hint_ladder_id: hint_...
exam_style_refs:
  - src_exam_...
~~~

The public representation omits the correct choice and any private rationale that would reveal it.

### 14.2 MCQ distractor rules

An accepted MCQ MUST have:

- exactly one defensible answer under the stated assumptions;
- a source-supported stem;
- parallel, concise choices;
- no grammatical or length cue;
- no “all of the above” or trick wording;
- each distractor mapped to a distinct misconception or calculational error;
- no distractor that is correct under a reasonable alternate interpretation;
- randomized display order from an injected seed;
- private canonical rationale for verification.

If a distractor cannot be associated with useful diagnostic evidence, remove it.

### 14.3 Numeric item rules

A numeric item specifies:

- canonical symbolic expression where possible;
- accepted units and conversions;
- absolute and relative tolerance;
- significant-figure policy if relevant;
- domain restrictions;
- forbidden singularities;
- deterministic parameter ranges;
- at least three boundary cases;
- executable checker tests.

String equality is not an acceptable numeric grader.

### 14.4 Self-explanation

GPT-5.6 may classify a short explanation against a rubric and produce formative feedback. That output:

- MUST be structured;
- MUST include cited rubric criteria;
- MUST pass the answer-leak guard;
- MUST NOT alone grant mastery;
- SHOULD be paired with a later objective item;
- MUST allow “ungradable” rather than forcing a score.

The original response and model classification remain linked in the trace.

---

## 15. Verifier gate

### 15.1 Verification philosophy

Generation and verification are adversarially separated. The builder supplies a candidate. The verifier receives only the candidate, allowed source evidence, schemas, and rubric needed for its check. It does not receive a builder chain of thought, and blind solvers do not receive the candidate answer key.

The final status is:

~~~text
verified =
    observed_required_stage_names == policy_required_stage_names
    AND policy_required_stage_names is not empty
    AND every required stage has status "pass"
    AND candidate hash and verifier policy version match the report
~~~

Any missing or indeterminate required stage yields rejection.

### 15.2 Stage pipeline

| Stage | Purpose | Required for |
|---|---|---|
| Schema | Ensure version and shape are valid | all candidates |
| Referential integrity | Validate concepts, objectives, spans, hints, and items | all |
| Source support | Confirm course-specific claims are entailed | all |
| Static artifact safety | Reject forbidden HTML/JS/CSP behavior | HTML |
| Determinism | Replay same seed and compare event/output hashes | interactive |
| Dynamic browser | Exercise three seeds and fuzz interactions | interactive |
| Blind solving | Independently solve without answer key | graded items |
| Executable math | Validate expressions, units, tolerances, boundaries | numeric |
| Distractor audit | Validate uniqueness and misconception mapping | MCQ |
| Hint leakage | Ensure no early stage asserts the answer | all graded items |
| Difficulty fit | Check intended learner p-correct is in target band | practice |
| Accessibility | Automated plus required manual checklist | interactive |

### 15.3 Source-support check

The checker builds a claim inventory from the LessonSpec and candidate. It verifies:

- cited span IDs exist and were in the generation context;
- copied formulas and definitions match normalized source content;
- notation is consistent;
- no answer depends on unstated outside facts;
- exam-style claims point to assessment sources;
- general background claims are labeled and do not override course conventions.

Simple deterministic comparisons run first. GPT-5.6 Sol may judge semantic entailment for complex claims, returning structured claim-by-claim evidence. A model pass never overrides a deterministic contradiction.

### 15.4 Static safety check

The artifact scanner rejects:

- external URLs or resource imports;
- fetch, XMLHttpRequest, WebSocket, EventSource, sendBeacon;
- cookies, localStorage, sessionStorage, IndexedDB;
- document.domain;
- top or opener access;
- popups, forms, downloads, navigation;
- eval, Function constructor, dynamic import, WebAssembly;
- service-worker registration;
- hidden or encoded external payloads;
- answer keys or canonical solutions in visible/hidden DOM;
- an invalid or weakened CSP;
- artifact size above the configured limit.

Constrained program artifacts should pass by construction, but the check still runs on the rendered output.

### 15.5 Dynamic browser check

Playwright runs the artifact using three deterministic seeds. For each seed it:

1. loads the sandbox exactly as production does;
2. requires ready within two seconds;
3. traverses controls by keyboard;
4. exercises min, max, typical, and randomized parameter values;
5. performs at least 20 seconds of seeded interaction fuzzing;
6. records console errors, uncaught exceptions, request attempts, layout overflow, event schemas, and completion;
7. repeats the seed to compare deterministic traces;
8. confirms completion is reachable;
9. confirms invalid event injection cannot alter trusted state.

Any browser error, network attempt, protocol violation, nondeterminism, or unreachable completion rejects the candidate.

### 15.6 Triple blind solving

Every graded item is solved independently three times:

- GPT-5.6 Terra, verifier seed/configuration A;
- GPT-5.6 Terra, verifier seed/configuration B;
- GPT-5.6 Sol, independent configuration.

Solvers receive the prompt, public choices or response specification, relevant source spans, and allowed tools. They do not receive:

- builder identity;
- canonical answer;
- canonical rationale;
- distractor-to-misconception map;
- previous solver output.

Acceptance requires the blind consensus to match the private canonical answer. **Any solver disagreement rejects the item**, even if two form a majority. The disagreement is useful evidence that the item is ambiguous or brittle.

The report stores final structured answers and concise justifications required for audit. It does not require or store hidden model chain of thought.

Verifier seeds control application-owned choices such as case order, option permutation, and equivalent prompt variant. They do not assume that the model API exposes a deterministic seed or that repeated model output is bit-for-bit reproducible.

### 15.7 Executable numeric verification

For math and numeric items:

- SymPy canonicalizes and compares expressions where suitable;
- a unit library validates dimensions and conversions;
- a trusted checker evaluates generated parameter cases;
- boundary, zero, sign, and singularity cases are mandatory;
- property-based tests generate additional valid inputs;
- floating-point comparison uses declared tolerances.

All three blind solvers still run. Executable agreement is necessary but not sufficient because a formally valid expression can answer an ambiguous question.

### 15.8 Distractor audit

The audit checks:

1. unique correct answer;
2. each distractor is definitely false under stated assumptions;
3. each distractor follows from its mapped misconception;
4. mappings are one-to-one unless explicitly justified;
5. no choice is a clue through wording or formatting;
6. option order does not change validity;
7. source conventions do not make another option defensible.

A structured GPT-5.6 audit MAY supplement deterministic checks. Any plausible defense of a second option rejects the candidate.

### 15.9 Hint leakage verification

The leakage guard is item-aware. It checks whether a hint:

- states the correct option;
- asserts the answer value;
- eliminates enough options to reveal the result;
- performs all remaining operations;
- repeats a distinctive answer phrase;
- leaks through metadata or accessibility text.

In an MCQ, options already appear in the question; merely mentioning an option is not automatically a leak. Asserting that it is correct is.

The checker runs on every hint stage and on tutor feedback. Property tests generate paraphrases, formatting variants, numeric equivalents, and option aliases.

### 15.10 Difficulty check

Practice targets the zone of proximal development:

~~~text
0.60 <= predicted_probability_correct <= 0.80
~~~

For the sample course, difficulty uses a calibrated heuristic based on:

- prerequisite mastery;
- prior attempts on the objective;
- item complexity;
- representation novelty;
- assistance history;
- known misconception match.

If a trained knowledge tracer is added, it MUST beat a declared heuristic baseline on held-out data and pass calibration checks before influencing authoritative selection. Otherwise the heuristic remains primary.

### 15.11 VerificationReport

Every candidate receives an immutable report:

~~~yaml
schema_version: verification-report.v1
report_id: vr_...
candidate_id: cand_...
candidate_hash: sha256:...
verifier_version: git:...
created_at: 2026-07-14T12:00:00Z
status: rejected
stages:
  - name: blind_solve
    status: fail
    code: solver_disagreement
    evidence_refs:
      - evidence/solver_a.json
      - evidence/solver_b.json
summary: One solver found a second defensible option.
publishable: false
~~~

The database contains no route that directly writes verified=true. Publication calls a single gate function that checks the report, candidate hash, required stage set, and verifier version inside one transaction.

### 15.12 Rebuild loop

The orchestrator allows at most three candidates per lesson build:

1. candidate 1;
2. targeted rebuild using structured rejection codes;
3. final rebuild with GPT-5.6 Sol if budget permits.

After the limit, the job fails clearly and retains all evidence. Infinite self-repair loops are prohibited.

---

## 16. Deterministic pedagogy engine

### 16.1 Pure-function boundary

Every public pedagogy function takes complete state and explicit context:

~~~python
decision = plan_next(
    learner_state=state,
    graph=graph,
    verified_inventory=inventory,
    now=now,
    seed=seed,
    policy=policy,
)
~~~

It returns a value and decision trace without side effects. The API layer persists returned events.

The package MUST NOT import the OpenAI client, HTTP libraries, database sessions, environment variables, system time, or a global RNG.

### 16.2 Session phases

A focused session follows:

1. **Retrieve:** one due prerequisite or recent objective without help.
2. **Diagnose:** one discriminating item if evidence is uncertain.
3. **Learn:** the interactive artifact for the selected concept.
4. **Practice:** 2–4 varied items in the target difficulty band.
5. **Transfer:** one item with a changed representation or surface context.
6. **Reflect:** learner names the decisive rule.
7. **Schedule:** update FSRS using assistance-aware evidence.

For a short session, phases may be compressed, but transfer and scheduling SHOULD remain.

### 16.3 Eligibility

A concept is eligible when:

- all hard prerequisites are mastered or selected for repair;
- at least one verified lesson/item is available;
- its source version is current;
- it is not blocked by an unresolved graph conflict.

The planner orders eligible activities by:

1. overdue review;
2. prerequisite repair blocking high-importance concepts;
3. exam importance and proximity;
4. misconception recurrence;
5. ZPD fit;
6. interleaving distance;
7. deterministic seeded tie-break.

The planner returns machine-readable reason codes and a learner explanation.

### 16.4 Mastery state

Per objective:

~~~yaml
objective_id: obj_...
p_known: 0.83
mastered: false
mastered_at: null
last_attempts: []
misconception_evidence: {}
fsrs_card: {}
version: 12
~~~

Evidence updates p_known or an equivalent calibrated score. The exact estimator is versioned. The mastery event fires only when all gates pass:

- p_known at or above 0.95;
- at least one correct brain-only attempt;
- at least two of the last three hard items correct;
- no worked-step assistance on the qualifying evidence;
- prerequisites remain achieved.

“Brain-only” means no hint, no revealed solution, and no external-answer signal available to the application. It cannot guarantee the learner did not use an external tool, so the UI should say “unaided in ChalkTrace,” not make surveillance claims.

### 16.5 Assistance weights

Suggested evidence weights:

| Highest hint used | Correctness label | Mastery evidence multiplier |
|---|---|---:|
| none | unaided correct | 1.00 |
| nudge | lightly assisted | 0.70 |
| conceptual | assisted | 0.35 |
| worked_step | guided completion | 0.00 |
| answer_and_reflection | exposure | 0.00 |

Wrong answers always record evidence. These multipliers are policy parameters, not universal scientific constants; evaluate and version them.

### 16.6 Hint state machine

Allowed transitions:

~~~text
none -> nudge
nudge -> conceptual
conceptual -> worked_step
worked_step -> answer_and_reflection
~~~

No reverse or skipped transition is accepted. A transition requires an attempt or explicit “more help” action according to policy. The state is keyed by learner, item version, and attempt run.

### 16.7 FSRS scheduling

FSRS-6 schedules review cards using explicit:

- prior card state;
- rating derived from objective performance and assistance;
- review time passed into the function;
- policy parameters.

The system MUST use a maintained, tested FSRS implementation or a faithful port with cross-language golden tests. It MUST NOT label a simplified Leitner heuristic as FSRS.

Mapping example:

- Again: incorrect or worked-step completion;
- Hard: correct with conceptual help or slow unstable recall;
- Good: unaided correct within expected conditions;
- Easy: unaided transfer correct with high confidence and no recent misconception.

The user may manually choose a rating, but the UI exposes the proposed rating and effect.

### 16.8 Interleaving and variety

The planner avoids consecutive items that share:

- the same numeric parameters;
- the same surface story;
- the same representation;
- the same correct option position;
- the same objective when a due interleaving candidate exists.

Variation is deterministic from seed and cannot invalidate the verified parameter domain.

### 16.9 Monotonic mastery

Mastered is an achieved event. A later failure can set:

- stability: fragile;
- review_priority: high;
- current_recall_risk: elevated.

It does not delete mastered_at. This preserves auditability while still responding to forgetting.

---

## 17. OpenAI integration

### 17.1 API choice

Use the official OpenAI SDK and Responses API. Responses is the primary interface for current models, structured output, tool use, and future orchestration. All calls live behind one typed client so model changes do not leak into domain logic.

### 17.2 Model routing

Current intended routing:

| Task | Model | Reasoning | Why |
|---|---|---|---|
| Curriculum graph | gpt-5.6-sol | high | complex synthesis and source reconciliation |
| LessonSpec | gpt-5.6-sol | high | high-value pedagogical planning |
| ArtifactProgram candidate | gpt-5.6-terra | medium | capable, lower-cost structured generation |
| Terra blind solvers | gpt-5.6-terra | high | independent verification at balanced cost |
| Final blind solver | gpt-5.6-sol | high | strongest independent adjudication |
| Bulk low-risk labels | gpt-5.6-luna | low or medium | optional cost-sensitive classification |
| Semantic source audit | gpt-5.6-sol | high | fail-closed high-value check |

Model IDs, reasoning levels, timeouts, and prices MUST be configuration, not scattered constants. Model availability and pricing change; record the docs review date and actual usage from API responses.

### 17.3 Structured outputs

Every domain-producing call uses a strict JSON schema. The client:

1. supplies the schema and stable system instructions;
2. requests structured output;
3. handles refusal and incomplete responses explicitly;
4. validates with Pydantic;
5. runs semantic validators;
6. stores raw response metadata separately from the accepted domain object;
7. retries only safe, idempotent failures.

JSON that validates syntactically can still be pedagogically wrong. Structured output is a boundary control, not verification.

### 17.4 Prompt design

Prompts have:

- stable static preamble first;
- version and role;
- non-negotiable constraints;
- output schema;
- one or two high-quality examples where useful;
- course data in a delimited suffix;
- explicit source-span IDs;
- no secrets.

The stable prefix improves prompt-cache eligibility. Prompt versions are content hashes recorded in every trace.

### 17.5 Context selection

Do not send an entire course simply because the context window is large. The context builder selects:

- direct source spans for the target concept;
- prerequisite definitions;
- relevant exam-style examples;
- declared misconceptions;
- notation glossary;
- graph neighborhood;
- contradictions or warnings.

The trace records included span IDs and omitted-token counts. Oversized contexts increase cost, latency, and distraction.

### 17.6 Reliability

The client implements:

- connect and overall deadlines;
- capped exponential backoff with jitter for transient failures;
- idempotency keys for build stages;
- rate-limit awareness;
- a concurrency semaphore;
- cancellation;
- background execution for long builds;
- response-status and incomplete-detail handling;
- token and dollar budget checks before retries;
- no retry for invalid schema without a revised prompt/candidate version.

### 17.7 Cost controls

Each workspace defines:

- per-build maximum;
- per-day maximum;
- per-course maximum;
- maximum candidate count;
- model escalation policy.

Before starting, the UI shows an estimated ceiling. During execution, the ledger records input, cached input, output, tool usage, latency, and estimated cost. A budget breach stops new calls but preserves completed evidence.

### 17.8 Data handling

The application sends only the source text needed for the selected task. Raw files SHOULD remain local unless the user explicitly chooses a file-input workflow. The UI MUST explain that API processing is not the same as fully offline processing.

API keys:

- come from environment variables or OS credential storage;
- never enter course state, browser storage, logs, prompts, or crash reports;
- are redacted from exceptions;
- are never accepted from generated artifacts.

### 17.9 Development-time Codex workflow

Codex SHOULD be used for:

- repository scaffolding;
- implementing typed vertical slices;
- generating and strengthening tests;
- threat-model review;
- accessibility review;
- profiling and cleanup;
- maintaining ADRs and change logs;
- preparing the final README and demo checklist.

Humans remain responsible for accepting product choices, reviewing security-sensitive code, running the app, and ensuring submission claims match evidence.

---

## 18. Storage and data model

### 18.1 Workspace layout

All durable state lives under the chosen course root:

~~~text
<course-root>/
├── syllabus.pdf
├── notes/
└── .chalktrace/
    ├── workspace.json
    ├── manifests/
    │   └── course-manifest.v1.json
    ├── sources/
    │   ├── documents.jsonl
    │   └── spans.jsonl
    ├── graphs/
    │   └── graph-<hash>.json
    ├── lessons/
    │   └── <lesson-id>/<version>/lesson-spec.json
    ├── artifacts/
    │   └── sha256/<prefix>/<hash>.html
    ├── verification/
    │   └── <report-id>/
    ├── events/
    │   └── events-YYYY-MM.jsonl
    ├── snapshots/
    ├── cache-packs/
    ├── logs/
    └── index.sqlite
~~~

Atomic write pattern:

1. write a temporary file inside .chalktrace;
2. flush and fsync where supported;
3. compute and verify hash;
4. rename atomically;
5. append the event referencing the hash;
6. update SQLite projection transactionally.

### 18.2 Event log

The append-only event envelope:

~~~yaml
schema_version: trace-event.v1
event_id: evt_01...
event_type: attempt.recorded
aggregate_type: learner_objective
aggregate_id: learner_local:obj_...
aggregate_version: 12
occurred_at: 2026-07-14T12:00:00Z
recorded_at: 2026-07-14T12:00:00Z
actor: learner_local
causation_id: decision_...
correlation_id: session_...
payload: {}
payload_hash: sha256:...
~~~

Event types include:

- source.discovered;
- source.extracted;
- graph.proposed;
- graph.corrected;
- lesson.planned;
- candidate.rendered;
- verification.stage_completed;
- candidate.rejected;
- artifact.published;
- session.planned;
- attempt.recorded;
- hint.advanced;
- misconception.observed;
- mastery.achieved;
- review.scheduled;
- cache_pack.created;
- budget.stopped.

### 18.3 SQLite projections

SQLite accelerates queries with tables:

- workspace;
- document;
- source_span;
- graph_version;
- concept;
- objective;
- misconception;
- lesson_spec;
- artifact;
- verification_report;
- verification_stage;
- job;
- session;
- attempt;
- hint_state;
- objective_state;
- misconception_evidence;
- fsrs_card;
- trace_event;
- model_call;
- cost_ledger.

Foreign keys are enabled. Migrations are versioned. A rebuild command deletes only index.sqlite after validating the target path, then recreates it from durable files and events.

### 18.4 Content addressing

Artifacts, reports, source versions, prompts, and domain objects use SHA-256 content hashes. IDs for user-facing entities are stable UUIDv7 or ULID values; hashes represent immutable content, not identity.

### 18.5 Concurrency

The single-user MVP still needs safe concurrency:

- one workspace writer lock;
- optimistic aggregate versions;
- idempotency keys on jobs and events;
- database write transactions;
- artifact publication compare-and-swap;
- graceful recovery of jobs left running after process death.

---

## 19. Backend API

### 19.1 Conventions

- Base path: /api/v1
- JSON only except file selection handled locally
- Pydantic v2 for every request, response, event, and stored boundary object
- RFC 9457 problem details for errors
- generated OpenAPI client for the frontend
- request ID and trace ID on every response
- no answer keys in public API schemas

### 19.2 Core endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | /health | liveness, version, dependency status |
| GET | /doctor | safe diagnostic summary |
| POST | /workspaces/open | open or initialize an allowed course root |
| GET | /workspaces/current | workspace summary |
| POST | /ingestion/scan | scan and extract supported files |
| GET | /ingestion/files | inventory and warnings |
| POST | /graphs/generate | queue cited graph generation |
| GET | /graphs/current | retrieve current graph |
| POST | /graphs/edits | create a versioned human correction |
| POST | /lessons/build | queue plan, render, and verify |
| GET | /lessons | list verified/stale/building lessons |
| GET | /lessons/{id} | public LessonSpec projection |
| GET | /lessons/{id}/trace | source and verification trace |
| GET | /artifacts/{hash} | serve accepted content by exact hash |
| POST | /sessions | create deterministic session plan |
| GET | /sessions/{id}/next | retrieve next activity and why |
| POST | /attempts | grade and record a response |
| POST | /attempts/{id}/hint | advance exactly one hint stage |
| GET | /reviews/due | retrieve due queue |
| POST | /cache-packs | build an offline pack |
| GET | /jobs/{id} | job state and stage |
| POST | /jobs/{id}/cancel | request cancellation |
| GET | /costs | local cost ledger |
| GET | /export | portable workspace export |

### 19.3 WebSocket or server-sent events

Use a single event stream for build/job progress. Server-sent events are sufficient if the client sends actions over HTTP; WebSocket is acceptable if already tested.

Public job events:

~~~json
{
  "event": "verification.stage_completed",
  "job_id": "job_...",
  "sequence": 8,
  "stage": "dynamic_browser",
  "status": "passed",
  "summary": "Three seeds completed without errors."
}
~~~

Do not stream hidden answers, raw solver secrets, API keys, or unrestricted model output.

### 19.4 Error model

Example:

~~~json
{
  "type": "https://chalktrace.dev/problems/solver-disagreement",
  "title": "Candidate verification failed",
  "status": 422,
  "detail": "Independent solvers did not agree.",
  "instance": "/api/v1/jobs/job_...",
  "code": "solver_disagreement",
  "retryable": true,
  "may_incur_cost": true,
  "trace_id": "trace_..."
}
~~~

User-facing messages are mapped from stable codes, not raw exception text.

---

## 20. Frontend architecture

### 20.1 Stack

- React 18 or later stable version;
- TypeScript strict mode;
- Vite;
- Tailwind CSS plus a small token system;
- TanStack Query for server state;
- a lightweight finite-state machine or reducer for lesson flow;
- generated API types;
- Vitest and Testing Library;
- Playwright for end-to-end;
- service worker through a maintained Vite PWA integration.

Avoid a large global state store unless demonstrated need exists.

### 20.2 UI state ownership

| State | Owner |
|---|---|
| Durable learner/course state | backend event log |
| Server query cache | TanStack Query |
| Current response draft | local component |
| Hint stage | backend, mirrored read-only |
| Artifact transient state | sandboxed iframe, checkpointed via events |
| Correctness/mastery | backend only |
| Offline cache manifest | service worker plus backend-generated pack |
| Demo guide position | local UI preference |

### 20.3 Visual language

The UI SHOULD feel like a precise study instrument:

- warm neutral background;
- ink-like primary text;
- one saturated accent for action;
- green reserved for verified/accepted;
- amber for stale/review;
- red for rejected/error;
- monospaced treatment only for trace IDs and technical evidence;
- cards used sparingly;
- motion functional and reduced-motion aware.

Verification badges MUST include text and icons, not color alone.

### 20.4 Trust trace component

The trace is a vertical evidence timeline with expandable steps:

~~~text
[Source] Lecture 3, PDF page 4
   ↓ supports
[Objective] Reason about velocity and acceleration signs
   ↓ planned by GPT-5.6 Sol, prompt v1.3
[Artifact] Motion explorer, seed 18472
   ↓ passed
[Verification] 11/11 required stages
   ↓ observed
[Attempt] Selected distractor c2, no hint
   ↓ evidence for
[Misconception] Negative acceleration means slowing
   ↓ caused
[Next item] Direction/sign contrast, predicted p-correct 0.68
~~~

Default text is learner-friendly. An “Engineering details” disclosure shows hashes, model IDs, tokens, timestamps, and report artifacts.

### 20.5 Offline behavior

The service worker caches:

- application shell;
- current graph projection;
- verified artifact hashes in selected review pack;
- public LessonSpecs;
- trusted offline grading bundle;
- hint ladders;
- due schedule;
- source excerpts referenced by cached lessons.

It MUST NOT cache:

- API keys;
- unverified artifacts;
- raw model output;
- unrestricted source files unless explicitly requested;
- outdated grading bundles after manifest mismatch.

The offline pack has a signed or hashed manifest. Startup validates hashes before enabling an item.

---

## 21. Security, privacy, and abuse resistance

### 21.1 Threat model

Primary assets:

- course materials;
- learner attempts and inferred misconceptions;
- answer keys;
- API credentials;
- accepted artifact integrity;
- verification reports;
- cost budget;
- application and host filesystem.

Primary adversaries and failures:

- malicious content embedded in a course document;
- unsafe generated code;
- a learner inspecting client state for answers;
- path traversal or symlink escape;
- forged postMessage events;
- replayed or out-of-order attempts;
- a model hallucinating source support;
- a candidate marking itself verified;
- excessive model calls causing unexpected cost;
- stale offline content;
- sensitive data leaking through logs.

### 21.2 Controls

| Threat | Control |
|---|---|
| Prompt injection in source | delimit data, instruction hierarchy, suspicious-span flags, no document-driven tools |
| Generated code escape | constrained DSL, sandbox without same-origin, strict CSP, static and dynamic checks |
| Answer inspection | private grader, no keys in iframe/DOM/public schemas, cache separation |
| Path traversal | canonical root containment, literal paths, extension/MIME allowlist |
| Forged iframe event | window identity, run nonce, schema, sequence, item allowlist |
| Event replay | event ID uniqueness and aggregate version |
| False citations | immutable span IDs, claim inventory, deterministic contradiction checks |
| Verification bypass | one gate-owned publication transaction, database constraints |
| Cost abuse | per-job/day/course caps, concurrency limit, preflight estimate, cancellation |
| Offline tampering/staleness | content hashes, pack manifest, exact artifact IDs, source-version invalidation |
| Log leakage | structured redaction, no raw keys, opt-in source excerpts, bounded retention |

### 21.3 Generated content policy

The learner controls the course materials. The system SHOULD still:

- reject content that cannot be safely rendered;
- avoid generating abusive personalized feedback;
- avoid claiming professional certification or guaranteed outcomes;
- provide a report mechanism for incorrect or harmful content;
- distinguish quoted source content from system-generated language;
- apply age-appropriate safeguards if the target audience expands below the age of majority.

The contest MVP is designed for adult learners. A child-directed release requires a separate legal, consent, privacy, and safety review.

### 21.4 Privacy defaults

- No account is required for local use.
- No analytics leave the device by default.
- Course materials remain in the selected folder except explicit API payloads.
- Export and deletion are first-class.
- The user can inspect model-call source-span IDs.
- Raw source text in logs is disabled by default.
- Local retention is indefinite until the user deletes or exports; the UI explains this.
- Deleting .chalktrace removes derived state but never original course files.

### 21.5 Security tests before release

- dependency and secret scan;
- path traversal and symlink tests on supported platforms;
- CSP and iframe escape tests;
- malicious postMessage fuzzing;
- prompt-injection corpus;
- answer-key search over built frontend and artifact output;
- API authorization boundary test, even in local single-user mode;
- malformed and oversized file tests;
- replay and duplicate event tests;
- corrupted offline pack tests.

---

## 22. Jobs, reliability, and recovery

### 22.1 Job model

Long-running tasks execute as durable jobs:

~~~yaml
job_id: job_...
job_type: lesson_build
workspace_id: ws_...
idempotency_key: ...
state: running
stage: blind_solve
attempt: 1
max_attempts: 3
created_at: ...
heartbeat_at: ...
cancel_requested: false
input_hash: sha256:...
budget:
  max_usd: 3.00
  spent_usd: 0.72
~~~

State transitions:

~~~text
queued -> running -> succeeded
                  -> failed
                  -> cancelled
                  -> budget_stopped
running after expired heartbeat -> recovering -> running/failed
~~~

### 22.2 Idempotency

A job idempotency key covers workspace version, input hash, requested operation, prompt version, model route, and policy version. Repeating the same request returns the existing or completed job unless force-rebuild creates a new explicit version.

Model calls cannot always be exactly-once. The system MUST make their effects idempotent:

- store response under call ID;
- validate before projection;
- append domain event once;
- charge ledger from unique provider response ID or local call ID;
- never publish twice.

### 22.3 Failure recovery

On startup:

1. validate workspace layout;
2. acquire writer lock;
3. scan running jobs;
4. mark expired heartbeats recovering;
5. resume only stages with complete durable inputs and safe idempotency;
6. otherwise fail with a clear recovery code;
7. rebuild SQLite if integrity check fails and durable files are valid.

Partial model text is never treated as a candidate. Partial verification evidence remains diagnostic but cannot satisfy a stage.

### 22.4 Cancellation

Cancellation:

- stops scheduling new stages;
- requests provider cancellation where supported;
- terminates owned Playwright work;
- preserves completed artifacts and ledger entries;
- marks the candidate non-publishable;
- tells the user that in-flight provider cost may already have occurred.

---

## 23. Observability and explainability

### 23.1 Structured logging

Every log record includes:

- timestamp;
- severity;
- event name;
- request, trace, correlation, and job IDs;
- workspace ID pseudonym;
- component;
- duration;
- result code;
- redaction status.

Source text, learner free text, answer keys, and credentials are excluded unless a developer deliberately enables a local diagnostic flag.

### 23.2 Model-call record

For every call:

~~~yaml
call_id: call_...
purpose: lesson_plan
model: gpt-5.6-sol
reasoning_effort: high
prompt_version: sha256:...
source_span_ids: []
started_at: ...
duration_ms: 12840
status: completed
provider_response_id: ...
usage:
  input_tokens: 0
  cached_input_tokens: 0
  output_tokens: 0
estimated_cost_usd: 0.0
domain_output_hash: sha256:...
~~~

Prices are snapshot configuration with a reviewed-at timestamp. The provider usage response is authoritative for tokens; the local ledger estimate is labeled accordingly.

### 23.3 DecisionTrace

Pedagogy returns:

~~~yaml
decision_id: decision_...
policy_version: pedagogy.v1
chosen_item_id: item_...
eligible_count: 6
reason_codes:
  - misconception_repair
  - zpd_match
features:
  prerequisite_ready: true
  predicted_p_correct: 0.68
  overdue_days: 0
  misconception_strength: 0.81
tie_break_seed: 9921
explanation: This item targets the sign misconception seen in your last answer.
~~~

The trace provides explanations without exposing private answer data or model chain of thought.

### 23.4 Audit export

A user or judge can export:

- workspace manifest;
- graph versions;
- public LessonSpecs;
- artifact hashes;
- verification summaries and non-secret evidence;
- attempts and assistance levels;
- mastery/scheduling events;
- model and cost ledger;
- policy and prompt versions.

The export MUST identify omitted private data and why.

---

## 24. Testing strategy

### 24.1 Test pyramid

The release requires:

- fast unit tests for domain functions;
- property tests for invariants and state machines;
- contract tests for schemas and message bus;
- integration tests for storage, API, model stubs, and verifier;
- browser tests for the complete flow;
- a small live-model eval suite run manually or in a protected CI job;
- one clean-install smoke test.

Network-free tests are the default. Live model tests are explicitly marked and never required for routine local unit testing.

### 24.2 Pedagogy tests

Target 100% branch coverage in the pedagogy package. Required properties:

- planner output references only eligible verified items;
- identical inputs produce identical output;
- time and seed changes are the only intended nondeterministic inputs;
- mastery achieved events are monotone;
- worked-step evidence cannot qualify mastery;
- no hint stage can be skipped;
- no answer revealed before worked_step;
- ZPD selection stays within 0.60–0.80 when a matching item exists;
- prerequisite blocking is respected;
- overdue reviews precede new content under policy;
- FSRS golden cases match the selected implementation.

### 24.3 Verifier tests

Build a fixture corpus with:

- valid MCQ;
- two-defensible-answer MCQ;
- distractor unrelated to misconception;
- wrong canonical key;
- numeric unit mismatch;
- tolerance too wide;
- singularity in parameter range;
- answer leaked in conceptual hint;
- answer hidden in aria-label;
- artifact calling fetch;
- artifact using storage;
- nondeterministic artifact;
- artifact never emitting ready;
- artifact console error after random interaction;
- forged message;
- valid artifact.

For every invalid fixture, assert exact rejection stage and code. Add mutation tests around gate boolean logic so removing one required check causes a failing test.

### 24.4 Ingestion tests

- UTF-8 and BOM text;
- malformed PDF;
- scanned PDF with no text;
- duplicate documents;
- changed source version;
- Unicode formulas;
- heading and page boundaries;
- symlink/junction escape;
- excessive nesting;
- oversized file;
- prompt-injection phrase preserved and flagged;
- rebuild from source manifests.

### 24.5 API contract tests

- generated OpenAPI client compiles;
- public payload never includes private grader fields;
- invalid schema returns problem details;
- duplicate idempotency key is safe;
- stale aggregate version conflicts;
- stale artifact cannot start a new session;
- only a valid report can publish;
- offline pack contains only accepted hashes;
- raw exceptions are never returned.

### 24.6 End-to-end tests

The primary deterministic E2E:

1. open sample workspace;
2. inspect source citation;
3. load verified motion explorer;
4. submit mapped distractor;
5. receive non-leaking feedback;
6. request hints through each stage;
7. observe adapted next item and reason;
8. complete it unaided;
9. inspect changed objective state;
10. create offline pack;
11. block network;
12. complete due review.

The build E2E uses recorded GPT responses for reproducibility, then runs the real verifier. A separate protected test rebuilds live.

### 24.7 Accessibility and visual tests

- axe or equivalent automated scan;
- keyboard-only route;
- focus restoration after dialogs;
- screen-reader smoke pass;
- 200% zoom;
- narrow and desktop viewport;
- reduced motion;
- color-blind-safe verification states;
- screenshot regression for the five demo frames.

---

## 25. ML and AI evaluation

### 25.1 Evaluation sets

Maintain versioned held-out scenarios:

- 40 source-to-concept extraction cases;
- 40 source-grounded lesson plans;
- 60 exercise verification cases;
- 40 hint-leak cases;
- 40 misconception-mapping cases;
- 20 end-to-end sample learner traces.

No prompt or threshold tuning may use the final held-out set.

### 25.2 Metrics

Course graph:

- source citation precision;
- concept coverage;
- prerequisite edge precision;
- cycle rate;
- human correction count.

Lesson plan:

- source entailment;
- objective alignment;
- scope fit;
- misconception relevance;
- schema success.

Verifier:

- unsafe/incorrect rejection recall;
- valid candidate acceptance precision;
- false rejection rate;
- solver disagreement rate;
- stage latency and cost.

Hint guard:

- answer-leak recall;
- safe-hint acceptance;
- item-aware MCQ false positives.

Difficulty:

- Brier score;
- expected calibration error;
- coverage of target ZPD;
- outcome by assistance level.

### 25.3 Gates

Before the contest build is called release-ready:

- all known incorrect fixtures are rejected;
- accepted sample items have zero human-discovered answer errors;
- hint-leak recall is 100% on the adversarial release corpus;
- source citation precision is 100% on published sample lessons;
- all accepted interactive artifacts pass three-seed browser checks;
- deterministic pedagogy tests pass for at least 10,000 generated state sequences.

These are engineering release gates for the curated sample, not universal performance claims.

### 25.4 Knowledge tracing

A trained knowledge tracer is optional. If attempted:

1. define the heuristic baseline first;
2. train only on properly licensed or competition-allowed datasets;
3. split by learner to prevent leakage;
4. report AUC and calibration;
5. compare downstream ZPD selection, not AUC alone;
6. serialize feature schema with the model;
7. retain the heuristic fallback;
8. prevent the model from directly changing mastered state.

Do not include a model merely to increase the ML count. A calibrated rule system with visible evidence is more credible than an unevaluated neural component.

### 25.5 Human review rubric

Two reviewers independently score sample lessons on:

- correctness;
- source fidelity;
- clarity;
- course-style match;
- distractor quality;
- hint progression;
- accessibility;
- transfer value.

Resolve disagreements and keep the rubric plus final annotations in reports.

---

## 26. Performance and resource budgets

### 26.1 Runtime budgets

| Component | Budget |
|---|---:|
| FastAPI idle memory | below 250 MB |
| Browser application, excluding browser base | below 300 MB |
| SQLite database for sample | below 100 MB |
| Single artifact HTML | below 1 MB |
| Offline pack for sample | below 20 MB |
| Deterministic grading | p95 below 100 ms |
| Planner function | p95 below 50 ms |
| Artifact ready | below 2 seconds |
| API non-generation endpoints | p95 below 300 ms |

Model generation and blind solving are asynchronous and displayed as such. Do not hide a 30-second model call behind a fake instantaneous progress animation.

### 26.2 Model budgets

Recommended contest defaults:

- graph generation: one Sol call plus at most one repair;
- lesson plan: one Sol call plus at most one repair;
- artifact candidate: up to two Terra candidates;
- blind verification: two Terra plus one Sol per graded item, batched carefully where independence is preserved;
- semantic source audit: one Sol call per lesson candidate;
- maximum live demo build spend: configurable, with a conservative default ceiling.

The exact dollar ceiling MUST be set from current pricing and measured token traces immediately before demo recording.

### 26.3 Optimization order

1. remove unnecessary context;
2. cache stable prompt prefixes;
3. avoid rebuilding unchanged content;
4. use constrained artifact programs;
5. parallelize independent verifier stages within provider and local limits;
6. batch safe classifications;
7. route low-risk work to Luna only after quality evaluation;
8. optimize code after profiling.

Never reduce solver independence or skip a gate to save cost.

---

## 27. Repository blueprint

~~~text
.
├── AGENTS.md
├── README.md
├── LICENSE
├── SECURITY.md
├── CHANGELOG.md
├── pyproject.toml
├── uv.lock
├── .env.example
├── Makefile
├── docs/
│   ├── product-engineering-spec.md
│   ├── architecture/
│   │   ├── adr-0001-local-first-web.md
│   │   ├── adr-0002-constrained-artifact-program.md
│   │   ├── adr-0003-fail-closed-verifier.md
│   │   └── adr-0004-event-log-and-derived-sqlite.md
│   ├── threat-model.md
│   ├── evaluation-plan.md
│   ├── demo-script.md
│   └── codex-workflow.md
├── core/
│   ├── api/
│   ├── ingest/
│   ├── pedagogy/
│   ├── ai/
│   ├── builder/
│   ├── verifier/
│   ├── artifacts/
│   ├── trace/
│   ├── storage/
│   ├── jobs/
│   └── settings.py
├── apps/
│   └── web/
├── schemas/
│   ├── lesson-spec.v1.json
│   ├── artifact-program.v1.json
│   ├── artifact-message.v1.json
│   └── verification-report.v1.json
├── sample_course/
│   ├── README.md
│   ├── materials/
│   ├── expected/
│   └── .chalktrace-demo/
├── tests/
│   ├── unit/
│   ├── property/
│   ├── contract/
│   ├── integration/
│   ├── e2e/
│   ├── fixtures/
│   └── adversarial/
├── evals/
│   ├── datasets/
│   ├── graders/
│   ├── run.py
│   └── reports/
├── scripts/
│   ├── bootstrap_demo.py
│   ├── rebuild_index.py
│   ├── export_audit.py
│   └── release_check.py
└── .github/
    └── workflows/
        ├── ci.yml
        └── live-evals.yml
~~~

Keep package APIs narrow. Domain modules SHOULD not import FastAPI or frontend concerns.

---

## 28. Dependencies and developer environment

### 28.1 Baseline

- Python 3.12;
- Node.js 20 LTS or newer supported LTS;
- uv for Python environment and locking;
- npm for the web package unless the team standardizes another manager;
- Chromium installed through Playwright;
- Git.

### 28.2 Python dependencies

Core candidates:

- fastapi;
- uvicorn;
- pydantic and pydantic-settings;
- openai;
- httpx;
- PyMuPDF;
- python-docx only if DOCX ships;
- SQLAlchemy 2 or focused sqlite3 repository layer;
- alembic if SQLAlchemy is used;
- fsrs;
- sympy;
- pint;
- playwright;
- structlog;
- orjson where measured;
- typer for CLI.

Development:

- pytest;
- pytest-asyncio;
- pytest-cov;
- hypothesis;
- mypy;
- ruff;
- bandit or equivalent;
- pip-audit.

Before pinning, verify maintenance, Python 3.12 support, license, and current security status.

### 28.3 Frontend dependencies

Candidates:

- react and react-dom;
- @tanstack/react-query;
- react-router;
- zod for client-side runtime validation;
- Tailwind;
- Vite PWA plugin;
- Vitest;
- Testing Library;
- Playwright;
- axe integration;
- OpenAPI type generator.

Use platform APIs and small components before adding dependency weight.

### 28.4 Environment variables

The .env.example SHOULD define:

~~~dotenv
OPENAI_API_KEY=
CHALKTRACE_OPENAI_GRAPH_MODEL=gpt-5.6-sol
CHALKTRACE_OPENAI_BUILD_MODEL=gpt-5.6-terra
CHALKTRACE_OPENAI_VERIFY_MODEL=gpt-5.6-sol
CHALKTRACE_MAX_JOB_USD=3.00
CHALKTRACE_MAX_DAILY_USD=10.00
CHALKTRACE_LOG_LEVEL=INFO
CHALKTRACE_DIAGNOSTIC_CONTENT_LOGGING=false
CHALKTRACE_HOST=127.0.0.1
CHALKTRACE_PORT=7777
~~~

The application validates configuration at startup and explains missing credentials only when a live AI feature is invoked.

### 28.5 Commands

Target developer commands:

~~~text
uv sync --all-extras
uv run playwright install chromium
npm --prefix apps/web ci

uv run chalktrace demo
uv run chalktrace serve --reload
npm --prefix apps/web run dev

uv run pytest -q
uv run pytest tests/property -q
uv run mypy core
uv run ruff check .
npm --prefix apps/web test
npm --prefix apps/web run typecheck
npm --prefix apps/web run e2e

uv run chalktrace verify <candidate-id>
uv run chalktrace rebuild-index <course-folder>
uv run chalktrace doctor
uv run python scripts/release_check.py
~~~

The README MUST provide equivalent Windows PowerShell commands where shell syntax differs.

---

## 29. Implementation plan

This plan assumes a small team and a seven-day contest window. Each day ends with a runnable increment.

### Day 1 — Contracts and skeleton

Deliver:

- freeze product scope and sample lesson;
- create repository layout;
- define Pydantic and JSON schemas;
- implement settings, IDs, hashes, event envelope, and health endpoint;
- scaffold React routes and visual tokens;
- add CI for lint, type, and unit tests;
- record ADRs 0001–0004.

Acceptance:

- clean install;
- backend and frontend run;
- generated frontend types compile;
- schema fixtures round-trip;
- CI passes.

### Day 2 — Sample course and ingestion

Deliver:

- legally usable synthetic course materials;
- folder scanner and containment;
- PDF/Markdown/text extraction;
- source spans and manifest;
- ingestion review UI;
- deterministic prebuilt graph fixture.

Acceptance:

- sample extracts under target time;
- citations open correct page/line;
- malformed and traversal tests pass;
- database rebuilds from files.

### Day 3 — Pedagogy vertical slice

Deliver:

- concept graph domain;
- prerequisite validator;
- deterministic planner;
- hint FSM and answer guard;
- mastery gate and FSRS wrapper;
- learner state and DecisionTrace;
- course map and “Why this now?” UI.

Acceptance:

- property tests pass;
- no LLM/network imports in pedagogy;
- mapped distractor produces deterministic next item;
- mastery cannot be achieved from worked-step assistance.

### Day 4 — Artifact and trusted grader

Deliver:

- motion-sign ArtifactProgram v1;
- deterministic renderer;
- self-contained HTML;
- sandbox host and message protocol;
- trusted MCQ/numeric grader;
- artifact accessibility and responsive layout.

Acceptance:

- identical seed replays identically;
- no answer key in iframe;
- keyboard completion works;
- CSP blocks network and storage;
- artifact ready below two seconds.

### Day 5 — GPT-5.6 builder and verifier

Deliver:

- typed OpenAI Responses client;
- graph and LessonSpec prompts;
- ArtifactProgram builder;
- static checks;
- Playwright three-seed checks;
- blind solver orchestration;
- numeric and distractor audits;
- immutable reports and publication transaction;
- rejection gallery.

Acceptance:

- a seeded bad candidate is visibly rejected;
- a good candidate is accepted;
- no direct verified write path exists;
- solver disagreement fails;
- cost ledger records all calls.

### Day 6 — Integrated experience and offline

Deliver:

- job progress stream;
- full Learn session;
- trace timeline;
- review screen;
- offline pack and service worker;
- sample prebuilt outputs;
- error/loading/empty states;
- full E2E.

Acceptance:

- primary demo flow runs without manual database edits;
- cached review works with network blocked;
- stale content is excluded;
- no browser console errors.

### Day 7 — Audit, polish, and submission

Deliver:

- threat-model review;
- accessibility pass;
- clean-machine installation test;
- live GPT-5.6 trace capture;
- release report with measured metrics;
- README, architecture diagram, and Codex workflow;
- demo video and Devpost text;
- final feedback session ID.

Acceptance:

- release checklist passes twice from a clean checkout;
- video is below three minutes with clear audio;
- all claims match measured behavior;
- repository access and license are correct;
- live rules are rechecked before submission.

### 29.1 Scope fallback order

If behind schedule, cut in this order:

1. DOCX support;
2. live graph editing;
3. Luna routing;
4. custom HTML mode;
5. optional semantic self-explanation scoring;
6. live fresh-folder path in the recorded demo, while retaining a tested live rebuild command.

Never cut:

- verifier publication boundary;
- source citations;
- hint answer protection;
- deterministic adaptation;
- one polished interactive artifact;
- zero-setup sample demo;
- tests for the main claims.

---

## 30. Definition of done

### 30.1 Product

- [ ] A new judge can open the sample course without an API key.
- [ ] The sample course map is readable and cited.
- [ ] One lesson provides a genuinely interactive learning experience.
- [ ] A wrong distractor triggers misconception-specific adaptation.
- [ ] “Why this now?” clearly explains the decision.
- [ ] Accepted content exposes verification evidence.
- [ ] At least one rejected candidate is inspectable.
- [ ] Cached review completes with the network disabled.
- [ ] All critical states have coherent UI.
- [ ] Keyboard-only completion works.

### 30.2 Correctness and safety

- [ ] All generated published items have valid reports.
- [ ] No public route or database helper bypasses publication.
- [ ] Triple blind solving rejects any disagreement.
- [ ] Numeric items pass executable checks.
- [ ] Hint leak property tests pass.
- [ ] No answer key exists in learner iframe or public API.
- [ ] Generated artifacts have no network or storage.
- [ ] Source paths cannot escape the selected root.
- [ ] Prompt-injection fixtures cannot redirect model behavior.
- [ ] Offline manifests reject altered files.

### 30.3 Engineering

- [ ] Python and TypeScript strict checks pass.
- [ ] Unit, property, integration, and E2E suites pass.
- [ ] Pedagogy branch coverage meets target.
- [ ] OpenAPI frontend code generation is clean.
- [ ] SQLite rebuild produces equivalent projections.
- [ ] Jobs recover from simulated process interruption.
- [ ] Dependency and secret scans pass.
- [ ] Release metrics are recorded, not estimated.
- [ ] Clean install succeeds on a second machine or fresh VM.

### 30.4 Contest

- [ ] The current Devpost requirements are revalidated.
- [ ] Project is submitted to Education.
- [ ] Public video is shorter than three minutes.
- [ ] Video audio explains Codex and GPT-5.6 usage.
- [ ] Repository is accessible to judges.
- [ ] README contains setup, sample data, test path, and architecture.
- [ ] Codex decisions and acceleration are documented honestly.
- [ ] Feedback session ID is recorded.
- [ ] License and sample data rights are clear.
- [ ] Submission is completed before the deadline with a buffer.

---

## 31. Three-minute demo script

Target length: 2:35–2:50, leaving margin.

### 0:00–0:18 — Problem and promise

Visual: folder with syllabus, lecture notes, and past exam; then ChalkTrace home.

Narration:

> Students do not study generic physics. They study their instructor's materials and exam style. ChalkTrace compiles that folder into verified practice—and shows where every lesson came from, how it was checked, and why it appears now.

### 0:18–0:42 — Cited course map

Visual: open sample course, select velocity/acceleration node, open source reference.

Narration:

> GPT-5.6 Sol builds a compact prerequisite map from immutable source spans. Every objective links back to the exact PDF page or note line, and deterministic validation catches broken references and graph cycles.

### 0:42–1:10 — Build and reject

Visual: live or replayed authentic build trace; rejection gallery shows an ambiguous MCQ rejected due to solver disagreement.

Narration:

> Terra creates a typed interactive lesson program. It cannot publish itself. Static checks, three seeded browser runs, executable math, distractor analysis, and three blind GPT-5.6 solves all have to pass. Here, one solver found a second defensible answer, so the gate rejected the item and built a new version.

### 1:10–1:42 — Interactive learning

Visual: manipulate velocity and acceleration, predict, run simulation, choose mapped distractor.

Narration:

> This is not generated prose. The learner predicts, manipulates, and compares motion, graph, and sign representations. I chose the distractor that says negative acceleration always slows an object. ChalkTrace records that reasoning pattern—not just “wrong.”

### 1:42–2:05 — Protected help and adaptation

Visual: nudge then conceptual hint; show no answer; next item and “Why this now?”

Narration:

> A server-owned hint state machine protects productive struggle. The nudge and conceptual hint cannot reveal the answer. The next item is selected by pure deterministic pedagogy because it targets the observed misconception at a predicted 68 percent success level.

### 2:05–2:24 — Trust trace and offline

Visual: source-to-decision timeline, disable network, complete cached review.

Narration:

> The trust trace connects source, model and prompt versions, verification evidence, my attempt, and the scheduling rule. Verified lessons, grading, hints, and FSRS review stay usable offline; new generation waits for a connection.

### 2:24–2:48 — Codex and close

Visual: repository, tests, AGENTS, skills, architecture decision, CI.

Narration:

> Codex helped design and implement the typed contracts, adversarial verifier fixtures, property tests, security review, and accessible interface. GPT-5.6 powers planning, building, and independent checking. ChalkTrace makes AI tutoring trustworthy from source to next step.

Do not spend video time on installation, long spinners, or a generic feature list. Every shot should prove a judging claim.

---

## 32. Submission package

### 32.1 README outline

1. one-sentence promise and hero GIF;
2. problem and target user;
3. three differentiators;
4. architecture diagram;
5. zero-setup judge path;
6. live GPT-5.6 setup;
7. verification design;
8. deterministic pedagogy;
9. offline boundary;
10. Codex workflow and key decisions;
11. tests and measured results;
12. privacy and security;
13. limitations;
14. license and acknowledgments.

### 32.2 Judge mode

Judge mode MUST:

- start with one command;
- require no account;
- include prebuilt, hash-validated outputs;
- provide optional live rebuild with an API key;
- include a short guided path;
- never fake model calls;
- mark recorded/replayed evidence clearly;
- show the exact command to run tests;
- work on localhost without a desktop installer.

### 32.3 Project description

Recommended structure:

- hook: course materials become verified practice;
- concrete user;
- problem with generic AI tutoring;
- product loop;
- technical innovation;
- GPT-5.6 roles;
- Codex development role;
- impact and honest boundary;
- link to repository and demo.

### 32.4 Required artifacts

- demo video;
- repository;
- README;
- license;
- sample data rights statement;
- architecture and threat model;
- test report;
- eval report;
- model/cost trace from demo;
- Codex session ID;
- Devpost description and screenshots.

---

## 33. Risks and mitigations

| Risk | Probability | Impact | Mitigation |
|---|---:|---:|---|
| Generated question is wrong | medium | critical | fail-closed verifier, blind disagreement rejection, executable checks |
| Source extraction loses context | medium | high | semantic spans, preview, citations, limited supported formats |
| Build latency hurts demo | high | medium | authentic prebuilt trace, async progress, optional live rebuild |
| Verification cost grows | medium | medium | constrained program, context selection, budgets, candidate cap |
| Artifact escape | low | critical | DSL default, CSP, sandbox, static/dynamic security tests |
| Answer leaks through hints | medium | critical | server FSM, item-aware guard, property/adversarial tests |
| “Offline” claim is misleading | medium | high | precise capability matrix and network-blocked E2E |
| Product feels like a dashboard | medium | high | focus demo on learning interaction and visible adaptation |
| Graph is too large/noisy | medium | medium | 8–15 concept sample cap, graph validator, user corrections |
| Model API unavailable | medium | high | prebuilt judge mode, durable jobs, clear retry |
| Name conflict | low | medium | working-title status and prelaunch trademark/domain review |
| Efficacy overclaim | medium | high | operational metrics, clear limitations, future study plan |
| Time-box scope explosion | high | high | one artifact type, fallback order, non-negotiable core list |

---

## 34. Post-contest roadmap

### Phase 1 — Robust beta

- DOCX and presentation text extraction;
- selective OCR with confidence review;
- richer graph editing;
- multiple constrained artifact programs;
- encrypted local credential storage;
- import/export across devices;
- broader course eval suite;
- educator approval workflow.

### Phase 2 — Evidence-based personalization

- calibrated knowledge tracing validated against heuristic baseline;
- misconception decay and transfer modeling;
- richer interleaving;
- experiment framework with consent;
- teacher-facing aggregate views with privacy protections;
- accessibility certification work.

### Phase 3 — Local generative lane

- optional local model for explanations and rephrasing;
- hardware capability benchmark and model selection;
- strict answer-leak contract;
- measured memory, latency, and quality gates;
- fallback to deterministic content when local generation fails.

The project MUST not claim local generative tutoring until this lane is implemented and benchmarked on declared hardware.

### Phase 4 — Institutional readiness

- multi-user identity and access;
- FERPA/GDPR/child-safety review as applicable;
- managed deployment;
- audit retention policies;
- LMS interoperability;
- curriculum-owner review and publication controls;
- formal learning efficacy studies.

---

## 35. Architecture decisions

### ADR-001: Local-first web application

**Decision:** Serve a browser UI from a local FastAPI process.  
**Reason:** Easiest judge path, transparent local storage, cross-platform, optional offline cache.  
**Consequence:** Folder access is mediated by the local backend, and a desktop shell is deferred.

### ADR-002: Constrained artifact program by default

**Decision:** GPT-5.6 emits a typed program rendered by trusted code.  
**Reason:** Preserves generative tailoring while greatly reducing security and reliability risk.  
**Consequence:** Fewer artifact types initially; each can be excellent and deeply verified.

### ADR-003: Separate fail-closed verifier

**Decision:** Builders cannot publish and verifiers never repair.  
**Reason:** Separation prevents self-certification and makes rejection meaningful.  
**Consequence:** More calls and latency, handled asynchronously and exposed in the product.

### ADR-004: Append-only folder truth with derived SQLite

**Decision:** Versioned files and events are durable; SQLite is rebuilt.  
**Reason:** Portability, inspectability, recovery, and offline ownership.  
**Consequence:** Requires careful schema versioning and projection rebuild tests.

### ADR-005: Deterministic authoritative pedagogy

**Decision:** LLM output cannot directly choose mastery, hint state, or schedule.  
**Reason:** Core learning decisions must be testable, replayable, and answer-safe.  
**Consequence:** AI can propose explanations and content, while rules own progression.

### ADR-006: Any blind-solver disagreement rejects

**Decision:** A 2–1 majority is not enough.  
**Reason:** Educational ambiguity is itself a defect; accepting a controversial item damages trust.  
**Consequence:** Higher false-rejection rate, mitigated through rebuild and constrained item design.

### ADR-007: One rich artifact for MVP

**Decision:** Ship a polished parameterized concept explorer rather than many shallow generators.  
**Reason:** Demonstrates interaction, verification, misconception diagnosis, and transfer within the contest window.  
**Consequence:** Narrow sample subject coverage is stated honestly.

---

## 36. Open decisions

Resolve before implementation reaches the named milestone:

| ID | Decision | Deadline | Default |
|---|---|---|---|
| O-01 | Final sample subject and licensing | Day 1 | synthetic introductory mechanics |
| O-02 | SQLAlchemy versus focused sqlite3 layer | Day 1 | SQLAlchemy 2 if migrations are needed |
| O-03 | SSE versus WebSocket | Day 2 | SSE |
| O-04 | Exact FSRS maintained library/version | Day 2 | current compatible maintained package |
| O-05 | Whether DOCX ships | Day 2 | no |
| O-06 | Live demo call versus authentic replay | Day 6 | replay main flow, optional live rebuild |
| O-07 | Final cost ceilings | Day 6 | set from measured traces |
| O-08 | Product identity clearance | post-contest/prelaunch | ChalkTrace remains working title |

No unresolved decision may weaken an invariant by default.

---

## 37. Glossary

**ArtifactProgram:** Typed declarative input rendered into an interactive artifact by trusted code.

**Blind solver:** Independent model call that solves an item without the candidate answer key or prior solver outputs.

**Brain-only attempt:** Attempt completed without help inside ChalkTrace; not a claim about external behavior.

**Candidate:** Generated but unpublished LessonSpec, item, program, or artifact.

**Content address:** Immutable reference derived from file content hash.

**DecisionTrace:** Structured evidence explaining an authoritative pedagogical choice.

**Fail-closed:** A missing, failed, timed-out, or indeterminate check results in rejection.

**FSRS-6:** A modern spaced-repetition scheduler that predicts memory stability and schedules reviews.

**Hint ladder:** Ordered finite-state help sequence from nudge to full answer and reflection.

**LessonSpec:** Versioned contract describing objectives, sources, misconceptions, artifact, items, hints, and completion.

**Misconception:** A specific reasoning pattern associated with an incorrect response; evidence about work, not a label for a person.

**Published:** Available to learners after verification; equivalent to accepted for the exact candidate hash.

**Source span:** Immutable, addressable excerpt with page/line provenance.

**Trust trace:** Learner-facing projection from source through verification, attempt, and next decision.

**Verified:** All required verifier stages passed for the exact candidate and policy versions.

**ZPD:** Zone of proximal development; here operationalized as target predicted correctness between 0.60 and 0.80 for practice.

---

## 38. External references

These links are implementation references, not substitutes for repository tests or frozen contracts. Review them again before release because APIs, models, pricing, and contest rules can change.

### Contest

- OpenAI Build Week overview and requirements: https://openai.devpost.com/
- Official rules: https://openai.devpost.com/rules

### OpenAI

- Current model catalog and GPT-5.6 IDs: https://developers.openai.com/api/docs/models
- Structured outputs: https://developers.openai.com/api/docs/guides/structured-outputs
- Prompt caching: https://developers.openai.com/api/docs/guides/prompt-caching
- Reasoning models: https://developers.openai.com/api/docs/guides/reasoning
- Text generation and Responses API guidance: https://developers.openai.com/api/docs/guides/text

### Product and learning context

- ChatGPT Study Mode capabilities and limitations: https://help.openai.com/en/articles/11780217-using-study-mode-in-chatgpt
- Khan Academy discussion of mastery-aware AI tutoring experiments: https://blog.khanacademy.org/how-khan-academy-is-building-a-better-ai-tutor-our-most-recent-learnings/

### Engineering and pedagogy

- Pydantic: https://docs.pydantic.dev/
- FastAPI: https://fastapi.tiangolo.com/
- Playwright: https://playwright.dev/
- Hypothesis: https://hypothesis.readthedocs.io/
- SymPy: https://docs.sympy.org/
- FSRS reference implementation and literature should be pinned in the dependency ADR selected for the build.

---

## 39. Final build rule

The project wins credibility by making its hardest promise visible:

> GPT-5.6 can create ambitious, course-specific learning experiences, but ChalkTrace never asks the learner to trust generation alone.

If a feature cannot show its source, validation, state transition, and failure behavior, it is not ready for the contest build.
