from __future__ import annotations

import re

LOCAL_GENERATION_SEED = 3407


class ReasoningLeakError(ValueError):
    """Raised when a provider did not produce a safe, distinct final answer."""


_COMPLETE_BLOCKS = (
    re.compile(r"\A\s*<think>.*?</think>\s*(?P<final>.+)\Z", re.DOTALL | re.IGNORECASE),
    re.compile(
        r"\A\s*<\|channel>thought.*?<channel\|>\s*(?P<final>.+)\Z",
        re.DOTALL | re.IGNORECASE,
    ),
    re.compile(
        r"\A\s*thought\s*\n.*?<channel\|>\s*(?P<final>.+)\Z",
        re.DOTALL | re.IGNORECASE,
    ),
)

_FORBIDDEN_MARKERS = (
    "<think>",
    "</think>",
    "<seed:think>",
    "</seed:think>",
    "<|channel>thought",
    "<|channel|>analysis",
    "<|channel|>commentary",
    "reasoning_content",
)


def public_final_content(content: str | None) -> str:
    """Return only final content or fail rather than expose a reasoning trace.

    Current text-generation-webui separates Gemma 4 reasoning into the
    `reasoning_content` response field. Complete legacy blocks are accepted for
    compatibility, but their reasoning is discarded immediately and never
    returned. Incomplete or nested markers reject the response.
    """

    if content is None or not content.strip():
        raise ReasoningLeakError("The local model returned no final answer")
    candidate = content.strip()
    for pattern in _COMPLETE_BLOCKS:
        match = pattern.fullmatch(candidate)
        if match:
            candidate = match.group("final").strip()
            break
    lowered = candidate.casefold()
    if not candidate or any(marker.casefold() in lowered for marker in _FORBIDDEN_MARKERS):
        raise ReasoningLeakError("The local model final answer contains reasoning markers")
    return candidate


def thinking_disabled_options() -> dict[str, object]:
    """text-generation-webui generation options for reasoning-capable models."""

    return {
        "enable_thinking": False,
        "preserve_thinking": False,
        "reasoning_effort": "none",
        "seed": LOCAL_GENERATION_SEED,
    }
