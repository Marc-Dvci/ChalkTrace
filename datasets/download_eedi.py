"""Download Eedi misconception-labelled MCQs (M3 difficulty + the QLoRA hint mixture).

Output: datasets/data/eedi/train.csv                (12,473 questions)
        datasets/data/eedi/misconception_mapping.csv (2,587 misconception names)

train.csv columns: QuestionId, ConstructName, SubjectName, QuestionText,
AnswerA..DText, CorrectAnswer, MisconceptionA..DId. Each wrong option can carry a
labelled misconception — that label is the teaching signal the tutor fine-tune learns
from (see training/distill/format_eedi.py).

Source is an ungated Kaggle datamix mirror whose metadata reports an unknown license. The
competition endpoint itself
(`kaggle competitions download -c eedi-mining-misconceptions-in-mathematics`) returns
401 until you accept its rules in a browser. Similar filenames and schema do not prove
redistribution or model-training rights; obtain official data and record accepted terms first.

    pip install kaggle          # + ~/.kaggle/kaggle.json from https://www.kaggle.com/settings
    python datasets/download_eedi.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

DATA = Path(__file__).parent / "data" / "eedi"
KAGGLE_DATASET = "conjuring92/eedi-mcq-dataset"
EXPECTED = ["train.csv", "misconception_mapping.csv"]


def main() -> int:
    print("[rights gate] Eedi mirror license is unknown; do not train or submit until resolved")
    DATA.mkdir(parents=True, exist_ok=True)
    missing = [f for f in EXPECTED if not (DATA / f).exists()]
    if not missing:
        print("Eedi data present:")
        for f in EXPECTED:
            print(f"  {DATA / f} ({(DATA / f).stat().st_size / 1e6:.1f} MB)")
        return 0

    print(f"downloading {KAGGLE_DATASET} -> {DATA}")
    rc = subprocess.call([sys.executable, "-m", "kaggle", "datasets", "download",
                          "-d", KAGGLE_DATASET, "-p", str(DATA), "--unzip"])
    if rc != 0:
        rc = subprocess.call(["kaggle", "datasets", "download", "-d", KAGGLE_DATASET,
                              "-p", str(DATA), "--unzip"])

    missing = [f for f in EXPECTED if not (DATA / f).exists()]
    if rc != 0 or missing:
        print(f"\nKaggle download failed (missing {missing}). Options:")
        print(f"  A) https://www.kaggle.com/datasets/{KAGGLE_DATASET} -> unzip into {DATA}")
        print("  B) accept the rules at "
              "https://www.kaggle.com/competitions/eedi-mining-misconceptions-in-mathematics")
        print("     then: kaggle competitions download -c eedi-mining-misconceptions-in-mathematics")
        return 1

    for f in EXPECTED:
        print(f"[ok] {DATA / f} ({(DATA / f).stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
