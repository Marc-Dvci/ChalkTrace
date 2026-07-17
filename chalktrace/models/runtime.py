from __future__ import annotations

import json
import time
import urllib.request

from pydantic import Field

from chalktrace.contracts.models import StrictModel


class LocalRuntimeDiagnostic(StrictModel):
    reachable: bool
    model_loaded: bool
    expected_model_loaded: bool
    ready: bool
    status: str
    latency_ms: float = Field(ge=0)


def probe_openai_compatible_runtime(
    base_url: str,
    *,
    expected_model: str,
    api_key: str | None = None,
    timeout_seconds: float = 2.0,
) -> LocalRuntimeDiagnostic:
    """Check reachability and exact loaded-model identity without generating text."""

    started = time.perf_counter()
    request = urllib.request.Request(
        base_url.rstrip("/") + "/models",
        headers={"Authorization": f"Bearer {api_key}"} if api_key else {},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
            payload = json.loads(response.read(1_048_577))
        entries = payload.get("data")
        if not isinstance(entries, list):
            raise ValueError("Model listing does not contain a data list")
        model_ids = {
            entry.get("id")
            for entry in entries
            if isinstance(entry, dict) and isinstance(entry.get("id"), str)
        }
        model_loaded = bool(model_ids)
        expected_loaded = expected_model in model_ids
        if not model_loaded:
            status = "runtime_reachable_model_not_loaded"
        elif not expected_loaded:
            status = "runtime_loaded_model_mismatch"
        else:
            status = "runtime_ready_exact_model"
        return LocalRuntimeDiagnostic(
            reachable=True,
            model_loaded=model_loaded,
            expected_model_loaded=expected_loaded,
            ready=expected_loaded,
            status=status,
            latency_ms=(time.perf_counter() - started) * 1000,
        )
    except Exception:  # Local provider errors become bounded diagnostics, never API failures.
        return LocalRuntimeDiagnostic(
            reachable=False,
            model_loaded=False,
            expected_model_loaded=False,
            ready=False,
            status="runtime_unreachable_or_invalid_response",
            latency_ms=(time.perf_counter() - started) * 1000,
        )
