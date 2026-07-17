from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from chalktrace.contracts.models import CheckStatus
from chalktrace.domain import run_motion_sign_properties
from chalktrace.evals.gate_yield import evaluate_corpus
from chalktrace.ingest import ingest_course_document
from chalktrace.mcp import build_mcp_server
from chalktrace.pedagogy import DOCUMENTED_MISCONCEPTIONS, documented_misconception
from chalktrace.sample import (
    LESSONS,
    PRIVATE_GRADER,
    assert_public_payload_has_no_key,
    demo_fixture_hash,
    lesson_candidate,
    lesson_checks,
    lesson_proof_card,
    sample_candidate,
    sample_checks,
    sample_demo_payload,
    sample_trusted_release_keys,
)
from chalktrace.sample_intelligence import sample_transparency_log
from chalktrace.trace import inclusion_proof, verify_inclusion, verify_log_chain
from chalktrace.verification.proof import verify_proof_bundle

ROOT = Path(__file__).resolve().parent.parent

REQUIRED = (
    "AGENTS.md",
    "JUDGES.md",
    "llms.txt",
    "README.md",
    "LICENSE",
    "SECURITY.md",
    "docs/CHALKTRACE_PRODUCT_ENGINEERING_SPEC_V2.md",
    "docs/codex-feedback-ids.txt",
    "docs/hackathon-overview.txt",
    "docs/PLAN_AUDIT.md",
    "docs/pilot-playbook.md",
    "docs/misconception-evidence.md",
    "docs/codex-workflow.md",
    "docs/provenance.md",
    "docs/submission-checklist.md",
    "docs/DEVPOST_WRITEUP_DRAFT.md",
    "docs/DEMO_SCRIPT.md",
    "docs/figures/chalktrace-product.png",
    "reports/release/dependency-license-audit.json",
    "reports/release/sbom.spdx.json",
    "reports/release/OVERVIEW_RULE_AUDIT.md",
    "sample_course/expected/proof-card.json",
    "sample_course/expected/proof-cards.json",
    "sample_course/expected/trusted-release-keys.json",
    "sample_course/materials/sign-table.svg",
    "sample_course/materials/nasa-newtons-laws-excerpt.md",
    "sample_course/evaluation/candidate-corpus.json",
    "reports/release/gate-yield.json",
    "docs/figures/gate-yield.svg",
    "apps/web/public/sample/sign-table.svg",
    "apps/web/dist/index.html",
    "Dockerfile",
    "requirements.lock",
    "uv.lock",
    "apps/web/package-lock.json",
)

EXPERIMENTAL_REQUIRED = (
    "docs/CHALKTRACE_PRODUCT_ENGINEERING_SPEC_V3.md",
    "docs/V3_IMPLEMENTATION_STATUS.md",
    "docs/SCIENTIFIC_METHODS_AND_RESULTS.md",
    "docs/QLORA_FEASIBILITY.md",
    "docs/figures/local-model-qualification.svg",
    "docs/figures/education-dataset-fit.svg",
    "reports/release/local-model-qualification.json",
    "reports/release/education-dataset-audit.json",
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit the exact local ChalkTrace release tree.")
    parser.add_argument(
        "--submission",
        action="store_true",
        help="Also require external submission evidence that cannot be created locally.",
    )
    parser.add_argument(
        "--experimental",
        action="store_true",
        help="Also validate the explicitly non-submission V3 research artifacts.",
    )
    args = parser.parse_args()
    failures: list[str] = []
    required_files = REQUIRED + (EXPERIMENTAL_REQUIRED if args.experimental else ())
    for relative in required_files:
        if not (ROOT / relative).is_file():
            failures.append(f"missing required file: {relative}")

    payload = sample_demo_payload()
    if payload.release_hash != demo_fixture_hash(payload):
        failures.append("demo fixture hash does not match the current public projection")
    try:
        assert_public_payload_has_no_key(payload)
    except RuntimeError as exc:
        failures.append(str(exc))
    try:
        proof_valid = verify_proof_bundle(
            card=payload.proof_card,
            candidate=sample_candidate(),
            sources=payload.sources,
            expected_checks=sample_checks(),
            trusted_keys=sample_trusted_release_keys(),
        )
    except (OSError, ValueError) as exc:
        proof_valid = False
        failures.append(f"sample ProofCard evidence could not be recomputed: {exc}")
    if not proof_valid:
        failures.append("sample ProofCard bundle or trusted release-key attestation is invalid")
    if len(payload.proof_card.checks) != 7:
        failures.append("sample ProofCard does not have the exact seven-check policy")

    trusted_keys = sample_trusted_release_keys()
    released_lesson_hashes: set[str] = set()
    for spec in LESSONS:
        try:
            card = lesson_proof_card(spec)
            lesson_valid = verify_proof_bundle(
                card=card,
                candidate=lesson_candidate(spec),
                sources=payload.sources,
                expected_checks=lesson_checks(spec),
                trusted_keys=trusted_keys,
            )
        except (OSError, ValueError) as exc:
            failures.append(f"released lesson {spec.lesson_id} evidence could not be recomputed: {exc}")
            continue
        if not lesson_valid:
            failures.append(f"released lesson {spec.lesson_id} has an invalid signed proof bundle")
        if len(card.checks) != 7:
            failures.append(f"released lesson {spec.lesson_id} does not carry the exact seven-check policy")
        if any(check.status is not CheckStatus.PASS for check in card.checks):
            failures.append(f"released lesson {spec.lesson_id} ships a non-passing check")
        released_lesson_hashes.add(card.object_hash)
    if len(released_lesson_hashes) != len(LESSONS):
        failures.append("released lessons do not each bind a distinct exact object hash")
    if {lesson.lesson_id for lesson in payload.lessons} != {spec.lesson_id for spec in LESSONS}:
        failures.append("the public projection does not deliver every released lesson")

    qualification: dict[str, Any] = {}
    qualification_path = ROOT / "reports" / "release" / "local-model-qualification.json"
    if args.experimental and qualification_path.is_file():
        qualification = json.loads(qualification_path.read_text(encoding="utf-8"))
        if qualification.get("case_count") != 15:
            failures.append("local qualification does not contain the declared 15 cases")
        if qualification.get("decision") != "passes_bounded_smoke_gate_remains_provisional":
            failures.append("local model does not pass the bounded provisional smoke gate")
        if qualification.get("schema_valid_rate") != 1.0:
            failures.append("local qualification contains schema-invalid output")
        if qualification.get("public_trace_leak_rate") != 0.0:
            failures.append("local qualification reports public reasoning-trace leakage")
        execution_bom = qualification.get("execution_bom", {})
        if execution_bom.get("generation_seed") != 3407:
            failures.append("local qualification does not record the release decoding seed")
        if execution_bom.get("temperature") != 0.0:
            failures.append("local qualification does not record deterministic temperature")

    dataset_audit: dict[str, Any] = {}
    dataset_audit_path = ROOT / "reports" / "release" / "education-dataset-audit.json"
    if args.experimental and dataset_audit_path.is_file():
        dataset_audit = json.loads(dataset_audit_path.read_text(encoding="utf-8"))
        license_gate = dataset_audit.get("license_gate", {})
        if license_gate.get("training_or_submission_authorized") is not False:
            failures.append("education dataset audit does not fail closed on training authorization")
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    dockerignore = (ROOT / ".dockerignore").read_text(encoding="utf-8")
    if "datasets/data/" not in gitignore or "datasets/data" not in dockerignore:
        failures.append("raw education datasets are not excluded from Git and Docker contexts")
    if "*.gguf" not in gitignore or "*.gguf" not in dockerignore:
        failures.append("external model weights are not excluded from Git and Docker contexts")

    license_audit_path = ROOT / "reports" / "release" / "dependency-license-audit.json"
    if license_audit_path.is_file():
        license_audit = json.loads(license_audit_path.read_text(encoding="utf-8"))
        if license_audit.get("status") != "pass":
            failures.append("dependency license audit has unresolved exceptions")
        observed_hashes = license_audit.get("lock_hashes", {})
        for relative in ("requirements.lock", "apps/web/package-lock.json"):
            raw_digest = "sha256:" + hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()
            if observed_hashes.get(relative) != raw_digest:
                failures.append(f"dependency license audit is stale for {relative}")
        sbom_path = ROOT / "reports" / "release" / "sbom.spdx.json"
        if sbom_path.is_file():
            sbom = json.loads(sbom_path.read_text(encoding="utf-8"))
            expected_components = sum(license_audit.get("counts", {}).get(key, 0) for key in ("python", "npm"))
            if sbom.get("spdxVersion") != "SPDX-2.3":
                failures.append("dependency SBOM is not SPDX 2.3")
            if len(sbom.get("packages", [])) != expected_components:
                failures.append("dependency SBOM component count differs from the license audit")

    hosted_llms = ROOT / "apps" / "web" / "public" / "llms.txt"
    if not hosted_llms.is_file() or hosted_llms.read_text(encoding="utf-8") != (
        ROOT / "llms.txt"
    ).read_text(encoding="utf-8"):
        failures.append("hosted and repository llms.txt discovery cards differ")
    if (ROOT / "sample_course" / "materials" / "sign-table.svg").read_bytes() != (
        ROOT / "apps" / "web" / "public" / "sample" / "sign-table.svg"
    ).read_bytes():
        failures.append("hosted sign-table image differs from the synthetic course fixture")

    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    if "pip install --no-cache-dir --require-hashes -r requirements.lock" not in dockerfile:
        failures.append("Docker runtime dependencies are not hash-verified from the exported lock")
    if "pip install --no-cache-dir ." in dockerfile or "--no-deps ." in dockerfile:
        failures.append("Docker rebuilds the local package instead of importing audited source")
    for evidence_copy in (
        "COPY apps/web/public ./apps/web/public",
        "COPY apps/web/src ./apps/web/src",
        "COPY tests/unit/test_physics_domain.py ./tests/unit/test_physics_domain.py",
    ):
        if evidence_copy not in dockerfile:
            failures.append(f"Docker runtime omits ProofCard evidence: {evidence_copy}")

    physics = run_motion_sign_properties()
    if not physics.passed or physics.cases_run != 2_048:
        failures.append("executable physics evidence does not pass the exact 2,048-case suite")

    # Every misconception the product is willing to diagnose must name published research.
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
        failures.append(f"diagnosable misconceptions without published evidence: {undocumented}")
    for entry in DOCUMENTED_MISCONCEPTIONS.values():
        if not entry.citation.doi.startswith("10."):
            failures.append(f"misconception {entry.misconception_id} lacks a resolvable DOI")

    real_sources = [source for source in payload.sources if source.license is not None]
    if not any(source.span_id == "nasa_bga_newton_accel_def" for source in real_sources):
        failures.append("the real public-domain course regions are missing from the release projection")
    if any(source.license is not None and not source.attribution_url for source in payload.sources):
        failures.append("a licensed real course region is missing its attribution URL")

    gate_yield = evaluate_corpus(ROOT / "sample_course" / "evaluation" / "candidate-corpus.json")
    committed_yield = json.loads(
        (ROOT / "reports" / "release" / "gate-yield.json").read_text(encoding="utf-8")
    )
    if committed_yield != gate_yield.model_dump(mode="json"):
        failures.append("gate-yield report does not match deterministic recomputation")
    if gate_yield.false_publishes != 0 or gate_yield.false_blocks != 0:
        failures.append("gate-yield corpus produced a false publish or false block")

    ingest_bundle = ingest_course_document(
        (ROOT / "sample_course" / "materials" / "nasa-newtons-laws-excerpt.md").read_text(
            encoding="utf-8"
        ),
        document_title="NASA Beginner's Guide excerpt",
    )
    if ingest_bundle.verdict != "quarantined" or len(ingest_bundle.spans) == 0:
        failures.append("the bundled real course file does not ingest into a quarantined candidate")

    expected_mcp_tools = {
        "search_course_evidence",
        "get_verified_activity",
        "submit_attempt",
        "get_next_hint",
        "explain_decision",
        "challenge_claim",
        "verify_proof_card",
    }
    observed_mcp_tools = {
        tool.name for tool in asyncio.run(build_mcp_server().list_tools())
    }
    if observed_mcp_tools != expected_mcp_tools:
        failures.append("MCP least-authority tool set differs from the release contract")

    transparency = sample_transparency_log()
    if not verify_log_chain(transparency) or not verify_inclusion(
        inclusion_proof(transparency, len(transparency) - 1)
    ):
        failures.append("sample transparency chain or inclusion proof is invalid")

    checklist = (ROOT / "docs" / "submission-checklist.md").read_text(encoding="utf-8")
    external_pending = checklist.count("- [ ]")
    if args.submission and external_pending:
        failures.append(f"{external_pending} external submission checklist items remain")
    if args.submission:
        git_status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        if git_status.returncode != 0:
            failures.append("Git status could not be verified for the submission release")
        elif git_status.stdout.strip():
            failures.append("submission release tree is not clean")
        devpost = (ROOT / "docs" / "DEVPOST_WRITEUP_DRAFT.md").read_text(encoding="utf-8")
        if "[ADD RELEASE" in devpost or "[ADD VIDEO" in devpost:
            failures.append("Devpost release/video placeholders remain")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    workflow = (ROOT / "docs" / "codex-workflow.md").read_text(encoding="utf-8")
    provenance_markers = (
        "GPT-5.6 Sol",
        "Deep Research",
        "Codex",
        "Human decisions",
    )
    missing_markers = [
        marker for marker in provenance_markers if marker not in f"{readme}\n{workflow}"
    ]
    if missing_markers:
        failures.append(f"development provenance is incomplete: {missing_markers}")
    feedback = (ROOT / "docs" / "codex-feedback-ids.txt").read_text(encoding="utf-8")
    build_session_ids: set[str] = set()
    supporting_session_ids: set[str] = set()
    in_build_session = False
    for line in feedback.splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("session"):
            in_build_session = "building" in stripped.lower()
        elif stripped.startswith("019f"):
            (build_session_ids if in_build_session else supporting_session_ids).add(stripped)
    if len(build_session_ids) != 3 or not all(
        feedback_id in readme for feedback_id in build_session_ids
    ):
        failures.append("README does not identify all three recorded core Codex build sessions")
    workflow_record = f"{readme}\n{workflow}"
    if not all(feedback_id in workflow_record for feedback_id in supporting_session_ids):
        failures.append(
            "a recorded supporting Codex session is missing from the README or workflow record"
        )

    report = {
        "status": "fail" if failures else "pass",
        "demo_fixture_hash": payload.release_hash,
        "demo_fixture_hash_scope": (
            "synthetic signed demo payload; final repository tag/hash remains external"
        ),
        "proof_id": payload.proof_card.proof_id,
        "proof_attested": proof_valid,
        "released_lessons": len(payload.lessons),
        "released_lesson_ids": [lesson.lesson_id for lesson in payload.lessons],
        "gpt_5_6_development_provenance_present": not missing_markers,
        "recorded_codex_feedback_sessions": len(build_session_ids | supporting_session_ids),
        "judge_dossier_present": (ROOT / "JUDGES.md").is_file(),
        "required_files": len(required_files),
        "experimental_scope_checked": args.experimental,
        "physics_property_cases": physics.cases_run,
        "real_course_regions": len(real_sources),
        "diagnosable_misconceptions": len(diagnosable),
        "misconceptions_with_published_evidence": len(diagnosable) - len(undocumented),
        "misconception_citations": sorted(
            {entry.citation.doi for entry in DOCUMENTED_MISCONCEPTIONS.values()}
        ),
        "gate_yield": {
            "total": gate_yield.total,
            "published": gate_yield.published,
            "blocked": gate_yield.blocked,
            "false_publishes": gate_yield.false_publishes,
            "false_blocks": gate_yield.false_blocks,
        },
        "ingest_demo_verdict": ingest_bundle.verdict,
        "mcp_tools": len(observed_mcp_tools),
        "transparency_events": len(transparency),
        "local_model_qualification_cases": qualification.get("case_count", 0)
        if args.experimental and qualification_path.is_file()
        else 0,
        "education_dataset_training_authorized": dataset_audit.get("license_gate", {}).get(
            "training_or_submission_authorized"
        )
        if args.experimental and dataset_audit_path.is_file()
        else None,
        "external_submission_items_pending": external_pending,
        "submission_mode": args.submission,
        "failures": failures,
    }
    print(json.dumps(report, indent=2))
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
