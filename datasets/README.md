# Datasets (local research inputs; raw data is never committed)

**Release gate:** the three configured Kaggle mirrors currently report `Unknown` license in
Kaggle's dataset metadata. Their presence does not authorize fine-tuning, model distribution, or
prize-contest use. Raw files are excluded from Git and Docker. Resolve authoritative provenance and
terms before training; see `docs/QLORA_FEASIBILITY.md`.

The helpers require Kaggle authentication: create an API token at
<https://www.kaggle.com/settings> and save it to `~/.kaggle/kaggle.json`.

```bash
pip install kaggle
python datasets/download_assistments.py
python datasets/download_eedi.py
python datasets/download_ednet.py
```

| Dataset | Best research fit | Measured local size | Status |
|---|---|---:|---|
| **ASSISTments 2009-10 skill builder** | Learner-model evaluation | 82.7 MB / 525,534 rows | rights-blocked |
| **Eedi 2024 misconception datamix** | Misconception retrieval/classification | 3.94 MB / 12,473 questions | rights-blocked |
| **EdNet KT1** | Knowledge tracing after contents join | 3.07 GB / 784,309 users | rights-blocked |

## Provenance caveats

- **ASSISTments:** the canonical page is reachable and requests a precise citation, but the
  configured third-party mirror does not state a license. Prefer the canonical corrected file and
  record its terms and checksum.
- **EdNet:** the canonical repository states CC BY-NC 4.0 for research. The configured Kaggle
  mirror does not state a license, and contest/prize use may not be noncommercial.
- **Eedi:** the official competition requires accepting its rules. The configured ungated datamix
  mirror reports an unknown license; schema similarity is not proof of redistribution or
  model-training rights.

## Data-quality caveats

- Read the ASSISTments CSV with `utf-8-sig`; it has a BOM. Its 178,674 repeated `order_id` values
  are not automatically duplicate examples because a problem can appear on multiple skill rows.
  Resolve that representation and split by `user_id` before learner-model evaluation.
- EdNet KT1 rows are `(timestamp, solving_id, question_id, user_answer, elapsed_time)`. This local
  copy has no correctness column, skill ID, or contents table. Answers cannot be scored yet.
- Eedi has 19,799 labeled and 17,620 unlabeled wrong options (52.91% label coverage). A
  misconception name is a classification target, not a validated hint or teacher rationale.

Regenerate the aggregate-only evidence report with:

```powershell
uv run python scripts/audit_education_datasets.py
```
