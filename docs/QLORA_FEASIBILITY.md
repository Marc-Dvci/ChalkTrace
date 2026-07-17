# Gemma QLoRA feasibility and decision record

Decision date: 2026-07-14  
Decision: **Do not train an adapter for this submission yet.**  
Training launched during this audit: **No.**

## Bottom line

A small text-only QLoRA run is technically feasible on the installed RTX 4070, but it is not yet a
good contest decision. The current blockers are experimental validity and data rights, not the
absence of a training command. The added ASSISTments and EdNet data are interaction logs suited to
knowledge tracing, not instruction tuning. Eedi is structurally relevant to misconception
classification, but the downloaded mirror reports an unknown license and contains labels rather
than teacher-quality hint/feedback targets.

QLoRA is a sound memory-reduction method: it backpropagates through a frozen 4-bit quantized base
into low-rank adapters ([QLoRA paper](https://papers.neurips.cc/paper_files/paper/2023/file/1feb87871436031bdc0f2beaa62a049b-Paper-Conference.pdf)).
Google's Gemma tuning guide likewise presents parameter-efficient tuning as the practical route
rather than full-weight training
([Gemma fine-tuning guide](https://ai.google.dev/gemma/docs/tune?hl=en)); the adapter mechanism is
documented by [Hugging Face PEFT](https://huggingface.co/docs/peft/index). Those facts establish
technical feasibility, not expected educational benefit.

## Hardware and prior-run evidence

| Observation | Measured value | Consequence |
|---|---:|---|
| Physical GPU memory | 12,282 MiB / 11.994 GiB | Tight but proven capable of a constrained 4-bit adapter run. |
| Supplied BF16 GGUF | 15,053,095,360 bytes / 14.02 GiB | Larger than physical VRAM and an inference/export file, not the checkpoint to train. |
| Current IQ4_XS inference process state | 9,326 MiB total GPU use; 2,687 MiB free after qualification | Training cannot coexist with the loaded server; this is whole-GPU usage, not model-only memory. |
| Prior E4B run | 1,193 steps, 1 epoch, 54,550 s / 15.15 h | A full repeat is possible but expensive inside the contest window. |
| Prior throughput | 0.022 steps/s; 45.73 s/step average | Even a modest experiment needs careful staging. |
| Prior configuration | 4-bit base, rank 8 / alpha 8, attention-only LoRA, length 1,024, batch 1, accumulation 4 | This is the locally proven memory envelope. |
| Prior framework memory log | ~11.02 GB active; 27.25 GB peak reserved | The latter reflects Windows/shared virtual reservation and is not physical VRAM. Paging explains unstable late-step speed. |
| Prior objective | train loss 0.5166; most recent logged loss 0.08877 | Training loss alone says nothing about ChalkTrace quality or generalization. |

The correct starting point would be the Hugging Face/Unsloth base checkpoint loaded in 4-bit, not
`gemma-4-E4B-it-BF16.gguf`. The GGUF can remain an inference baseline or receive a separately
converted adapter after training.

## Dataset-to-task fit

### ASSISTments

The 525,534 rows contain correctness, attempts, hints, skills, and learner identifiers. They can
support a learner-level held-out knowledge-tracing benchmark. They do not contain the desired
input/output text pairs for grounded tutoring. Turning event rows into prose would manufacture a
target rather than reveal one.

### EdNet KT1

The 784,309 per-user files provide scale and chronology, but this local copy has no contents table.
Without correct answers and content/skill metadata it cannot even provide a correctness target.
It is unnecessary until an ASSISTments baseline is beaten. The canonical license is noncommercial
research; the Kaggle mirror's license is unknown.

### Eedi

Eedi is the only plausible Gemma source: 12,473 questions, 19,799 labeled wrong options, and 4,791
misconception labels. It could train or evaluate question+distractor → misconception retrieval.
However:

- only 52.91% of wrong options have labels;
- it provides misconception names, not validated Socratic questions or progressive hints;
- a random row split would leak closely related constructs and overstate generalization;
- fine-tuning a generative 4B model is less direct than first testing a retrieval/classification
  baseline;
- the mirror metadata says `Unknown` license, so training for a prize submission is blocked.

## Why the current base is not yet a fine-tuning argument

The 15-case local smoke suite produced 80.0% accuracy, but its Wilson 95% interval is 54.8–93.0%.
Four of five supported cases, three of five contradicted cases, and all five required abstention
cases were correct. The other three cases were over-conservatively labeled `abstain`. A
misconception adapter might improve that error
family, but it could also degrade trust-boundary abstention or physics behavior. There is no locked
Eedi-domain base-versus-adapter result yet.

At an assumed 80% rate, about 246 independent cases are needed merely to estimate one accuracy to a
±5-point 95% margin by the normal approximation. Detecting an adapter improvement requires a paired
power analysis based on the expected discordant-pair rate, not this shortcut.

## Experiment that would justify training later

1. **Resolve rights first.** Obtain the exact dataset from an authoritative source, record its
   terms and checksum, establish that prize-contest/model use is allowed, and do not publish raw
   learner/question records.
2. **Freeze evaluation before formatting training data.** Deduplicate by normalized question and
   group splits by construct (and subject where feasible). Never select checkpoints on the final
   test set.
3. **Establish baselines.** Compare lexical/BM25 misconception retrieval, a maintained encoder or
   reranker selected by a small task tournament, and the current IQ4_XS Gemma prompt. A generative
   adapter earns its cost only if it beats these.
4. **Use a bounded target.** Predict a misconception ID/name and calibrated abstention. Do not train
   hidden chain-of-thought. Do not fabricate “teacher rationale” labels and call them ground truth.
5. **Run a 50-step feasibility pilot.** Use the locally proven envelope: 4-bit HF base, text-only,
   rank 8, attention-only LoRA, sequence length at most 1,024, batch 1, accumulation 4, gradient
   checkpointing, deterministic seed, and checkpointed metrics. Abort on paging, non-finite loss,
   or schema regression.
6. **Evaluate paired predictions.** Report accuracy/macro-F1 by subject and construct, abstention
   precision/recall, Brier score/ECE, schema validity, latency, public-trace leakage, and a paired
   bootstrap interval or McNemar test for the delta.
7. **Predeclare a release gate.** Require ≥99% schema validity, no answer/reasoning leakage, no
   safety-category regression, and a positive lower confidence bound for the primary task delta.
   Retain the base-model and deterministic fallback regardless.

Until those gates exist, fine-tuning adds a dramatic demo phrase but weakens the scientific story.
The stronger submission is the one already implemented: exact artifact identity, fail-closed local
routing, a measured provisional benchmark, and an honest experiment plan.
