"""Download EdNet KT1 (optional — M1 pretraining at scale, ~95M interactions).

Output: datasets/data/ednet/KT1/u*.csv  (784,309 per-user files, ~5 GB extracted)

OPTIONAL. M1 already clears its AUC gate on ASSISTments alone; EdNet only adds scale.
It also needs an adapter before it is useful: KT1 rows are
(timestamp, solving_id, question_id, user_answer, elapsed_time) with NO correctness
column — you must join question_id against the EdNet *contents* table to score answers,
and there is no per-skill `skill_id`. Budget that work before pulling 5 GB.

This helper uses a third-party Kaggle mirror whose metadata reports an unknown license. The
canonical repository states CC BY-NC 4.0 for research. Verify exact-file provenance and whether the
planned use is noncommercial before model or contest use: https://github.com/riiid/ednet

    pip install kaggle          # + ~/.kaggle/kaggle.json from https://www.kaggle.com/settings
    python datasets/download_ednet.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

OUT_DIR = Path(__file__).parent / "data" / "ednet"
KAGGLE_DATASET = "mohanbaluv/ednet-kt1"


def main() -> int:
    print("[rights gate] mirror license is unknown; canonical EdNet is CC BY-NC 4.0 research")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    kt1 = OUT_DIR / "KT1"
    if kt1.exists() and any(kt1.iterdir()):
        print(f"already present: {kt1}")
        return 0

    print(f"downloading {KAGGLE_DATASET} (~1.1 GB zipped, ~5 GB extracted)...")
    rc = subprocess.call([sys.executable, "-m", "kaggle", "datasets", "download",
                          "-d", KAGGLE_DATASET, "-p", str(OUT_DIR), "--unzip"])
    if rc != 0:
        rc = subprocess.call(["kaggle", "datasets", "download", "-d", KAGGLE_DATASET,
                              "-p", str(OUT_DIR), "--unzip"])
    if rc != 0:
        print("\nKaggle download failed. Configure ~/.kaggle/kaggle.json, or grab KT1 from")
        print("  https://www.kaggle.com/datasets/mohanbaluv/ednet-kt1")
        print(f"and extract it to {kt1}")
        return 1

    n = sum(1 for _ in kt1.glob("*.csv")) if kt1.exists() else 0
    print(f"[ok] {kt1} ({n} per-user CSVs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
