from __future__ import annotations

from chalktrace.models.contracts import (
    QUALIFICATION_LEVEL,
    ModelRouteDecision,
    ModelRouteRequest,
    ModelSpec,
    PrivacyMode,
    RouteElimination,
)
from chalktrace.models.registry import ModelRegistry


class RouteUnavailableError(ValueError):
    def __init__(self, message: str, eliminated: tuple[RouteElimination, ...]) -> None:
        super().__init__(message)
        self.eliminated = eliminated


class ModelRouter:
    def __init__(self, registry: ModelRegistry, *, verify_artifact_digests: bool = False) -> None:
        self.registry = registry
        self.verify_artifact_digests = verify_artifact_digests

    def route(self, request: ModelRouteRequest) -> ModelRouteDecision:
        eligible = []
        eliminated: list[RouteElimination] = []
        for spec in self.registry.all():
            reasons: list[str] = []
            if request.privacy_mode is PrivacyMode.LOCAL_ONLY and not spec.local:
                reasons.append("privacy_requires_local")
            if request.privacy_mode is PrivacyMode.CLOUD_REQUIRED and spec.local:
                reasons.append("cloud_required")
            if request.task not in spec.tasks:
                reasons.append("task_unsupported")
            if not request.required_capabilities.issubset(spec.capabilities):
                reasons.append("capability_missing")
            if spec.context_tokens < request.minimum_context_tokens:
                reasons.append("context_too_small")
            if QUALIFICATION_LEVEL[spec.qualification] < QUALIFICATION_LEVEL[
                request.minimum_qualification
            ]:
                reasons.append("qualification_too_low")
            if spec.min_ram_gb > request.hardware.ram_gb:
                reasons.append("insufficient_ram")
            if spec.min_vram_gb > request.hardware.vram_gb:
                reasons.append("insufficient_vram")
            if spec.model_id in request.unhealthy_model_ids and not request.allow_unhealthy:
                reasons.append("provider_unhealthy")
            if spec.artifact is not None:
                diagnostic = self.registry.artifact_diagnostic(
                    spec.model_id,
                    verify_digest=self.verify_artifact_digests,
                )
                if not diagnostic.usable:
                    reasons.append(diagnostic.status)
            if reasons:
                eliminated.append(RouteElimination(model_id=spec.model_id, reason_codes=tuple(reasons)))
            else:
                eligible.append(spec)

        if request.preferred_model_id:
            preferred = next(
                (spec for spec in eligible if spec.model_id == request.preferred_model_id), None
            )
            if preferred is not None:
                chosen = preferred
            else:
                preferred_failure = next(
                    (
                        item
                        for item in eliminated
                        if item.model_id == request.preferred_model_id
                    ),
                    None,
                )
                reason = (
                    ", ".join(preferred_failure.reason_codes)
                    if preferred_failure
                    else "model_not_registered"
                )
                raise RouteUnavailableError(
                    f"Preferred model cannot satisfy the request: {reason}", tuple(eliminated)
                )
        elif not eligible:
            raise RouteUnavailableError("No model satisfies every route constraint", tuple(eliminated))
        else:
            # Prefer the smallest local route when privacy is local-only. Cloud routing
            # prefers the strongest qualification and task-specific portfolio order.
            def rank(model: ModelSpec) -> tuple[int | float | str, ...]:
                return (
                    -QUALIFICATION_LEVEL[model.qualification],
                    model.min_ram_gb,
                    model.min_vram_gb,
                    model.model_id,
                )

            chosen = min(eligible, key=rank)

        reason_codes = ["all_hard_constraints_satisfied"]
        if chosen.local:
            reason_codes.append("local_privacy_boundary")
        if request.preferred_model_id == chosen.model_id:
            reason_codes.append("explicit_preference_satisfied")
        artifact_sha256 = chosen.artifact.sha256 if chosen.artifact else None
        return ModelRouteDecision(
            selected_model_id=chosen.model_id,
            provider=chosen.provider,
            provider_model=chosen.provider_model,
            endpoint=chosen.endpoint,
            privacy_mode=request.privacy_mode,
            reason_codes=tuple(reason_codes),
            eliminated=tuple(eliminated),
            capability_snapshot=chosen.capabilities,
            artifact_sha256=artifact_sha256,
            artifact_format=chosen.artifact.format if chosen.artifact else None,
            quantization=chosen.artifact.quantization if chosen.artifact else None,
            license_status=chosen.artifact.license_status if chosen.artifact else None,
            fallback_used=False,
        )
