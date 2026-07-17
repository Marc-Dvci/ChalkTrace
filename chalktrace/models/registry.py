from __future__ import annotations

import hashlib
import threading
from collections.abc import Iterable
from pathlib import Path

from chalktrace.config import Settings, get_settings
from chalktrace.models.contracts import (
    ArtifactDiagnostic,
    Capability,
    ModelArtifact,
    ModelProvider,
    ModelSpec,
    Qualification,
    RouteTask,
)

LOW_RESOURCE_SIZE = 4_715_414_208
LOW_RESOURCE_SHA256 = "c932975bbc2f16ac87bae60078d3c7190871a3e8468566166103e0924981f183"


def sha256_file(path: Path, *, block_size: int = 8 * 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(block_size):
            digest.update(block)
    return digest.hexdigest()


class ModelRegistry:
    def __init__(self, specs: Iterable[ModelSpec]) -> None:
        values = tuple(specs)
        by_id = {spec.model_id: spec for spec in values}
        if len(by_id) != len(values):
            raise ValueError("Model IDs must be unique")
        self._specs = by_id
        self._digest_cache: dict[tuple[str, int, int], str] = {}
        self._digest_lock = threading.Lock()

    def all(self) -> tuple[ModelSpec, ...]:
        return tuple(self._specs[key] for key in sorted(self._specs))

    def get(self, model_id: str) -> ModelSpec:
        try:
            return self._specs[model_id]
        except KeyError as exc:
            raise KeyError(f"Unknown model: {model_id}") from exc

    def artifact_diagnostic(self, model_id: str, *, verify_digest: bool) -> ArtifactDiagnostic:
        spec = self.get(model_id)
        artifact = spec.artifact
        if artifact is None:
            return ArtifactDiagnostic(
                model_id=model_id,
                path=None,
                exists=True,
                size_matches=None,
                digest_checked=False,
                digest_matches=None,
                usable=True,
                status="managed_by_provider",
            )
        path = artifact.path
        exists = path.is_file()
        size_matches = exists and path.stat().st_size == artifact.size_bytes
        digest_matches: bool | None = None
        artifact_changed = False
        if exists and size_matches and verify_digest:
            before = path.stat()
            cache_key = (str(path.resolve()), before.st_size, before.st_mtime_ns)
            with self._digest_lock:
                digest = self._digest_cache.get(cache_key)
            if digest is None:
                digest = sha256_file(path)
                after = path.stat()
                artifact_changed = (
                    after.st_size != before.st_size or after.st_mtime_ns != before.st_mtime_ns
                )
                if not artifact_changed:
                    with self._digest_lock:
                        self._digest_cache = {cache_key: digest}
            digest_matches = not artifact_changed and digest == artifact.sha256
        usable = bool(exists and size_matches and (digest_matches is not False))
        if not exists:
            status = "artifact_missing"
        elif not size_matches:
            status = "artifact_size_mismatch"
        elif artifact_changed:
            status = "artifact_changed_during_digest"
        elif digest_matches is False:
            status = "artifact_digest_mismatch"
        elif verify_digest:
            status = "artifact_verified"
        else:
            status = "artifact_identity_pending_full_digest"
        return ArtifactDiagnostic(
            model_id=model_id,
            path=str(path),
            exists=exists,
            size_matches=size_matches,
            digest_checked=verify_digest and exists and bool(size_matches),
            digest_matches=digest_matches,
            usable=usable,
            status=status,
        )


def default_model_registry(settings: Settings | None = None) -> ModelRegistry:
    settings = settings or get_settings()
    generation = frozenset({Capability.TEXT_GENERATION, Capability.STRUCTURED_OUTPUT})
    architecture_tasks = frozenset(
        {
            RouteTask.COURSE_ARCHITECTURE,
            RouteTask.LESSON_BUILD,
            RouteTask.CLASSIFICATION,
            RouteTask.FALSIFICATION,
            RouteTask.TEACH_BACK,
        }
    )
    return ModelRegistry(
        (
            ModelSpec(
                model_id=settings.local_low_resource_model_id,
                display_name="Gemma 4 E4B · IQ4_XS · low-resource local profile",
                provider=ModelProvider.OPENAI_COMPATIBLE_LOCAL,
                provider_model=settings.local_low_resource_model_path.name,
                capabilities=generation,
                tasks=frozenset(
                    {RouteTask.LESSON_BUILD, RouteTask.CLASSIFICATION, RouteTask.TEACH_BACK}
                ),
                qualification=Qualification.PROVISIONAL,
                min_ram_gb=8,
                context_tokens=8192,
                local=True,
                endpoint=settings.local_openai_base_url,
                artifact=ModelArtifact(
                    format="gguf",
                    quantization="IQ4_XS",
                    path=settings.local_low_resource_model_path,
                    size_bytes=LOW_RESOURCE_SIZE,
                    sha256=LOW_RESOURCE_SHA256,
                    license_status="external-user-managed; distribution review required",
                ),
                notes=(
                    "Constrained local profile. A bounded structured-output smoke gate passed; "
                    "broad quality and license qualification remain provisional."
                ),
            ),
            ModelSpec(
                model_id="openai/gpt-5.6-sol",
                display_name="GPT-5.6 Sol",
                provider=ModelProvider.OPENAI,
                provider_model=settings.openai_architect_model,
                capabilities=frozenset(
                    {
                        Capability.TEXT_GENERATION,
                        Capability.STRUCTURED_OUTPUT,
                        Capability.TOOL_USE,
                        Capability.VISION,
                    }
                ),
                tasks=architecture_tasks,
                qualification=Qualification.QUALIFIED,
                context_tokens=1_050_000,
                local=False,
                notes="High-reasoning cloud route; deterministic verification remains authoritative.",
            ),
            ModelSpec(
                model_id="openai/gpt-5.6-terra",
                display_name="GPT-5.6 Terra",
                provider=ModelProvider.OPENAI,
                provider_model=settings.openai_builder_model,
                capabilities=frozenset(
                    {Capability.TEXT_GENERATION, Capability.STRUCTURED_OUTPUT, Capability.TOOL_USE}
                ),
                tasks=frozenset(
                    {RouteTask.LESSON_BUILD, RouteTask.CLASSIFICATION, RouteTask.TEACH_BACK}
                ),
                qualification=Qualification.QUALIFIED,
                context_tokens=1_050_000,
                local=False,
            ),
            ModelSpec(
                model_id="openai/gpt-5.6-luna",
                display_name="GPT-5.6 Luna",
                provider=ModelProvider.OPENAI,
                provider_model=settings.openai_label_model,
                capabilities=generation,
                tasks=frozenset({RouteTask.CLASSIFICATION}),
                qualification=Qualification.QUALIFIED,
                context_tokens=1_050_000,
                local=False,
            ),
            ModelSpec(
                model_id="local/gpt-oss-20b",
                display_name="gpt-oss 20B local profile",
                provider=ModelProvider.OPENAI_COMPATIBLE_LOCAL,
                provider_model="gpt-oss-20b",
                capabilities=frozenset(
                    {Capability.TEXT_GENERATION, Capability.STRUCTURED_OUTPUT, Capability.TOOL_USE}
                ),
                tasks=architecture_tasks,
                qualification=Qualification.SHADOW,
                min_ram_gb=16,
                context_tokens=32_768,
                local=True,
                endpoint=settings.local_openai_base_url,
                notes="Registry placeholder until a pinned artifact and evaluation report are configured.",
            ),
            ModelSpec(
                model_id="local/gpt-oss-120b",
                display_name="gpt-oss 120B datacenter profile",
                provider=ModelProvider.OPENAI_COMPATIBLE_LOCAL,
                provider_model="gpt-oss-120b",
                capabilities=frozenset(
                    {Capability.TEXT_GENERATION, Capability.STRUCTURED_OUTPUT, Capability.TOOL_USE}
                ),
                tasks=architecture_tasks,
                qualification=Qualification.SHADOW,
                min_ram_gb=96,
                min_vram_gb=80,
                context_tokens=65_536,
                local=True,
                endpoint=settings.local_openai_base_url,
                notes="Datacenter challenger; requires a pinned artifact and qualification evidence.",
            ),
        )
    )
