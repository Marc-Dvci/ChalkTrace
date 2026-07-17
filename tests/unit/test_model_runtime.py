from __future__ import annotations

import json

import chalktrace.models.runtime as runtime_module
from chalktrace.models import probe_openai_compatible_runtime


class FakeResponse:
    def __init__(self, payload: object) -> None:
        self.payload = payload

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def read(self, _: int) -> bytes:
        return json.dumps(self.payload).encode("utf-8")


def test_runtime_probe_requires_exact_loaded_model(monkeypatch) -> None:
    monkeypatch.setattr(
        runtime_module.urllib.request,
        "urlopen",
        lambda *args, **kwargs: FakeResponse({"data": [{"id": "expected.gguf"}]}),
    )
    diagnostic = probe_openai_compatible_runtime(
        "http://127.0.0.1:5000/v1",
        expected_model="expected.gguf",
    )
    assert diagnostic.ready is True
    assert diagnostic.status == "runtime_ready_exact_model"


def test_runtime_probe_rejects_empty_mismatch_and_provider_failure(monkeypatch) -> None:
    monkeypatch.setattr(
        runtime_module.urllib.request,
        "urlopen",
        lambda *args, **kwargs: FakeResponse({"data": []}),
    )
    empty = probe_openai_compatible_runtime("http://local/v1", expected_model="expected")
    assert empty.reachable is True
    assert empty.ready is False
    assert empty.status == "runtime_reachable_model_not_loaded"

    monkeypatch.setattr(
        runtime_module.urllib.request,
        "urlopen",
        lambda *args, **kwargs: FakeResponse({"data": [{"id": "other"}]}),
    )
    mismatch = probe_openai_compatible_runtime("http://local/v1", expected_model="expected")
    assert mismatch.status == "runtime_loaded_model_mismatch"

    def fail(*args: object, **kwargs: object) -> object:
        raise OSError("offline")

    monkeypatch.setattr(runtime_module.urllib.request, "urlopen", fail)
    failed = probe_openai_compatible_runtime("http://local/v1", expected_model="expected")
    assert failed.reachable is False
    assert failed.status == "runtime_unreachable_or_invalid_response"
