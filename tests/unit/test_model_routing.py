from __future__ import annotations

from pathlib import Path

import pytest

from chalktrace.config import Settings
from chalktrace.models import (
    Capability,
    HardwareProfile,
    ModelExecutionRecord,
    ModelRouter,
    ModelRouteRequest,
    PrivacyMode,
    Qualification,
    RouteTask,
    RouteUnavailableError,
    default_model_registry,
)
from chalktrace.models.registry import LOW_RESOURCE_SHA256, LOW_RESOURCE_SIZE, ModelRegistry


def settings_for(model_path: Path) -> Settings:
    return Settings(
        _env_file=None,
        local_low_resource_model_path=model_path,
        local_openai_base_url="http://127.0.0.1:5000/v1",
    )


def request(*, ram_gb: float = 8, preferred: str | None = None) -> ModelRouteRequest:
    return ModelRouteRequest(
        task=RouteTask.TEACH_BACK,
        required_capabilities=frozenset(
            {Capability.TEXT_GENERATION, Capability.STRUCTURED_OUTPUT}
        ),
        privacy_mode=PrivacyMode.LOCAL_ONLY,
        hardware=HardwareProfile(profile_id="test", ram_gb=ram_gb),
        minimum_qualification=Qualification.PROVISIONAL,
        preferred_model_id=preferred,
    )


def test_exact_low_resource_artifact_routes_on_8gb(tmp_path: Path) -> None:
    artifact = tmp_path / "model.gguf"
    artifact.write_bytes(b"tiny-test-placeholder")
    registry = default_model_registry(settings_for(artifact))
    low = registry.get("local/gemma-4-e4b-it-iq4-xs")
    # Test the routing behavior without allocating the production 4.7 GB fixture.
    patched = low.model_copy(
        update={
            "artifact": low.artifact.model_copy(
                update={"size_bytes": artifact.stat().st_size, "sha256": "0" * 64}
            )
        }
    )
    registry = ModelRegistry((patched, *[m for m in registry.all() if m.model_id != low.model_id]))
    decision = ModelRouter(registry).route(request(preferred=low.model_id))
    assert decision.selected_model_id == low.model_id
    assert decision.fallback_used is False
    assert "local_privacy_boundary" in decision.reason_codes


def test_cloud_is_never_a_silent_local_fallback(tmp_path: Path) -> None:
    missing = tmp_path / "missing.gguf"
    router = ModelRouter(default_model_registry(settings_for(missing)))
    with pytest.raises(RouteUnavailableError, match="Preferred model cannot satisfy") as failure:
        router.route(request(preferred="local/gemma-4-e4b-it-iq4-xs"))
    assert any(
        "artifact_missing" in item.reason_codes for item in failure.value.eliminated
    )


def test_8gb_profile_excludes_larger_local_models(tmp_path: Path) -> None:
    router = ModelRouter(default_model_registry(settings_for(tmp_path / "missing.gguf")))
    with pytest.raises(RouteUnavailableError) as failure:
        router.route(request())
    by_id = {item.model_id: item.reason_codes for item in failure.value.eliminated}
    assert "insufficient_ram" in by_id["local/gpt-oss-20b"]
    assert "privacy_requires_local" in by_id["openai/gpt-5.6-sol"]


def test_production_manifest_identity_is_pinned() -> None:
    assert LOW_RESOURCE_SIZE == 4_715_414_208
    assert LOW_RESOURCE_SHA256 == (
        "c932975bbc2f16ac87bae60078d3c7190871a3e8468566166103e0924981f183"
    )


def test_unhealthy_provider_is_fail_closed_unless_explicitly_allowed(tmp_path: Path) -> None:
    artifact = tmp_path / "model.gguf"
    artifact.write_bytes(b"tiny-test-placeholder")
    registry = default_model_registry(settings_for(artifact))
    low = registry.get("local/gemma-4-e4b-it-iq4-xs")
    patched = low.model_copy(
        update={
            "artifact": low.artifact.model_copy(
                update={"size_bytes": artifact.stat().st_size, "sha256": "0" * 64}
            )
        }
    )
    registry = ModelRegistry((patched, *[m for m in registry.all() if m.model_id != low.model_id]))
    unhealthy = request(preferred=low.model_id).model_copy(
        update={"unhealthy_model_ids": frozenset({low.model_id})}
    )
    with pytest.raises(RouteUnavailableError) as error:
        ModelRouter(registry).route(unhealthy)
    assert any("provider_unhealthy" in item.reason_codes for item in error.value.eliminated)

    allowed = unhealthy.model_copy(update={"allow_unhealthy": True})
    assert ModelRouter(registry).route(allowed).selected_model_id == low.model_id


def test_route_carries_model_bill_of_materials(tmp_path: Path) -> None:
    artifact = tmp_path / "model.gguf"
    artifact.write_bytes(b"tiny-test-placeholder")
    registry = default_model_registry(settings_for(artifact))
    low = registry.get("local/gemma-4-e4b-it-iq4-xs")
    patched = low.model_copy(
        update={
            "artifact": low.artifact.model_copy(
                update={"size_bytes": artifact.stat().st_size, "sha256": "0" * 64}
            )
        }
    )
    registry = ModelRegistry((patched, *[m for m in registry.all() if m.model_id != low.model_id]))
    decision = ModelRouter(registry).route(request(preferred=low.model_id))
    assert decision.artifact_format == "gguf"
    assert decision.quantization == "IQ4_XS"
    assert decision.license_status is not None
    record = ModelExecutionRecord(
        selected_model_id=decision.selected_model_id,
        provider_model=decision.provider_model,
        provider=decision.provider,
        local=True,
        artifact_sha256=decision.artifact_sha256,
        artifact_format=decision.artifact_format,
        quantization=decision.quantization,
        license_status=decision.license_status,
        inference_engine="text-generation-webui",
        inference_runtime_version="test",
        prompt_hash="sha256:" + "a" * 64,
        hardware_class="edge-8gb",
        route_reason_codes=decision.reason_codes,
    )
    assert record.trace_policy == "reasoning_disabled_and_discarded"


def test_full_digest_is_cached_by_path_size_and_mtime(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    artifact = tmp_path / "model.gguf"
    artifact.write_bytes(b"tiny-test-placeholder")
    registry = default_model_registry(settings_for(artifact))
    low = registry.get("local/gemma-4-e4b-it-iq4-xs")
    import chalktrace.models.registry as registry_module

    calls = 0

    def digest(_: Path, *, block_size: int = 8 * 1024 * 1024) -> str:
        nonlocal calls
        del block_size
        calls += 1
        return "0" * 64

    monkeypatch.setattr(registry_module, "sha256_file", digest)
    patched = low.model_copy(
        update={
            "artifact": low.artifact.model_copy(
                update={"size_bytes": artifact.stat().st_size, "sha256": "0" * 64}
            )
        }
    )
    registry = ModelRegistry((patched,))
    assert registry.artifact_diagnostic(low.model_id, verify_digest=True).usable
    assert registry.artifact_diagnostic(low.model_id, verify_digest=True).usable
    assert calls == 1
