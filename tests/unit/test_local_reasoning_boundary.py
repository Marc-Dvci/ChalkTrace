from __future__ import annotations

import pytest

from chalktrace.models.reasoning import (
    ReasoningLeakError,
    public_final_content,
    thinking_disabled_options,
)


def test_textgen_thinking_is_explicitly_disabled() -> None:
    assert thinking_disabled_options() == {
        "enable_thinking": False,
        "preserve_thinking": False,
        "reasoning_effort": "none",
        "seed": 3407,
    }


def test_complete_legacy_reasoning_block_returns_only_final() -> None:
    assert public_final_content("<think>private scratch</think>\n{\"answer\": 4}") == (
        '{"answer": 4}'
    )


def test_gemma_4_channel_returns_only_final() -> None:
    response = "<|channel>thought\nprivate scratch<channel|>\n{\"answer\": 4}"
    assert public_final_content(response) == '{"answer": 4}'


@pytest.mark.parametrize(
    "unsafe",
    [None, "", "<think>unfinished", "<|channel>thought\nunfinished", "reasoning_content: x"],
)
def test_reasoning_only_or_leaking_output_fails_closed(unsafe: str | None) -> None:
    with pytest.raises(ReasoningLeakError):
        public_final_content(unsafe)
