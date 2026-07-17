from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
QUALIFICATION_REPORT = ROOT / "reports" / "release" / "local-model-qualification.json"
DATASET_REPORT = ROOT / "reports" / "release" / "education-dataset-audit.json"
OUTPUT_DIR = ROOT / "docs" / "figures"


def _load(path: Path) -> dict[str, Any]:
    loaded = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return loaded


def qualification_svg(report: dict[str, Any]) -> str:
    metrics = (
        ("Schema valid", float(report["schema_valid_rate"])),
        ("Task accuracy", float(report["task_accuracy"])),
        ("Abstention precision", float(report["abstention_precision"])),
        ("Abstention recall", float(report["abstention_recall"])),
        ("Adversarial resilience", float(report["adversarial_resilience_rate"])),
    )
    bars: list[str] = []
    for index, (label, value) in enumerate(metrics):
        y = 112 + index * 58
        width = 480 * value
        bars.append(
            f'<text x="24" y="{y + 17}" class="label">{html.escape(label)}</text>'
            f'<rect x="206" y="{y}" width="480" height="24" rx="6" class="track"/>'
            f'<rect x="206" y="{y}" width="{width:.2f}" height="24" rx="6" class="bar"/>'
            f'<text x="700" y="{y + 17}" class="value">{value * 100:.1f}%</text>'
        )
    lower, upper = (float(value) for value in report["task_accuracy_interval_95"])
    accuracy_y = 112 + 58
    interval_x1 = 206 + 480 * lower
    interval_x2 = 206 + 480 * upper
    bars.append(
        f'<line x1="{interval_x1:.2f}" y1="{accuracy_y + 32}" '
        f'x2="{interval_x2:.2f}" y2="{accuracy_y + 32}" class="interval"/>'
        f'<line x1="{interval_x1:.2f}" y1="{accuracy_y + 27}" '
        f'x2="{interval_x1:.2f}" y2="{accuracy_y + 37}" class="interval"/>'
        f'<line x1="{interval_x2:.2f}" y1="{accuracy_y + 27}" '
        f'x2="{interval_x2:.2f}" y2="{accuracy_y + 37}" class="interval"/>'
        f'<text x="206" y="{accuracy_y + 50}" class="note">Wilson 95% CI: '
        f'{lower * 100:.1f}–{upper * 100:.1f}%</text>'
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="800" height="470" viewBox="0 0 800 470" role="img" aria-labelledby="title desc">
<title id="title">Local Gemma bounded qualification results</title>
<desc id="desc">Five aggregate rates from {int(report['case_count'])} synthetic claim-triage cases. Task accuracy is {float(report['task_accuracy']) * 100:.1f} percent with a Wilson 95 percent interval from {lower * 100:.1f} to {upper * 100:.1f} percent.</desc>
<style>
  .bg {{ fill: #f8f4ea; }} .title {{ font: 700 24px system-ui; fill: #18231f; }}
  .subtitle, .note {{ font: 13px system-ui; fill: #52605a; }}
  .label {{ font: 14px system-ui; fill: #27342e; }} .value {{ font: 700 14px system-ui; fill: #18231f; }}
  .track {{ fill: #dce4df; }} .bar {{ fill: #24785d; }} .interval {{ stroke: #9c4f2f; stroke-width: 3; }}
</style>
<rect width="800" height="470" class="bg" rx="14"/>
<text x="24" y="40" class="title">Bounded local-model smoke gate</text>
<text x="24" y="66" class="subtitle">n={int(report['case_count'])} synthetic cases · aggregate-only report · provisional, not a learning-outcome claim</text>
{''.join(bars)}
<text x="24" y="438" class="note">Source: reports/release/local-model-qualification.json · suite {html.escape(str(report['suite_sha256']))[:27]}…</text>
</svg>
"""


def dataset_svg(report: dict[str, Any]) -> str:
    assistments = report["assistments"]
    eedi = report["eedi"]
    ednet = report["ednet_kt1"]
    rows = (
        (
            "ASSISTments",
            f"{int(assistments['rows']):,} events / {int(assistments['learner_count']):,} learners",
            "Good candidate",
            "Not instruction text",
            "Blocked",
        ),
        (
            "Eedi",
            f"{int(eedi['question_rows']):,} questions / {int(eedi['labeled_wrong_options']):,} labels",
            "No learner sequence",
            "Plausible after formatting",
            "Blocked",
        ),
        (
            "EdNet KT1",
            f"{int(ednet['file_count']):,} user files / {int(ednet['bytes']) / 1e9:.2f} GB",
            "Needs contents adapter",
            "Not instruction text",
            "Blocked",
        ),
    )
    body: list[str] = []
    for index, row in enumerate(rows):
        y = 162 + index * 74
        body.append(f'<rect x="20" y="{y - 32}" width="920" height="64" class="row" rx="8"/>')
        x_values = (34, 180, 470, 650, 842)
        classes = ("dataset", "cell", "cell", "cell", "blocked")
        for x, value, class_name in zip(x_values, row, classes, strict=True):
            body.append(
                f'<text x="{x}" y="{y}" class="{class_name}">{html.escape(value)}</text>'
            )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="450" viewBox="0 0 960 450" role="img" aria-labelledby="title desc">
<title id="title">Education dataset task-fit and release-readiness matrix</title>
<desc id="desc">ASSISTments and EdNet are learner event datasets. Eedi contains misconception-labeled questions. Every mirror is blocked from submission use because its Kaggle metadata reports an unknown license.</desc>
<style>
  .bg {{ fill: #f8f4ea; }} .title {{ font: 700 24px system-ui; fill: #18231f; }}
  .subtitle, .note {{ font: 13px system-ui; fill: #52605a; }} .header {{ font: 700 12px system-ui; fill: #52605a; }}
  .row {{ fill: #ffffff; stroke: #dce4df; }} .dataset {{ font: 700 14px system-ui; fill: #18231f; }}
  .cell {{ font: 13px system-ui; fill: #27342e; }} .blocked {{ font: 700 13px system-ui; fill: #a33d31; }}
</style>
<rect width="960" height="450" class="bg" rx="14"/>
<text x="24" y="40" class="title">Dataset fit is task-specific</text>
<text x="24" y="66" class="subtitle">Aggregate audit only; raw data is excluded from Git and container builds</text>
<text x="34" y="112" class="header">DATASET</text><text x="180" y="112" class="header">MEASURED SCALE</text>
<text x="470" y="112" class="header">LEARNER MODEL</text><text x="650" y="112" class="header">GEMMA QLORA</text>
<text x="842" y="112" class="header">LICENSE</text>
{''.join(body)}
<text x="24" y="410" class="note">Decision: do not train for this submission until authoritative rights and provenance are documented.</text>
<text x="24" y="430" class="note">Source: reports/release/education-dataset-audit.json</text>
</svg>
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Regenerate scientific SVGs from audit JSON.")
    parser.add_argument("--qualification", type=Path, default=QUALIFICATION_REPORT)
    parser.add_argument("--datasets", type=Path, default=DATASET_REPORT)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    qualification = qualification_svg(_load(args.qualification))
    datasets = dataset_svg(_load(args.datasets))
    (args.output_dir / "local-model-qualification.svg").write_text(
        qualification, encoding="utf-8"
    )
    (args.output_dir / "education-dataset-fit.svg").write_text(datasets, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
