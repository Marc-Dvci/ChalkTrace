from __future__ import annotations

import asyncio
from pathlib import Path

from chalktrace.config import get_settings
from chalktrace.generation import OpenAIGateway
from chalktrace.sample import sample_sources

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "reports" / "release" / "generated" / "live-gpt-5.6-trace.json"


async def capture() -> None:
    settings = get_settings()
    trace = await OpenAIGateway(settings).propose_lesson(sample_sources())
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(trace.model_dump_json(indent=2) + "\n", encoding="utf-8")
    print(f"Captured sanitized provider evidence at {OUTPUT}")


if __name__ == "__main__":
    asyncio.run(capture())
