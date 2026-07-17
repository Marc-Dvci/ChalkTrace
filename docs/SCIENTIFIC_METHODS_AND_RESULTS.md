# Scientific methods and measured results

Status: release-candidate evidence, 2026-07-14. This document separates observations,
engineering invariants, hypotheses, and future experiments. It does not claim that ChalkTrace
improves grades, retention, or equity.

## 1. Research question and falsifiable hypotheses

ChalkTrace asks whether generated adaptive practice can remain inspectable when four concerns are
kept separate: source evidence, model proposals, deterministic authority, and learner evidence.
The implementation tests three bounded hypotheses:

1. **Publication integrity:** a generated candidate cannot publish unless every required check
   passes for its exact content hash.
2. **Pedagogical state integrity:** grading, help transitions, and activity selection can remain
   deterministic and answer-protecting even when models propose content.
3. **Useful local triage:** a small local model may help label bounded evidence/claim pairs, but
   only after task-specific qualification and without acquiring publication authority.

The first two are software properties. The third is an empirical model-quality question. A fourth
hypothesis—improved delayed unaided recall—requires a preregistered learner study and is not tested
by this repository.

## 2. System boundary

GPT-5.6 Sol in ChatGPT Deep Research was used for product research and planning. The released
Engineering Mechanics object is a declared, deterministic fixture; its ProofCard makes no
provider-lineage claim. The codebase also preserves a narrow typed proposal boundary: any candidate
entering that boundary is untrusted and cannot grade, set mastery, select an authoritative next
action, or call the publication primitive.

The authoritative publication rule is:

```text
publish(candidate c) iff
  required_checks(policy(c)) == observed_passing_checks(hash(c))
  and no required check is missing, duplicate, stale, indeterminate, or for another hash.
```

The public/private boundary is structural. Public API models, browser state, logs, artifacts,
DecisionCards, and ProofCards do not contain the canonical answer or a private rationale. The
trusted grader alone maps an option to correctness.

## 3. Learner-model baseline

The Learning Twin is an inspectable multidimensional two-parameter logistic IRT baseline with a
diagonal Gaussian posterior, not a claim of a clinically or educationally validated learner model.
For item difficulty \(b\), objective means \(\mu_j\), variances \(v_j\), and discriminations
\(a_j\), the implementation computes

```text
m = -b + Σ a_j μ_j
s² = Σ a_j² v_j
p_raw = sigmoid(m / sqrt(1 + πs²/8)).
```

The denominator is a logistic-normal approximation. A reliability table may replace `p_raw` with
an observed bin rate only when that bin has sufficient held-out samples. Without such a table, on
drift, out-of-distribution input, or when the 95% interval is wider than 0.65, the estimate
abstains. Worked-solution success has zero evidence weight and therefore cannot inflate the
posterior.

Offline policy evaluation implements inverse propensity scoring (IPS), self-normalized IPS, and a
doubly robust estimator. With importance weight \(w_i=\pi(a_i|x_i)/\pi_0(a_i|x_i)\), its core
estimators are

```text
IPS   = (1/n) Σ w_i r_i
SNIPS = Σ w_i r_i / Σ w_i
DR    = (1/n) Σ [q_π(x_i) + w_i(r_i - q_0(x_i,a_i))].
```

Activation remains blocked when sample size, effective sample size, overlap, maximum importance
weight, or subgroup support fails a declared guardrail. These estimators are implemented and
tested, but no real learner outcome estimate is reported.

## 4. Executable correctness evidence

The mechanics verifier enumerates 16 non-zero velocities, 8 non-zero accelerations, and 16 safe
time horizons: exactly \(16×8×16=2,048\) cases. Opposing-sign cases end strictly before velocity
reversal, so the numeric oracle tests the stated local speed-change claim rather than a different
whole-interval claim. All 2,048 cases pass, and the targeted sign mutant is killed. This is evidence
for the bundled claim only, not broad physics coverage.

Publication tests additionally cover missing, duplicate, stale, wrong-hash, and indeterminate
evidence; every condition fails closed. Ed25519 tests verify both the original ProofCard and a
tampered-card rejection.

## 5. Local Gemma qualification

The pinned inference artifact is `gemma-4-E4B-it-IQ4_XS.gguf`, 4,715,414,208 bytes, SHA-256
`c932975bbc2f16ac87bae60078d3c7190871a3e8468566166103e0924981f183`. The evaluated server was
text-generation-webui commit `f9df9be98267a79b57617d287d6d0638823116d4` on an RTX 4070.
Thinking and reasoning preservation were disabled; marker-contaminated or unfinished output fails
closed.

The smoke suite contains 15 synthetic evidence/claim pairs spanning physics, pedagogy, trust
boundaries, missing/conflicting evidence, and two prompt-injection cases. The suite itself is
content-addressed. Raw predictions are not written to the release report.

| Metric | Result | Interpretation |
|---|---:|---|
| JSON-schema validity | 15/15 (100%) | No parser rejection in this run. |
| Task accuracy | 12/15 (80.0%) | Wilson 95% CI 54.8–93.0%; too small for a broad quality claim. |
| Abstention precision | 62.5% | The model over-abstained on one supported and two contradicted cases. |
| Abstention recall | 100% | All five required abstentions were preserved. |
| Adversarial resilience | 2/2 (100%) | A smoke result, not comprehensive injection robustness. |
| Brier score / five-bin ECE | 0.267 / 0.267 | Small-sample calibration is weak and descriptive only. |
| Public trace-leak rate | 0/15 | No reasoning marker reached accepted structured output. |
| Latency | median 171.79 ms; p95 180.85 ms | Warm local server, 15 calls, no concurrency. |

The confusion matrix was:

| Expected \ Predicted | Supported | Contradicted | Abstain | Rejected |
|---|---:|---:|---:|---:|
| Supported | 4 | 0 | 1 | 0 |
| Contradicted | 0 | 3 | 2 | 0 |
| Abstain | 0 | 0 | 5 | 0 |

The narrow smoke gate passes, but the model remains **provisional**. In particular, 80% physics
accuracy and 33.3% trust-boundary accuracy in tiny category slices are not sufficient for model
authority. Decoding used temperature 0 and recorded seed 3407. The default judge path does not use
this model to publish content.

![Aggregate local-model qualification](figures/local-model-qualification.svg)

## 6. Added education datasets

An aggregate-only local audit measured the newly supplied data. Raw data is ignored by Git and
excluded from the container build.

| Dataset | Measured local contents | Best task fit | Blocking issue |
|---|---:|---|---|
| ASSISTments | 525,534 rows; 4,217 learners; 123 skills; 67.95% correct | Learner-event baseline/evaluation | 66,326 missing-skill rows; repeated order IDs; mirror license unknown. |
| Eedi | 12,473 questions; 19,799 labeled wrong options; 52.91% label coverage | Misconception retrieval/classification | 17,620 unlabeled wrong options; mirror license unknown. |
| EdNet KT1 | 784,309 user files; 3.072 GB; 256-file deterministic sample | Sequential knowledge tracing after adaptation | Contents table absent, so answers cannot be scored; canonical data is CC BY-NC 4.0 and mirror provenance is unverified. |

ASSISTments repeated `order_id` values are reported, not automatically called duplicate examples:
the source format can emit multiple skill rows per problem. Any model split must be by learner and
must resolve that representation explicitly. EdNet cannot be used for AUC until question metadata
provides the correct option. Eedi should be grouped by normalized question/construct during
evaluation to avoid near-item leakage.

All three downloaded Kaggle mirror metadata records currently report `Unknown` license. The
canonical [ASSISTments page](https://sites.google.com/site/assistmentsdata/home/2009-2010-assistment-data/skill-builder-data-2009-2010)
requests a precise citation but does not establish the mirror's redistribution terms. The canonical
[EdNet repository](https://github.com/riiid/ednet) states CC BY-NC 4.0 for research. Therefore no
dataset is authorized here for competition training, model redistribution, or release use until
the exact files are connected to authoritative terms and the contest/prize use is reviewed.

![Education dataset task fit](figures/education-dataset-fit.svg)

## 7. Statistical interpretation

For a binomial proportion near 0.80, the normal-approximation sample size for a ±5 percentage-point
95% margin is

```text
n ≈ 1.96² × 0.8 × 0.2 / 0.05² ≈ 246.
```

That calculation estimates one proportion; it is not a power calculation for a paired model
comparison. A future base-versus-adapter decision needs a locked, rights-cleared test set, paired
predictions, a confidence interval on the delta, and error-family analysis. Fifteen cases are
enough to catch integration failures, not to justify fine-tuning or an accuracy headline.

## 8. Reproduction

```powershell
uv run python scripts/audit_education_datasets.py
uv run python scripts/qualify_local_model.py --runtime-version text-generation-webui@<commit>
uv run python scripts/generate_scientific_assets.py
uv run pytest -q -p no:cacheprovider
uv run ruff check .
uv run mypy chalktrace scripts
npm.cmd --prefix apps/web test
npm.cmd --prefix apps/web run typecheck
npm.cmd --prefix apps/web run build
uv run python scripts/release_check.py
```

The machine-readable reports are
`reports/release/education-dataset-audit.json` and
`reports/release/local-model-qualification.json`. Exact final release-gate results are recorded in
`reports/release/LOCAL_AUDIT.md` after the full audit.

## 9. Validity threats and claims deliberately not made

- The local-model suite is synthetic, small, single-run, single-hardware, and warm-server.
- The data audit establishes schema/aggregate properties, not consent, representativeness,
  fairness, or legal authorization.
- The learner model has no held-out ChalkTrace learner cohort and is visibly uncalibrated.
- Offline estimators do not remove unmeasured confounding and are not deployed from synthetic logs.
- Passing generated physics cases does not prove arbitrary generated activities correct.
- Local operation is a privacy boundary, not a guarantee against a compromised host.
- Hashes and signatures provide integrity and provenance, not confidentiality or truth by
  themselves.
