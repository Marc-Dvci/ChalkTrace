from __future__ import annotations

import argparse
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

from chalktrace.config import get_settings
from chalktrace.evals import run_local_qualification
from chalktrace.models import (
    Capability,
    HardwareProfile,
    ModelRouter,
    ModelRouteRequest,
    PrivacyMode,
    Qualification,
    RouteTask,
    default_model_registry,
)
from chalktrace.models.local_gateway import LocalModelGateway


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run aggregate-only local Gemma qualification; never trains or publishes."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("reports/release/generated/local-model-qualification.json"),
    )
    parser.add_argument(
        "--runtime-version",
        default="user-managed",
        help="Exact text-generation-webui version or commit recorded in the execution BOM.",
    )
    parser.add_argument(
        "--skip-digest",
        action="store_true",
        help="Skip the full external artifact digest (not acceptable for final release evidence).",
    )
    return parser.parse_args()


async def run(args: argparse.Namespace) -> int:
    settings = get_settings().model_copy(
        update={"local_inference_runtime_version": args.runtime_version}
    )
    registry = default_model_registry(settings)
    route = ModelRouter(
        registry,
        verify_artifact_digests=not args.skip_digest,
    ).route(
        ModelRouteRequest(
            task=RouteTask.CLASSIFICATION,
            required_capabilities=frozenset(
                {Capability.TEXT_GENERATION, Capability.STRUCTURED_OUTPUT}
            ),
            privacy_mode=PrivacyMode.LOCAL_ONLY,
            hardware=HardwareProfile(profile_id="rtx-4070-12gb", ram_gb=8, vram_gb=12),
            minimum_qualification=Qualification.PROVISIONAL,
            preferred_model_id=settings.local_low_resource_model_id,
        )
    )
    report = await run_local_qualification(
        gateway=LocalModelGateway(settings),
        route=route,
        audited_at=datetime.now(timezone.utc).isoformat(),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report.model_dump(mode="json"), indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report.model_dump(mode="json"), indent=2))
    return int(not report.smoke_gate_passed)


def main() -> int:
    return asyncio.run(run(parse_args()))


if __name__ == "__main__":
    raise SystemExit(main())
