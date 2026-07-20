from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from chalktrace.contracts.models import CheckStatus
from chalktrace.domain import run_motion_sign_properties
from chalktrace.evals.gate_yield import evaluate_corpus
from chalktrace.ingest import extract_course_upload, upload_to_source_spans
from chalktrace.mcp import build_mcp_server
from chalktrace.pedagogy import DOCUMENTED_MISCONCEPTIONS, documented_misconception
from chalktrace.product import (
    build_candidate,
    course_checks,
    publishable_decision,
    template_lesson,
)
from chalktrace.sample import (
    LESSONS,
    PRIVATE_GRADER,
    assert_public_payload_has_no_key,
    demo_fixture_hash,
    lesson_candidate,
    lesson_checks,
    lesson_proof_card,
    sample_demo_payload,
    sample_trusted_release_keys,
)
from chalktrace.verification.proof import verify_proof_bundle

ROOT = Path(__file__).resolve().parent.parent

REQUIRED = (
    "README.md",
    "LICENSE",
    "SECURITY.md",
    "docs/PRODUCT_ENGINEERING_SPEC.md",
    "docs/PRODUCT_AUDIT.md",
    "sample_course/expected/proof-card.json",
    "sample_course/expected/proof-cards.json",
    "sample_course/expected/trusted-release-keys.json",
    "sample_course/evaluation/candidate-corpus.json",
    "apps/web/dist/index.html",
    "Dockerfile",
    "docker-compose.yml",
    "requirements.lock",
    "uv.lock",
    "apps/web/package-lock.json",
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit the local ChalkTrace product tree.")
    parser.parse_args()
    failures: list[str] = []
    for relative in REQUIRED:
        if not (ROOT / relative).is_file():
            failures.append(f"missing required file: {relative}")

    payload = sample_demo_payload()
    if payload.release_hash != demo_fixture_hash(payload):
        failures.append("sample fixture hash does not match its current public projection")
    try:
        assert_public_payload_has_no_key(payload)
    except RuntimeError as exc:
        failures.append(str(exc))

    trusted_keys = sample_trusted_release_keys()
    released_hashes: set[str] = set()
    for spec in LESSONS:
        card = lesson_proof_card(spec)
        if not verify_proof_bundle(
            card=card,
            candidate=lesson_candidate(spec),
            sources=payload.sources,
            expected_checks=lesson_checks(spec),
            trusted_keys=trusted_keys,
        ):
            failures.append(f"released lesson {spec.lesson_id} has invalid exact-object evidence")
        if len(card.checks) != 7 or any(
            check.status is not CheckStatus.PASS for check in card.checks
        ):
            failures.append(f"released lesson {spec.lesson_id} does not carry seven passing checks")
        released_hashes.add(card.object_hash)
    if len(released_hashes) != len(LESSONS):
        failures.append("released lessons do not bind distinct object hashes")

    imported = extract_course_upload(
        "mechanics.md",
        b"Acceleration describes how velocity changes over time and has direction.",
    )
    spans = upload_to_source_spans("mechanics.md", imported)
    generated = template_lesson(spans)
    candidate, private_answer = build_candidate(
        generated, spans, lesson_id="lesson_product_audit"
    )
    pending = course_checks(candidate, private_answer, spans, root=ROOT)
    approved = course_checks(
        candidate, private_answer, spans, root=ROOT, educator_approved=True
    )
    if publishable_decision(candidate, pending).publishable:
        failures.append("a course lesson published without educator review")
    if not publishable_decision(candidate, approved).publishable:
        failures.append("a source-bound, educator-approved course lesson did not publish")

    physics = run_motion_sign_properties()
    if not physics.passed or physics.cases_run != 2_048:
        failures.append("executable physics evidence did not pass 2,048 property cases")
    gate_yield = evaluate_corpus(ROOT / "sample_course" / "evaluation" / "candidate-corpus.json")
    if gate_yield.false_publishes or gate_yield.false_blocks:
        failures.append("the deterministic verification corpus produced a classification error")

    diagnosable = {
        misconception_id
        for grader in PRIVATE_GRADER.values()
        for misconception_id in grader["misconceptions"].values()
    }
    undocumented = sorted(
        misconception_id
        for misconception_id in diagnosable
        if documented_misconception(misconception_id) is None
    )
    if undocumented:
        failures.append(f"diagnosable misconceptions lack published evidence: {undocumented}")
    if any(not entry.citation.doi.startswith("10.") for entry in DOCUMENTED_MISCONCEPTIONS.values()):
        failures.append("a misconception citation lacks a DOI")

    expected_mcp_tools = {
        "search_course_evidence",
        "get_verified_activity",
        "submit_attempt",
        "get_next_hint",
        "explain_decision",
        "challenge_claim",
        "verify_proof_card",
    }
    observed_mcp_tools = {tool.name for tool in asyncio.run(build_mcp_server().list_tools())}
    if observed_mcp_tools != expected_mcp_tools:
        failures.append("the MCP least-authority tool set changed")

    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    if "--require-hashes -r requirements.lock" not in dockerfile:
        failures.append("Docker dependencies are not installed from the hash-locked export")
    if "chalktrace-data:/app/.chalktrace" not in compose:
        failures.append("the container configuration does not persist product state")

    public_surface = "\n".join(
        (
            (ROOT / "apps/web/src/Studio.tsx").read_text(encoding="utf-8"),
            (ROOT / "apps/web/src/types.ts").read_text(encoding="utf-8"),
        )
    ).casefold()
    for forbidden in ("canonical_answer", "private_rationale", "private_answer"):
        if forbidden in public_surface:
            failures.append(f"browser source contains forbidden private field marker: {forbidden}")

    report = {
        "status": "fail" if failures else "pass",
        "released_lessons": len(LESSONS),
        "course_import_regions": len(spans),
        "course_publication_checks": len(approved),
        "physics_property_cases": physics.cases_run,
        "verification_corpus": {
            "total": gate_yield.total,
            "false_publishes": gate_yield.false_publishes,
            "false_blocks": gate_yield.false_blocks,
        },
        "diagnosable_misconceptions": len(diagnosable),
        "mcp_tools": len(observed_mcp_tools),
        "failures": failures,
    }
    print(json.dumps(report, indent=2))
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
