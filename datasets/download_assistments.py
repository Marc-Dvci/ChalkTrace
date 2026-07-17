"""Download ASSISTments 2009-2010 skill-builder data (M1/M2 pretraining).

Output: datasets/data/assistments/ASSISTments_skill_builder_data.csv
  ~82 MB, 401k attempts, with the columns M1 actually needs:
  order_id, user_id, skill_id, correct, ms_first_response, hint_count.

This helper uses a third-party Kaggle mirror whose metadata reports an unknown license.
Downloading it does not authorize training, redistribution, or prize-contest use. Prefer the
canonical corrected file and record authoritative terms and a checksum before model use:
https://sites.google.com/site/assistmentsdata/home/2009-2010-assistment-data/skill-builder-data-2009-2010

Kaggle needs one-time auth: create an API token at https://www.kaggle.com/settings
and save it to ~/.kaggle/kaggle.json  (chmod 600).

    pip install kaggle
    python datasets/download_assistments.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

OUT_DIR = Path(__file__).parent / "data" / "assistments"
KAGGLE_DATASET = "kanishkjain03/assistments-skill"
REQUIRED_COLS = {"user_id", "correct", "skill_id", "order_id"}


def existing_csv() -> Path | None:
    return next(iter(sorted(OUT_DIR.glob("*.csv"))), None)


def verify(path: Path) -> bool:
    # utf-8-sig: the Kaggle dump ships with a BOM on the header row.
    header = path.open(encoding="utf-8-sig", errors="replace").readline().lower()
    missing = [c for c in REQUIRED_COLS if c not in header]
    if missing:
        print(f"  [warn] header is missing expected columns {missing}")
        return False
    return True


def main() -> int:
    print("[rights gate] Kaggle mirror license is unknown; research audit only until resolved")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    found = existing_csv()
    if found:
        print(f"already present: {found} ({found.stat().st_size / 1e6:.1f} MB)")
        return 0 if verify(found) else 1

    print(f"downloading {KAGGLE_DATASET} -> {OUT_DIR}")
    rc = subprocess.call([sys.executable, "-m", "kaggle", "datasets", "download",
                          "-d", KAGGLE_DATASET, "-p", str(OUT_DIR), "--unzip"])
    if rc != 0:
        # `python -m kaggle` fails on some installs; the console script is the fallback.
        rc = subprocess.call(["kaggle", "datasets", "download", "-d", KAGGLE_DATASET,
                              "-p", str(OUT_DIR), "--unzip"])

    found = existing_csv()
    if rc != 0 or not found:
        print("\nKaggle download failed. Either configure ~/.kaggle/kaggle.json, or fetch")
        print("the 2009-2010 skill-builder CSV by hand and drop it in:")
        print(f"  {OUT_DIR}")
        print("  https://www.kaggle.com/datasets/kanishkjain03/assistments-skill")
        print("  (any CSV with order_id/user_id/skill_id/correct/ms_first_response/hint_count works)")
        return 1

    print(f"[ok] {found} ({found.stat().st_size / 1e6:.1f} MB)")
    return 0 if verify(found) else 1


if __name__ == "__main__":
    sys.exit(main())
