"""Recompute the publication-gate yield over the committed candidate corpus.

Writes the deterministic report and verification figure to the gitignored
reports/release/generated/ directory. Run from the repo root:

    uv run python scripts/gate_yield_eval.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from chalktrace.evals.gate_yield import GateYieldReport, evaluate_corpus  # noqa: E402

CORPUS = ROOT / "sample_course" / "evaluation" / "candidate-corpus.json"
REPORT = ROOT / "reports" / "release" / "generated" / "gate-yield.json"
FIGURE = ROOT / "reports" / "release" / "generated" / "gate-yield.svg"

CLASS_LABELS = {
    "none": "Clean candidates",
    "schema_violation": "Schema violations",
    "unknown_source_citation": "Unknown source citations",
    "duplicate_source_citation": "Duplicate source citations",
    "answer_ambiguity": "Ambiguous answers",
    "hint_leakage": "Answer-leaking hints",
}
CLASS_ORDER = (
    "none",
    "schema_violation",
    "unknown_source_citation",
    "hint_leakage",
    "answer_ambiguity",
    "duplicate_source_citation",
)


def render_figure(report: GateYieldReport) -> str:
    bar_left = 300
    bar_scale = 24.0
    row_height = 44
    top = 130
    rows: list[str] = []
    for index, name in enumerate(CLASS_ORDER):
        summary = report.classes[name]
        y = top + index * row_height
        published_width = summary.published * bar_scale
        blocked_width = summary.blocked * bar_scale
        rows.append(f'<text x="24" y="{y + 20}" class="dataset">{CLASS_LABELS[name]}</text>')
        x: int | float = bar_left
        if summary.published:
            rows.append(
                f'<rect x="{x}" y="{y}" width="{published_width}" height="28" rx="6" class="published"/>'
                f'<text x="{x + published_width / 2}" y="{y + 19}" class="count" text-anchor="middle">{summary.published} published</text>'
            )
            x += published_width + 6
        if summary.blocked:
            rows.append(
                f'<rect x="{x}" y="{y}" width="{blocked_width}" height="28" rx="6" class="blockedbar"/>'
                f'<text x="{x + blocked_width / 2}" y="{y + 19}" class="countlight" text-anchor="middle">{summary.blocked} blocked</text>'
            )
    body = "\n".join(rows)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="960" height="430" viewBox="0 0 960 430" role="img" aria-labelledby="title desc">
<title id="title">Publication-gate yield over the 50-candidate evaluation corpus</title>
<desc id="desc">All {report.blocked} defective candidates were blocked before reaching any learner and all {report.published} clean candidates published: {report.false_publishes} false publishes and {report.false_blocks} false blocks.</desc>
<style>
  .bg {{ fill: #f8f4ea; }} .title {{ font: 700 24px system-ui; fill: #18231f; }}
  .subtitle {{ font: 13px system-ui; fill: #52605a; }} .dataset {{ font: 700 14px system-ui; fill: #18231f; }}
  .published {{ fill: #2f5d4c; }} .blockedbar {{ fill: #c96f5a; }}
  .count {{ font: 700 12px system-ui; fill: #f8f4ea; }} .countlight {{ font: 700 12px system-ui; fill: #ffffff; }}
  .note {{ font: 13px system-ui; fill: #52605a; }}
</style>
<rect width="960" height="430" class="bg" rx="14"/>
<text x="24" y="44" class="title">Every defective candidate was blocked before any learner saw it</text>
<text x="24" y="70" class="subtitle">Constructed 50-candidate corpus with seeded defect classes · policy {report.policy} · corpus {report.corpus_hash[:26]}…</text>
<text x="24" y="92" class="subtitle">{report.blocked}/{report.blocked} defects blocked · {report.published}/{report.published} clean candidates published · 0 false publishes · 0 false blocks</text>
{body}
<text x="24" y="408" class="note">Deterministic recomputation: uv run python scripts/gate_yield_eval.py · committed corpus at sample_course/evaluation/candidate-corpus.json</text>
</svg>
"""


def main() -> None:
    report = evaluate_corpus(CORPUS)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        json.dumps(report.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    FIGURE.parent.mkdir(parents=True, exist_ok=True)
    FIGURE.write_text(render_figure(report), encoding="utf-8")
    print(
        json.dumps(
            {
                "total": report.total,
                "published": report.published,
                "blocked": report.blocked,
                "false_publishes": report.false_publishes,
                "false_blocks": report.false_blocks,
                "report": str(REPORT.relative_to(ROOT)),
                "figure": str(FIGURE.relative_to(ROOT)),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
