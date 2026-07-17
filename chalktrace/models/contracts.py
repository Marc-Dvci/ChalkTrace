from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Generic, TypeVar

from pydantic import Field, model_validator

from chalktrace.contracts.models import StrictModel


class Capability(str, Enum):
    TEXT_GENERATION = "text_generation"
    STRUCTURED_OUTPUT = "structured_output"
    TOOL_USE = "tool_use"
    VISION = "vision"
    AUDIO_INPUT = "audio_input"
    AUDIO_OUTPUT = "audio_output"
    EMBEDDING = "embedding"
    RERANKING = "reranking"


class RouteTask(str, Enum):
    COURSE_ARCHITECTURE = "course_architecture"
    LESSON_BUILD = "lesson_build"
    CLASSIFICATION = "classification"
    FALSIFICATION = "falsification"
    TEACH_BACK = "teach_back"
    RETRIEVAL = "retrieval"


class PrivacyMode(str, Enum):
    LOCAL_ONLY = "local_only"
    CLOUD_ALLOWED = "cloud_allowed"
    CLOUD_REQUIRED = "cloud_required"


class ModelProvider(str, Enum):
    OPENAI = "openai"
    OPENAI_COMPATIBLE_LOCAL = "openai_compatible_local"
    DETERMINISTIC = "deterministic"


class Qualification(str, Enum):
    QUALIFIED = "qualified"
    PROVISIONAL = "provisional"
    SHADOW = "shadow"
    UNAVAILABLE = "unavailable"


QUALIFICATION_LEVEL: dict[Qualification, int] = {
    Qualification.UNAVAILABLE: 0,
    Qualification.SHADOW: 1,
    Qualification.PROVISIONAL: 2,
    Qualification.QUALIFIED: 3,
}


class HardwareProfile(StrictModel):
    profile_id: str
    ram_gb: float = Field(ge=0)
    vram_gb: float = Field(default=0, ge=0)
    accelerator: str | None = None


class ModelArtifact(StrictModel):
    format: str
    quantization: str | None = None
    path: Path
    size_bytes: int = Field(gt=0)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    license_status: str
    user_managed: bool = True


class ModelSpec(StrictModel):
    model_id: str
    display_name: str
    provider: ModelProvider
    provider_model: str
    capabilities: frozenset[Capability]
    tasks: frozenset[RouteTask]
    qualification: Qualification
    min_ram_gb: float = Field(default=0, ge=0)
    min_vram_gb: float = Field(default=0, ge=0)
    context_tokens: int = Field(gt=0)
    local: bool
    artifact: ModelArtifact | None = None
    endpoint: str | None = None
    notes: str = ""

    @model_validator(mode="after")
    def validate_local_artifact(self) -> ModelSpec:
        if self.artifact is not None and not self.local:
            raise ValueError("Only local models may declare an on-device artifact")
        if self.provider is ModelProvider.OPENAI_COMPATIBLE_LOCAL and not self.endpoint:
            raise ValueError("An OpenAI-compatible local model requires an endpoint")
        return self


class ModelRouteRequest(StrictModel):
    task: RouteTask
    required_capabilities: frozenset[Capability]
    privacy_mode: PrivacyMode
    hardware: HardwareProfile
    minimum_qualification: Qualification = Qualification.PROVISIONAL
    minimum_context_tokens: int = Field(default=2048, ge=1)
    preferred_model_id: str | None = None
    allow_unhealthy: bool = False
    unhealthy_model_ids: frozenset[str] = frozenset()


class RouteElimination(StrictModel):
    model_id: str
    reason_codes: tuple[str, ...]


class ModelRouteDecision(StrictModel):
    schema_version: str = "model-route.v1"
    selected_model_id: str
    provider: ModelProvider
    provider_model: str
    endpoint: str | None
    privacy_mode: PrivacyMode
    reason_codes: tuple[str, ...]
    eliminated: tuple[RouteElimination, ...]
    capability_snapshot: frozenset[Capability]
    artifact_sha256: str | None = None
    artifact_format: str | None = None
    quantization: str | None = None
    license_status: str | None = None
    fallback_used: bool = False


class ArtifactDiagnostic(StrictModel):
    model_id: str
    path: str | None
    exists: bool
    size_matches: bool | None
    digest_checked: bool
    digest_matches: bool | None
    usable: bool
    status: str


class ModelExecutionRecord(StrictModel):
    schema_version: str = "model-execution.v1"
    selected_model_id: str
    provider_model: str
    provider: ModelProvider
    local: bool
    artifact_sha256: str | None = None
    artifact_format: str | None = None
    quantization: str | None = None
    license_status: str | None = None
    inference_engine: str
    inference_runtime_version: str
    prompt_hash: str = Field(pattern=r"^sha256:[a-f0-9]{64}$")
    hardware_class: str
    generation_seed: int | None = None
    temperature: float | None = None
    trace_policy: str = "reasoning_disabled_and_discarded"
    route_reason_codes: tuple[str, ...]


OutputT = TypeVar("OutputT")


class ModelGenerationResult(StrictModel, Generic[OutputT]):
    output: OutputT
    execution: ModelExecutionRecord
