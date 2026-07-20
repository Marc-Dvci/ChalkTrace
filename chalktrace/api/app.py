from __future__ import annotations

import hashlib
import secrets
import threading
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import (
    Cookie,
    Depends,
    FastAPI,
    File,
    Header,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from chalktrace import __version__
from chalktrace.config import Settings, get_settings
from chalktrace.contracts.models import ChallengeOutcome, CheckStatus, DemoPayload, ProofCard
from chalktrace.educator import audit_course
from chalktrace.generation import OpenAIGateway, OpenAIGatewayError
from chalktrace.ingest import (
    CourseExtractionError,
    extract_course_upload,
    upload_hash,
    upload_to_source_spans,
)
from chalktrace.learning import (
    AssistanceLevel,
    BayesianLearningTwin,
    CandidateAction,
    ItemParameters,
    ObjectiveLoading,
    ObjectivePosterior,
    PolicyMode,
    TwinState,
    choose_action,
    sign_decision_card,
)
from chalktrace.mcp import build_mcp_server
from chalktrace.models import (
    Capability,
    HardwareProfile,
    ModelRouter,
    ModelRouteRequest,
    PrivacyMode,
    Qualification,
    RouteTask,
    RouteUnavailableError,
    default_model_registry,
    probe_openai_compatible_runtime,
)
from chalktrace.multimodal import (
    MediaKind,
    MisconceptionRule,
    ProcessorEvidence,
    TeachBackInput,
    analyze_teach_back,
)
from chalktrace.pedagogy import HintStage, advance_hint, misconception_evidence
from chalktrace.product import (
    AuthContext,
    CourseLessonCandidate,
    PrivateLessonAnswer,
    ProductDatabase,
    ProductSigner,
    build_candidate,
    course_checks,
    create_course_proof,
    hash_password,
    new_session_token,
    openai_lesson,
    publishable_decision,
    session_token_digest,
    spans_from_rows,
    template_lesson,
    verify_course_proof,
    verify_password,
)
from chalktrace.retrieval import RetrievalInput, fuse_evidence
from chalktrace.sample import (
    LESSON_BY_ITEM,
    MISCONCEPTION_FEEDBACK,
    PRIVATE_GRADER,
    assert_public_payload_has_no_key,
    demo_fixture_hash,
    hint_copy_for,
    lesson_candidate,
    lesson_checks,
    lesson_item,
    sample_candidate,
    sample_demo_payload,
    sample_release_is_publishable,
    sample_sources,
)
from chalktrace.sample_intelligence import sample_course_graph, sample_transparency_log
from chalktrace.trace import create_checkpoint, inclusion_proof, verify_checkpoint, verify_inclusion
from chalktrace.verification.claims import challenge_scope_check, verify_assessment_claim
from chalktrace.verification.gate import candidate_hash, canonical_json


class RequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AttemptRequest(RequestModel):
    session_id: str = Field(min_length=8, max_length=100)
    item_id: str
    choice_id: str


class HintRequest(RequestModel):
    session_id: str = Field(min_length=8, max_length=100)
    item_id: str


class ResetRequest(RequestModel):
    session_id: str = Field(min_length=8, max_length=100)


class ChallengeRequest(RequestModel):
    session_id: str = Field(min_length=8, max_length=100)
    target_id: str
    reason: str = Field(min_length=8, max_length=1000)


class LiveBuildRequest(RequestModel):
    concept_id: Literal["con_sign_reasoning"] = "con_sign_reasoning"


class TeachBackRequest(RequestModel):
    session_id: str = Field(min_length=8, max_length=100)
    media_kind: MediaKind = MediaKind.TEXT
    derived_text: str = Field(min_length=2, max_length=4000)


class RegisterRequest(RequestModel):
    organization_name: str | None = Field(default=None, min_length=2, max_length=120)
    invitation_code: str | None = Field(default=None, min_length=12, max_length=200)
    display_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=320)
    password: str = Field(min_length=12, max_length=1024)


class LoginRequest(RequestModel):
    email: str = Field(min_length=5, max_length=320)
    password: str = Field(min_length=1, max_length=1024)
    organization_slug: str | None = Field(default=None, min_length=1, max_length=80)


class CourseCreateRequest(RequestModel):
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(default="", max_length=2000)


class DraftCreateRequest(RequestModel):
    mode: Literal["template", "openai"] = "template"
    source_span_ids: tuple[str, ...] = Field(default=(), max_length=8)


class DraftReviewRequest(RequestModel):
    expected_choice_id: str = Field(min_length=1, max_length=100)
    notes: str = Field(min_length=8, max_length=2000)


class PublishedAttemptRequest(RequestModel):
    choice_id: str = Field(min_length=1, max_length=100)


class InvitationCreateRequest(RequestModel):
    role: Literal["educator", "learner"]
    course_id: str | None = None
    expires_in_hours: int = Field(default=72, ge=1, le=24 * 30)
    max_uses: int = Field(default=1, ge=1, le=1000)


class InvitationAcceptRequest(RequestModel):
    code: str = Field(min_length=12, max_length=200)


class ProductChallengeRequest(RequestModel):
    reason: str = Field(min_length=8, max_length=2000)


class ChallengeResolutionRequest(RequestModel):
    outcome: Literal["resolved", "withdrawn", "rejected"]
    resolution: str = Field(min_length=8, max_length=2000)


@dataclass
class SessionState:
    hint_stages: dict[str, HintStage] = field(default_factory=dict)
    attempts: int = 0
    misconception: str | None = None
    withdrawn_targets: set[str] = field(default_factory=set)
    challenge_digests: dict[str, str] = field(default_factory=dict)
    state_version: int = 1
    twin: TwinState = field(
        default_factory=lambda: TwinState(
            learner_id="uninitialized",
            objectives=(
                ObjectivePosterior(
                    objective_id="obj_reason_about_sign",
                    mean=0.25,
                    variance=0.25,
                    observations=8,
                ),
                ObjectivePosterior(
                    objective_id="obj_read_velocity_graph",
                    mean=-0.35,
                    variance=0.45,
                    observations=2,
                ),
                ObjectivePosterior(
                    objective_id="obj_apply_accel_definition",
                    mean=0.1,
                    variance=0.3,
                    observations=5,
                ),
            ),
        )
    )


LEARNING_ITEMS: dict[str, ItemParameters] = {
    "item_motion_sign_accepted_v3": ItemParameters(
        item_id="item_motion_sign_accepted_v3",
        difficulty=-0.4,
        loadings=(ObjectiveLoading(objective_id="obj_reason_about_sign", discrimination=1.3),),
        calibration_version="synthetic-course-prior.v1",
    ),
    "item_graph_transfer_accepted_v1": ItemParameters(
        item_id="item_graph_transfer_accepted_v1",
        difficulty=0.2,
        loadings=(
            ObjectiveLoading(objective_id="obj_read_velocity_graph", discrimination=1.2),
            ObjectiveLoading(objective_id="obj_reason_about_sign", discrimination=0.6),
        ),
        calibration_version="synthetic-course-prior.v1",
    ),
    "item_accel_definition_accepted_v1": ItemParameters(
        item_id="item_accel_definition_accepted_v1",
        difficulty=-0.2,
        loadings=(
            ObjectiveLoading(objective_id="obj_apply_accel_definition", discrimination=1.25),
        ),
        calibration_version="synthetic-course-prior.v1",
    ),
}

LEARNING_ITEM = LEARNING_ITEMS["item_motion_sign_accepted_v3"]


def _learner_pseudonym(session_id: str) -> str:
    return "learner_" + hashlib.sha256(session_id.encode("utf-8")).hexdigest()[:16]


def _twin_hash(state: TwinState) -> str:
    payload = canonical_json(state.model_dump(mode="json"))
    return "sha256:" + hashlib.sha256(payload).hexdigest()


class DemoStore:
    def __init__(self, max_sessions: int = 512, database: ProductDatabase | None = None) -> None:
        self._max_sessions = max_sessions
        self._database = database
        self._memory_states: dict[str, SessionState] = {}
        self._lock = threading.Lock()

    def _new_state(self, session_id: str) -> SessionState:
        state = SessionState()
        state.twin = state.twin.model_copy(
            update={"learner_id": _learner_pseudonym(session_id)}
        )
        return state

    def _state(self, session_id: str) -> SessionState:
        if self._database is None:
            state = self._memory_states.get(session_id)
            if state is None:
                state = self._new_state(session_id)
                self._memory_states[session_id] = state
                while len(self._memory_states) > self._max_sessions:
                    self._memory_states.pop(next(iter(self._memory_states)))
            return state
        stored = self._database.load_demo_state(session_id)
        if stored is None:
            state = self._new_state(session_id)
            self._save_state(session_id, state)
            return state
        return SessionState(
            hint_stages={key: HintStage(value) for key, value in stored["hint_stages"].items()},
            attempts=int(stored["attempts"]),
            misconception=stored.get("misconception"),
            withdrawn_targets=set(stored["withdrawn_targets"]),
            challenge_digests=dict(stored["challenge_digests"]),
            state_version=int(stored["state_version"]),
            twin=TwinState.model_validate(stored["twin"]),
        )

    def _save_state(self, session_id: str, state: SessionState) -> None:
        if self._database is None:
            self._memory_states[session_id] = state
            return
        self._database.save_demo_state(
            session_id,
            {
                "hint_stages": {key: value.value for key, value in state.hint_stages.items()},
                "attempts": state.attempts,
                "misconception": state.misconception,
                "withdrawn_targets": sorted(state.withdrawn_targets),
                "challenge_digests": state.challenge_digests,
                "state_version": state.state_version,
                "twin": state.twin.model_dump(mode="json"),
            },
        )

    def snapshot(self, session_id: str) -> SessionState:
        with self._lock:
            state = self._state(session_id)
            return replace(
                state,
                hint_stages=dict(state.hint_stages),
                withdrawn_targets=set(state.withdrawn_targets),
                challenge_digests=dict(state.challenge_digests),
            )

    def is_withdrawn(self, session_id: str, target_id: str) -> bool:
        with self._lock:
            return target_id in self._state(session_id).withdrawn_targets

    def hint_stage(self, session_id: str, item_id: str) -> HintStage:
        with self._lock:
            return self._state(session_id).hint_stages.get(item_id, HintStage.NONE)

    def record_attempt(
        self,
        session_id: str,
        *,
        item_id: str,
        correct: bool,
        misconception: str | None,
    ) -> SessionState:
        with self._lock:
            state = self._state(session_id)
            stage = state.hint_stages.get(item_id, HintStage.NONE)
            assisted_stages = {
                HintStage.WORKED_SOLUTION,
                HintStage.REFLECTION,
                HintStage.FRESH_TRANSFER,
            }
            evidence_weight = 1.0
            if stage in assisted_stages:
                evidence_weight = 0.0
            elif stage is not HintStage.NONE:
                evidence_weight = 0.4
            state.twin = BayesianLearningTwin().update(
                state.twin,
                LEARNING_ITEMS[item_id],
                correct=correct,
                evidence_weight=evidence_weight,
                misconception_id=misconception,
                representation="motion_graph_sign_table",
                assistance_level=(
                    AssistanceLevel.WORKED_SOLUTION
                    if stage in assisted_stages
                    else AssistanceLevel.HINT
                    if stage is not HintStage.NONE
                    else AssistanceLevel.NONE
                ),
                occurred_at=datetime.now(timezone.utc).isoformat(),
            )
            state.attempts += 1
            state.misconception = misconception
            self._save_state(session_id, state)
            return replace(state)

    def next_hint(self, session_id: str, item_id: str) -> HintStage:
        with self._lock:
            state = self._state(session_id)
            stage = advance_hint(state.hint_stages.get(item_id, HintStage.NONE))
            state.hint_stages[item_id] = stage
            self._save_state(session_id, state)
            return stage

    def reset(self, session_id: str) -> None:
        with self._lock:
            previous = self._state(session_id)
            fresh = self._new_state(session_id)
            fresh.withdrawn_targets = set(previous.withdrawn_targets)
            fresh.challenge_digests = dict(previous.challenge_digests)
            fresh.state_version = previous.state_version
            self._save_state(session_id, fresh)

    def record_challenge(
        self,
        session_id: str,
        *,
        target_id: str,
        reason_digest: str,
        withdrawn: bool,
    ) -> int:
        with self._lock:
            state = self._state(session_id)
            changed = withdrawn and target_id not in state.withdrawn_targets
            if changed:
                state.withdrawn_targets.add(target_id)
                state.state_version += 1
            state.challenge_digests[target_id] = reason_digest
            self._save_state(session_id, state)
            return state.state_version


def _project_demo_for_session(store: DemoStore, session_id: str | None) -> DemoPayload:
    payload = sample_demo_payload()
    if session_id is None:
        return payload
    state = store.snapshot(session_id)
    claims = tuple(
        claim.model_copy(
            update={
                "status": "withdrawn",
                "planning_weight": 0.0,
                "withdrawn_by": state.challenge_digests.get(claim.claim_id),
            }
        )
        if claim.claim_id in state.withdrawn_targets
        else claim
        for claim in payload.assessment_claims
    )
    update: dict[str, Any] = {
        "assessment_claims": claims,
        "withdrawn_target_ids": tuple(sorted(state.withdrawn_targets)),
        "plan_revision": state.state_version,
    }
    if "claim_exam_frequency" in state.withdrawn_targets:
        update["next_activity"] = payload.next_activity.model_copy(
            update={
                "activity_id": "activity_graph_transfer",
                "title": "Read the motion from a velocity graph",
                "reason": (
                    "The unsupported assessment-frequency signal was removed. The revised plan now "
                    "uses the eligible graph transfer to test whether the sign relationship generalizes."
                ),
                "representation": "velocity graph + sign table",
                "target_p_correct": 0.61,
            }
        )
    projected = payload.model_copy(update=update)
    return projected.model_copy(update={"release_hash": demo_fixture_hash(projected)})


def _sample_proof_is_current(payload: DemoPayload) -> bool:
    return sample_release_is_publishable() and payload.proof_card.object_hash == candidate_hash(
        sample_candidate()
    )


def _require_sample_publication(payload: DemoPayload) -> None:
    if not _sample_proof_is_current(payload):
        raise HTTPException(
            status_code=503,
            detail="Verified learning object unavailable: publication evidence is missing or stale",
        )


def _bounded_interval(mean: float, lower: float, upper: float) -> tuple[float, float, float]:
    bounded_mean = min(0.92, max(0.42, mean))
    bounded_lower = min(bounded_mean, max(0.35, lower))
    bounded_upper = max(bounded_mean, min(0.97, upper))
    return bounded_mean, bounded_lower, bounded_upper


def _decision_candidates(
    state: SessionState,
    *,
    misconception: str | None,
) -> tuple[CandidateAction, ...]:
    estimate = BayesianLearningTwin().predict(state.twin, LEARNING_ITEM)
    assessment_signal_active = "claim_exam_frequency" not in state.withdrawn_targets
    contrast_success = _bounded_interval(
        estimate.mean + 0.08,
        estimate.lower_95 + 0.04,
        estimate.upper_95 + 0.04,
    )
    graph_success = _bounded_interval(
        estimate.mean - 0.02,
        estimate.lower_95,
        estimate.upper_95,
    )
    return (
        CandidateAction(
            activity_id="activity_sign_contrast",
            verified=True,
            current=True,
            prerequisite_ready=True,
            accessibility_ready=True,
            expected_delayed_gain=(0.69 if misconception else 0.42) if assessment_signal_active else 0.46,
            gain_uncertainty=min(1.0, estimate.epistemic_sd / 3),
            predicted_success=contrast_success[0],
            success_lower=contrast_success[1],
            success_upper=contrast_success[2],
            information_gain=0.71,
            cognitive_load=0.42,
            review_urgency=0.58 if assessment_signal_active else 0.18,
            assessment_value=0.72 if assessment_signal_active else 0.0,
            prerequisite_unlock=0.65 if assessment_signal_active else 0.35,
            misconception_relevance=(0.95 if misconception else 0.35) if assessment_signal_active else 0.7,
            representation_distance=0.38,
            pedagogical_reasons=(
                ("misconception_repair", "assessment_signal_active")
                if misconception and assessment_signal_active
                else ("review_due", "assessment_signal_active")
                if assessment_signal_active
                else ("misconception_repair", "assessment_signal_withdrawn")
            ),
        ),
        CandidateAction(
            activity_id="activity_graph_transfer",
            verified=True,
            current=True,
            prerequisite_ready=True,
            accessibility_ready=True,
            expected_delayed_gain=0.47 if assessment_signal_active else 0.57,
            gain_uncertainty=min(1.0, estimate.epistemic_sd / 2.5),
            predicted_success=graph_success[0],
            success_lower=graph_success[1],
            success_upper=graph_success[2],
            information_gain=0.63,
            cognitive_load=0.58,
            review_urgency=0.3 if assessment_signal_active else 0.56,
            assessment_value=0.61 if assessment_signal_active else 0.0,
            prerequisite_unlock=0.48,
            misconception_relevance=0.25,
            representation_distance=0.82,
            pedagogical_reasons=(
                ("transfer_probe",)
                if assessment_signal_active
                else ("transfer_probe", "assessment_signal_withdrawn")
            ),
        ),
        CandidateAction(
            activity_id="activity_accel_definition",
            verified=True,
            current=True,
            prerequisite_ready=True,
            accessibility_ready=True,
            expected_delayed_gain=0.34,
            gain_uncertainty=min(1.0, estimate.epistemic_sd / 2.5),
            predicted_success=_bounded_interval(
                estimate.mean + 0.05,
                estimate.lower_95 + 0.02,
                estimate.upper_95 + 0.02,
            )[0],
            success_lower=_bounded_interval(
                estimate.mean + 0.05,
                estimate.lower_95 + 0.02,
                estimate.upper_95 + 0.02,
            )[1],
            success_upper=_bounded_interval(
                estimate.mean + 0.05,
                estimate.lower_95 + 0.02,
                estimate.upper_95 + 0.02,
            )[2],
            information_gain=0.38,
            cognitive_load=0.31,
            review_urgency=0.22,
            assessment_value=0.3 if assessment_signal_active else 0.0,
            prerequisite_unlock=0.4,
            misconception_relevance=0.2,
            representation_distance=0.25,
            pedagogical_reasons=("prerequisite_consolidation",),
        ),
        CandidateAction(
            activity_id="activity_unverified",
            verified=False,
            current=True,
            prerequisite_ready=True,
            accessibility_ready=True,
            expected_delayed_gain=1.0,
            gain_uncertainty=0.05,
            predicted_success=0.7,
            success_lower=0.6,
            success_upper=0.8,
            information_gain=1.0,
            cognitive_load=0.2,
            review_urgency=1.0,
            assessment_value=1.0,
            prerequisite_unlock=1.0,
            misconception_relevance=1.0,
            representation_distance=1.0,
        ),
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    database = ProductDatabase(settings.database_path)
    signer = ProductSigner(settings.signing_key_path)
    store = DemoStore(settings.max_demo_sessions, database)
    decision_signing_key = Ed25519PrivateKey.generate()
    model_registry = default_model_registry(settings)
    require_full_model_digest = settings.local_model_verify_digest or settings.environment in {
        "production",
        "release",
    }
    model_router = ModelRouter(
        model_registry,
        verify_artifact_digests=require_full_model_digest,
    )
    production_like = settings.environment in {"production", "release"}
    if settings.mcp_enabled and production_like and not settings.mcp_token:
        raise RuntimeError("CHALKTRACE_MCP_TOKEN is required when MCP is enabled outside development")
    mcp_app = (
        build_mcp_server(challenge_store=store, max_sessions=settings.max_demo_sessions)
        .streamable_http_app()
        if settings.mcp_enabled
        else None
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        if mcp_app is None:
            yield
        else:
            async with mcp_app.router.lifespan_context(mcp_app):
                yield

    api = FastAPI(
        title="ChalkTrace API",
        version=__version__,
        description="Proof-carrying, course-grounded adaptive practice",
        lifespan=lifespan,
    )
    api.state.product_database = database
    api.state.product_signer = signer
    api.add_middleware(
        CORSMiddleware,
        allow_origins=(
            []
            if production_like
            else ["http://localhost:5173", "http://127.0.0.1:5173"]
        ),
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=[
            "content-type",
            "x-request-id",
            "x-chalktrace-build-token",
            "x-chalktrace-mcp-token",
        ],
    )

    @api.middleware("http")
    async def security_headers(request: Request, call_next: Any) -> Any:
        if request.url.path.startswith("/mcp") and settings.mcp_enabled and settings.mcp_token:
            supplied = request.headers.get("x-chalktrace-mcp-token")
            if supplied is None or not secrets.compare_digest(supplied, settings.mcp_token):
                return JSONResponse(
                    status_code=403,
                    content={"detail": "MCP authorization failed"},
                    headers={"Cache-Control": "no-store"},
                )
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; connect-src 'self'; font-src 'self'; object-src 'none'; "
            "base-uri 'none'; form-action 'self'; frame-ancestors 'none'; worker-src 'self'; "
            "manifest-src 'self'"
        )
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        safe_cacheable = request.method == "GET" and not request.query_params and request.url.path in {
            "/api/v1/demo",
            "/api/v1/proof-card/verify",
        }
        if request.url.path.startswith(("/api/", "/mcp", "/health")):
            response.headers["Cache-Control"] = (
                "public, max-age=0, must-revalidate" if safe_cacheable else "no-store"
            )
        return response

    def set_session_cookie(response: Response, token: str) -> None:
        response.set_cookie(
            "chalktrace_session",
            token,
            max_age=settings.session_ttl_hours * 3600,
            httponly=True,
            secure=production_like,
            samesite="strict",
            path="/",
        )

    def current_auth(
        chalktrace_session: str | None = Cookie(default=None, alias="chalktrace_session"),
    ) -> AuthContext:
        if not chalktrace_session:
            raise HTTPException(status_code=401, detail="Authentication required")
        context = database.auth_context(chalktrace_session)
        if context is None:
            raise HTTPException(status_code=401, detail="Session expired or invalid")
        return context

    @api.post("/api/v1/auth/register")
    def register(request: RegisterRequest, response: Response) -> dict[str, Any]:
        if "@" not in request.email or request.email.startswith("@") or request.email.endswith("@"):
            raise HTTPException(status_code=422, detail="Enter a valid email address")
        if bool(request.organization_name) == bool(request.invitation_code):
            raise HTTPException(
                status_code=422,
                detail="Provide either an organization name or an invitation code",
            )
        try:
            encoded = hash_password(request.password)
            if request.invitation_code:
                organization_id, user_id = database.create_invited_user(
                    email=request.email,
                    display_name=request.display_name,
                    password_hash=encoded,
                    code_digest=session_token_digest(request.invitation_code),
                )
            else:
                organization_id, user_id = database.create_owner(
                    organization_name=request.organization_name or "",
                    email=request.email,
                    display_name=request.display_name,
                    password_hash=encoded,
                )
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        token = new_session_token()
        database.create_session(
            token=token,
            user_id=user_id,
            organization_id=organization_id,
            ttl_hours=settings.session_ttl_hours,
        )
        set_session_cookie(response, token)
        context = database.auth_context(token)
        if context is None:
            raise HTTPException(status_code=500, detail="Account session could not be created")
        return context.model_dump(mode="json")

    @api.post("/api/v1/auth/login")
    def login(request: LoginRequest, response: Response) -> dict[str, Any]:
        credentials = database.credentials(request.email)
        if credentials is None or not verify_password(credentials["password_hash"], request.password):
            raise HTTPException(status_code=401, detail="Email or password is incorrect")
        membership = database.first_membership(
            str(credentials["user_id"]), request.organization_slug
        )
        if membership is None:
            raise HTTPException(status_code=403, detail="This account has no active organization")
        token = new_session_token()
        database.create_session(
            token=token,
            user_id=str(credentials["user_id"]),
            organization_id=str(membership["organization_id"]),
            ttl_hours=settings.session_ttl_hours,
        )
        set_session_cookie(response, token)
        context = database.auth_context(token)
        if context is None:
            raise HTTPException(status_code=500, detail="Account session could not be created")
        return context.model_dump(mode="json")

    @api.post("/api/v1/auth/logout")
    def logout(
        response: Response,
        chalktrace_session: str | None = Cookie(default=None, alias="chalktrace_session"),
    ) -> dict[str, str]:
        if chalktrace_session:
            database.delete_session(chalktrace_session)
        response.delete_cookie("chalktrace_session", path="/", samesite="strict")
        return {"status": "signed_out"}

    @api.get("/api/v1/auth/me")
    def auth_me(context: AuthContext = Depends(current_auth)) -> dict[str, Any]:
        return context.model_dump(mode="json")

    @api.post("/api/v1/invitations")
    def create_invitation(
        request: InvitationCreateRequest,
        context: AuthContext = Depends(current_auth),
    ) -> dict[str, Any]:
        code = new_session_token()[:32]
        expires_at = datetime.now(timezone.utc) + timedelta(hours=request.expires_in_hours)
        try:
            invitation_id = database.create_invitation(
                context,
                code_digest=session_token_digest(code),
                role=request.role,
                course_id=request.course_id,
                expires_at=expires_at.isoformat(),
                max_uses=request.max_uses,
            )
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return {
            "invitation_id": invitation_id,
            "code": code,
            "role": request.role,
            "course_id": request.course_id,
            "expires_at": expires_at.isoformat(),
            "max_uses": request.max_uses,
        }

    @api.post("/api/v1/invitations/accept")
    def accept_invitation(
        request: InvitationAcceptRequest,
        context: AuthContext = Depends(current_auth),
    ) -> dict[str, str]:
        try:
            organization_id = database.accept_invitation(
                user_id=context.user_id,
                code_digest=session_token_digest(request.code),
            )
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {"status": "accepted", "organization_id": organization_id}

    @api.get("/api/v1/courses")
    def list_courses(context: AuthContext = Depends(current_auth)) -> list[dict[str, Any]]:
        return database.list_courses(context)

    @api.post("/api/v1/courses")
    def create_course(
        request: CourseCreateRequest,
        context: AuthContext = Depends(current_auth),
    ) -> dict[str, Any]:
        try:
            return database.create_course(
                context, title=request.title, description=request.description
            )
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

    @api.get("/api/v1/courses/{course_id}")
    def get_course(
        course_id: str,
        context: AuthContext = Depends(current_auth),
    ) -> dict[str, Any]:
        try:
            return database.course(context, course_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.get("/api/v1/courses/{course_id}/sources")
    def course_sources(
        course_id: str,
        context: AuthContext = Depends(current_auth),
    ) -> list[dict[str, Any]]:
        try:
            return database.list_sources(context, course_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.post("/api/v1/courses/{course_id}/sources")
    async def upload_course_source(
        course_id: str,
        file: UploadFile = File(...),
        context: AuthContext = Depends(current_auth),
    ) -> dict[str, Any]:
        filename = (file.filename or "course-upload").replace("\\", "/").split("/")[-1]
        media_type = file.content_type
        data = await file.read(settings.upload_max_bytes + 1)
        await file.close()
        if len(data) > settings.upload_max_bytes:
            raise HTTPException(status_code=413, detail="The upload exceeds the configured size limit")
        try:
            documents = extract_course_upload(
                filename,
                data,
                media_type=media_type,
                max_unpacked_bytes=min(settings.upload_max_bytes * 4, 100 * 1024 * 1024),
            )
            spans = upload_to_source_spans(filename, documents)
            result = database.add_source_document(
                context,
                course_id=course_id,
                filename=filename,
                media_type=media_type or "application/octet-stream",
                content_hash=upload_hash(data),
                spans=[span.model_dump(mode="json") for span in spans],
            )
        except CourseExtractionError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {
            **result,
            "filename": filename,
            "resources_extracted": len(documents),
            "supported_formats": ["pdf", "imscc", "mbz", "zip", "qti/xml", "html", "text"],
        }

    @api.get("/api/v1/courses/{course_id}/drafts")
    def course_drafts(
        course_id: str,
        context: AuthContext = Depends(current_auth),
    ) -> list[dict[str, Any]]:
        try:
            return database.list_drafts(context, course_id)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.post("/api/v1/courses/{course_id}/drafts")
    async def create_course_draft(
        course_id: str,
        request: DraftCreateRequest,
        context: AuthContext = Depends(current_auth),
    ) -> dict[str, Any]:
        try:
            rows = database.source_spans(
                context,
                course_id,
                request.source_span_ids if request.source_span_ids else None,
            )
            if request.source_span_ids and len(rows) != len(set(request.source_span_ids)):
                raise ValueError("One or more selected source spans do not belong to this course")
            spans = spans_from_rows(rows[:8])
            if not spans:
                raise ValueError("Import at least one course source before drafting a lesson")
            generated = (
                await openai_lesson(settings, spans)
                if request.mode == "openai"
                else template_lesson(spans)
            )
            candidate, private_answer = build_candidate(
                generated,
                spans,
                lesson_id=f"lesson_{uuid.uuid4().hex}",
            )
            checks = course_checks(
                candidate,
                private_answer,
                spans,
                root=Path(__file__).resolve().parents[2],
            )
            return database.create_draft(
                context,
                course_id=course_id,
                candidate=candidate.model_dump(mode="json"),
                candidate_hash=candidate_hash(candidate.model_dump(mode="json")),
                private_answer=private_answer.model_dump(mode="json"),
                checks=[check.model_dump(mode="json") for check in checks],
                verification_policy=checks[0].verification_policy or "",
                model_id=generated.model_id,
                provider_response_id=generated.provider_response_id,
            )
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @api.post("/api/v1/courses/{course_id}/drafts/{draft_id}/review")
    def review_course_draft(
        course_id: str,
        draft_id: str,
        request: DraftReviewRequest,
        context: AuthContext = Depends(current_auth),
    ) -> dict[str, Any]:
        try:
            draft = database.draft(context, course_id, draft_id, include_private=True)
            candidate = CourseLessonCandidate.model_validate(draft["candidate"])
            private_answer = PrivateLessonAnswer.model_validate(draft["private_answer"])
            span_ids = tuple(binding.span_id for binding in candidate.source_bindings)
            spans = spans_from_rows(database.source_spans(context, course_id, span_ids))
            checks = course_checks(
                candidate,
                private_answer,
                spans,
                root=Path(__file__).resolve().parents[2],
                educator_approved=True,
            )
            return database.approve_draft(
                context,
                course_id=course_id,
                draft_id=draft_id,
                expected_choice_id=request.expected_choice_id,
                review_notes=request.notes,
                checks=[check.model_dump(mode="json") for check in checks],
            )
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @api.post("/api/v1/courses/{course_id}/drafts/{draft_id}/publish")
    def publish_course_draft(
        course_id: str,
        draft_id: str,
        context: AuthContext = Depends(current_auth),
    ) -> dict[str, Any]:
        try:
            database.require_course_role(context, course_id, {"owner"})
            draft = database.draft(context, course_id, draft_id, include_private=True)
            candidate = CourseLessonCandidate.model_validate(draft["candidate"])
            private_answer = PrivateLessonAnswer.model_validate(draft["private_answer"])
            span_ids = tuple(binding.span_id for binding in candidate.source_bindings)
            spans = spans_from_rows(database.source_spans(context, course_id, span_ids))
            checks = course_checks(
                candidate,
                private_answer,
                spans,
                root=Path(__file__).resolve().parents[2],
                educator_approved=draft["status"] == "approved",
            )
            decision = publishable_decision(candidate, checks)
            if not decision.publishable:
                raise ValueError(f"Publication gate rejected the exact candidate: {decision.code}")
            proof = create_course_proof(
                candidate=candidate,
                checks=checks,
                sources=spans,
                private_key=signer.private_key,
                key_id=signer.key_id,
                model_id=draft.get("model_id"),
                provider_response_id=draft.get("provider_response_id"),
            )
            return database.publish_draft(
                context,
                course_id=course_id,
                draft_id=draft_id,
                candidate=candidate.model_dump(mode="json"),
                object_hash=decision.object_hash,
                proof=proof.model_dump(mode="json"),
            )
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @api.get("/api/v1/courses/{course_id}/lessons")
    def course_lessons(
        course_id: str,
        context: AuthContext = Depends(current_auth),
    ) -> list[dict[str, Any]]:
        try:
            return database.list_published(context, course_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.get("/api/v1/courses/{course_id}/lessons/{lesson_id}/verify")
    def verify_published_course_lesson(
        course_id: str,
        lesson_id: str,
        context: AuthContext = Depends(current_auth),
    ) -> dict[str, Any]:
        try:
            lesson = database.published_lesson(context, course_id, lesson_id)
            candidate = CourseLessonCandidate.model_validate(lesson["candidate"])
            card = ProofCard.model_validate(lesson["proof_card"])
            valid = verify_course_proof(
                card=card,
                candidate=candidate,
                trusted_public_key=signer.public_key,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return {
            "valid": valid,
            "object_hash": card.object_hash,
            "proof_id": card.proof_id,
            "key_id": card.attestation.key_id if card.attestation else None,
        }

    @api.post("/api/v1/courses/{course_id}/lessons/{lesson_id}/attempts")
    def submit_published_attempt(
        course_id: str,
        lesson_id: str,
        request: PublishedAttemptRequest,
        context: AuthContext = Depends(current_auth),
    ) -> dict[str, Any]:
        try:
            lesson = database.published_lesson(context, course_id, lesson_id)
            candidate = CourseLessonCandidate.model_validate(lesson["candidate"])
            if request.choice_id not in {choice.choice_id for choice in candidate.choices}:
                raise ValueError("Choice does not belong to this lesson")
            private_answer = database.private_answer_for_published(context, course_id, lesson_id)
            correct = request.choice_id == private_answer["correct_choice_id"]
            database.record_attempt(
                context,
                published_lesson_id=lesson_id,
                submitted_choice_id=request.choice_id,
                correct=correct,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {
            "correct": correct,
            "feedback": (
                "Your selection is directly supported by the cited course evidence."
                if correct
                else "That selection is not the source-bound answer. Compare the choices with the cited evidence and try again."
            ),
        }

    @api.post("/api/v1/courses/{course_id}/lessons/{lesson_id}/challenges")
    def challenge_published_lesson(
        course_id: str,
        lesson_id: str,
        request: ProductChallengeRequest,
        context: AuthContext = Depends(current_auth),
    ) -> dict[str, Any]:
        try:
            return database.create_challenge(
                context,
                course_id=course_id,
                target_id=lesson_id,
                reason_digest=candidate_hash(request.reason.strip()),
                reason_text=request.reason,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.get("/api/v1/courses/{course_id}/challenges")
    def course_challenges(
        course_id: str,
        context: AuthContext = Depends(current_auth),
    ) -> list[dict[str, Any]]:
        try:
            return database.list_challenges(context, course_id)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @api.post("/api/v1/courses/{course_id}/challenges/{challenge_id}/resolve")
    def resolve_course_challenge(
        course_id: str,
        challenge_id: str,
        request: ChallengeResolutionRequest,
        context: AuthContext = Depends(current_auth),
    ) -> dict[str, Any]:
        try:
            return database.resolve_challenge(
                context,
                course_id=course_id,
                challenge_id=challenge_id,
                outcome=request.outcome,
                resolution=request.resolution,
            )
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @api.get("/health")
    def health() -> dict[str, Any]:
        payload = sample_demo_payload()
        return {
            "status": "ok",
            "version": __version__,
            "environment": settings.environment,
            "proof_attested": _sample_proof_is_current(payload),
            "live_openai_configured": bool(settings.openai_api_key),
            "live_build_enabled": settings.live_build_enabled,
        }

    @api.get("/api/v1/demo")
    def demo(
        session_id: str | None = Query(default=None, min_length=8, max_length=100),
    ) -> dict[str, Any]:
        payload = _project_demo_for_session(store, session_id)
        _require_sample_publication(payload)
        assert_public_payload_has_no_key(payload)
        return payload.model_dump(mode="json")

    @api.get("/api/v1/model-plane")
    def model_plane() -> dict[str, Any]:
        spec = model_registry.get(settings.local_low_resource_model_id)
        runtime = probe_openai_compatible_runtime(
            settings.local_openai_base_url,
            expected_model=spec.provider_model,
            api_key=settings.local_openai_api_key,
        )
        request = ModelRouteRequest(
            task=RouteTask.LESSON_BUILD,
            required_capabilities=frozenset(
                {Capability.TEXT_GENERATION, Capability.STRUCTURED_OUTPUT}
            ),
            privacy_mode=PrivacyMode.LOCAL_ONLY,
            hardware=HardwareProfile(profile_id="edge-8gb", ram_gb=8),
            minimum_qualification=Qualification.PROVISIONAL,
            preferred_model_id=settings.local_low_resource_model_id,
            unhealthy_model_ids=(
                frozenset() if runtime.ready else frozenset({spec.model_id})
            ),
        )
        route = None
        elimination: tuple[dict[str, Any], ...] = ()
        try:
            route = model_router.route(request)
        except RouteUnavailableError as exc:
            elimination = tuple(item.model_dump(mode="json") for item in exc.eliminated)
        diagnostic = model_registry.artifact_diagnostic(
            settings.local_low_resource_model_id,
            verify_digest=require_full_model_digest,
        )
        return {
            "schema_version": "model-plane-status.v1",
            "processing_label": "Local model ready" if route else "Local model unavailable",
            "route_available": route is not None,
            "artifact_route_available": diagnostic.usable,
            "privacy_mode": request.privacy_mode.value,
            "selected_model_id": route.selected_model_id if route else None,
            "configured_model_id": settings.local_low_resource_model_id,
            "provider": spec.provider.value,
            "hardware_profile": "edge-8gb",
            "capabilities": sorted(capability.value for capability in spec.capabilities),
            "reason_codes": route.reason_codes if route else ("route_unavailable",),
            "eliminated": elimination,
            "artifact": {
                "status": diagnostic.status,
                "exists": diagnostic.exists,
                "size_matches": diagnostic.size_matches,
                "digest_checked": diagnostic.digest_checked,
                "digest_matches": diagnostic.digest_matches,
                "expected_sha256": spec.artifact.sha256 if spec.artifact else None,
            },
            "runtime": runtime.model_dump(mode="json"),
            "reasoning_trace_policy": "disabled_and_fail_closed",
            "qualification": "provisional",
            "authority": "candidate_generation_only",
        }

    @api.get("/api/v1/evidence/search")
    def evidence_search(
        query: str = Query(min_length=2, max_length=1000),
    ) -> dict[str, Any]:
        result = fuse_evidence(RetrievalInput(query=query, sources=sample_sources()))
        return result.model_dump(mode="json")

    @api.post("/api/v1/teach-back")
    def teach_back(request: TeachBackRequest) -> dict[str, Any]:
        result = analyze_teach_back(
            TeachBackInput(
                submission_id=f"teach_{uuid.uuid4().hex[:12]}",
                media_kind=request.media_kind,
                derived_text=request.derived_text,
                derived_at=datetime.now(timezone.utc).isoformat(),
                processor=ProcessorEvidence(
                    processor_id="deterministic-claim-baseline",
                    processor_version="1.0.0",
                    local=True,
                    confidence=1,
                ),
            ),
            sources=sample_sources(),
            misconception_rules=(
                MisconceptionRule(
                    misconception_id="mis_negative_accel_means_slower",
                    required_terms=frozenset({"negative", "acceleration", "slowing"}),
                    socratic_question=(
                        "What is the velocity direction, and how does it compare with acceleration?"
                    ),
                ),
            ),
        )
        payload = result.model_dump(mode="json")
        payload["learner_pseudonym"] = _learner_pseudonym(request.session_id)
        return payload

    @api.get("/api/v1/educator/course-audit")
    def educator_course_audit() -> dict[str, Any]:
        result = audit_course(
            sample_course_graph(),
            changed_source_ids=("src_quiz_feedback_02",),
        )
        return result.model_dump(mode="json")

    @api.get("/api/v1/transparency/checkpoint")
    def transparency_checkpoint() -> dict[str, Any]:
        events = sample_transparency_log()
        checkpoint = create_checkpoint(
            events,
            created_at="2026-07-14T12:11:00Z",
            private_key=decision_signing_key,
            key_id="chalktrace-session-transparency-v1",
        )
        proof = inclusion_proof(events, len(events) - 1)
        return {
            "events": tuple(event.model_dump(mode="json") for event in events),
            "checkpoint": checkpoint.model_dump(mode="json"),
            "inclusion_proof": proof.model_dump(mode="json"),
            "checkpoint_valid": verify_checkpoint(checkpoint),
            "inclusion_valid": verify_inclusion(proof),
        }

    @api.post("/api/v1/demo/reset")
    def reset(request: ResetRequest) -> dict[str, str]:
        store.reset(request.session_id)
        return {"status": "reset"}

    @api.post("/api/v1/attempts")
    def attempt(request: AttemptRequest) -> dict[str, Any]:
        _require_sample_publication(sample_demo_payload())
        if store.is_withdrawn(request.session_id, request.item_id):
            raise HTTPException(status_code=410, detail="This learning object was withdrawn")
        grader = PRIVATE_GRADER.get(request.item_id)
        spec = LESSON_BY_ITEM.get(request.item_id)
        if grader is None or spec is None:
            raise HTTPException(status_code=404, detail="Unknown or withdrawn item")
        public_choices = {choice.choice_id for choice in lesson_item(spec).choices}
        if request.choice_id not in public_choices:
            raise HTTPException(status_code=422, detail="Choice is not part of this item version")
        correct = request.choice_id == grader["correct_choice_id"]
        misconception = grader["misconceptions"].get(request.choice_id)
        prior_stage = store.hint_stage(request.session_id, request.item_id)
        state = store.record_attempt(
            request.session_id,
            item_id=request.item_id,
            correct=correct,
            misconception=misconception,
        )
        learning_item = LEARNING_ITEMS[request.item_id]
        estimate = BayesianLearningTwin().predict(state.twin, learning_item)
        decision_card = choose_action(
            _decision_candidates(state, misconception=misconception),
            decision_id=f"decision_{uuid.uuid4().hex[:12]}",
            learner_pseudonym=_learner_pseudonym(request.session_id),
            occurred_at=datetime.now(timezone.utc).isoformat(),
            twin_snapshot_hash=_twin_hash(state.twin),
            seed=9921,
            mode=PolicyMode.DETERMINISTIC,
        )
        signed_decision = sign_decision_card(
            decision_card,
            decision_signing_key,
            key_id="chalktrace-session-decision-v1",
        )
        selected_action = next(
            candidate
            for candidate in signed_decision.alternatives
            if candidate.activity_id == signed_decision.selected_activity_id
        )
        if correct:
            feedback = "Correct—your reasoning used the relationship between both signed quantities."
            label = "unaided_correct" if prior_stage is HintStage.NONE else "assisted_correct"
        elif misconception in MISCONCEPTION_FEEDBACK:
            feedback = MISCONCEPTION_FEEDBACK[misconception]
            label = "productive_error"
        else:
            feedback = "That prediction does not match the motion model. Compare the two directions and retry."
            label = "unclassified_error"
        return {
            "attempt_id": f"attempt_{uuid.uuid4().hex[:12]}",
            "correct": correct,
            "label": label,
            "feedback": feedback,
            "misconception_id": misconception,
            "misconception_evidence": (
                misconception_evidence(misconception) if misconception else None
            ),
            "next_activity_id": signed_decision.selected_activity_id,
            "decision_trace": {
                "policy_version": signed_decision.policy_version,
                "reason_codes": signed_decision.selected_reason_codes,
                "eligible_count": sum(candidate.eligible for candidate in signed_decision.alternatives),
                "predicted_p_correct": selected_action.predicted_success,
                "explanation": signed_decision.learner_explanation,
            },
            "learning_twin": {
                "estimator": state.twin.estimator,
                "objective_id": learning_item.loadings[0].objective_id,
                "probability": estimate.model_dump(mode="json"),
                "observations": next(
                    objective.observations
                    for objective in state.twin.objectives
                    if objective.objective_id == learning_item.loadings[0].objective_id
                ),
                "authority": "estimate_only",
            },
            "decision_card": signed_decision.model_dump(mode="json"),
        }

    @api.post("/api/v1/hints/next")
    def hint(request: HintRequest) -> dict[str, Any]:
        _require_sample_publication(sample_demo_payload())
        if store.is_withdrawn(request.session_id, request.item_id):
            raise HTTPException(status_code=410, detail="This exact item version was withdrawn")
        if request.item_id not in PRIVATE_GRADER:
            raise HTTPException(status_code=404, detail="Unknown or withdrawn item")
        try:
            next_stage = store.next_hint(request.session_id, request.item_id)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {
            "stage": next_stage.value,
            "content": hint_copy_for(request.item_id)[next_stage],
            "answer_may_be_revealed": next_stage
            in {HintStage.WORKED_SOLUTION, HintStage.REFLECTION, HintStage.FRESH_TRANSFER},
        }

    @api.post("/api/v1/challenges")
    def challenge(request: ChallengeRequest) -> dict[str, Any]:
        known_targets = {"claim_exam_frequency", *LESSON_BY_ITEM}
        if request.target_id not in known_targets:
            raise HTTPException(status_code=404, detail="Challenge target not found")
        reason_digest = candidate_hash(request.reason.strip())
        if request.target_id == "claim_exam_frequency":
            claim = next(
                claim
                for claim in sample_demo_payload().assessment_claims
                if claim.claim_id == request.target_id
            )
            frozen_hash = candidate_hash(claim.model_dump(mode="json"))
            scope = challenge_scope_check(
                target_id=request.target_id,
                reason=request.reason,
                frozen_object_hash=frozen_hash,
            )
            check_results = (
                verify_assessment_claim(claim, sample_sources())
                if scope.status is CheckStatus.PASS
                else (scope,)
            )
            frequency_supported = bool(check_results) and all(
                check.status is CheckStatus.PASS for check in check_results
            )
            escalated = scope.status is not CheckStatus.PASS
            outcome = ChallengeOutcome(
                challenge_id=f"challenge_{uuid.uuid4().hex[:12]}",
                target_id=request.target_id,
                status="escalated" if escalated else "upheld" if frequency_supported else "withdrawn",
                headline=(
                    "Challenge queued for human review"
                    if escalated
                    else "Source support found"
                    if frequency_supported
                    else "Challenge confirmed: claim withdrawn"
                ),
                explanation=(
                    "The submitted reason does not map to a bounded verifier, so the claim remains unchanged pending review."
                    if escalated
                    else "The exact cited source spans state the assessment identity and recurrence claim."
                    if frequency_supported
                    else "The cited quiz supports a misconception but not the named assessment or its frequency. "
                    "The estimate was removed from future plans; the verified physics item remains valid."
                ),
                checks_run=tuple(check.name for check in check_results),
                check_results=check_results,
                affected_objects=("assessment_blueprint.v1", "next_activity_rationale.v2"),
                cache_revoked=not escalated and not frequency_supported,
                reason_digest=reason_digest,
                frozen_object_hash=frozen_hash,
                state_version=1,
                revoked_cache_paths=("/api/v1/demo",) if not escalated and not frequency_supported else (),
                dependency_changes=(
                    "assessment-frequency planning weight: 0.18 -> 0.00",
                    "selected next activity: sign contrast -> velocity-graph transfer",
                    "next-activity rationale rebuilt without the unsupported estimate",
                )
                if not escalated and not frequency_supported
                else (),
            )
        else:
            challenged_spec = LESSON_BY_ITEM[request.target_id]
            frozen_hash = candidate_hash(lesson_candidate(challenged_spec))
            scope = challenge_scope_check(
                target_id=request.target_id,
                reason=request.reason,
                frozen_object_hash=frozen_hash,
            )
            item_checks = tuple(
                check
                for check in lesson_checks(challenged_spec)
                if check.name in {"source_support", "executable_correctness", "adversarial_solve"}
            )
            check_results = item_checks if scope.status is CheckStatus.PASS else (scope,)
            escalated = scope.status is not CheckStatus.PASS
            upheld = bool(check_results) and all(
                check.status is CheckStatus.PASS for check in check_results
            )
            outcome = ChallengeOutcome(
                challenge_id=f"challenge_{uuid.uuid4().hex[:12]}",
                target_id=request.target_id,
                status="escalated" if escalated else "upheld" if upheld else "withdrawn",
                headline=(
                    "Challenge queued for human review"
                    if escalated
                    else "Proof upheld"
                    if upheld
                    else "Challenge confirmed: item withdrawn"
                ),
                explanation=(
                    "The submitted reason does not map to a bounded verifier, so the item remains unchanged pending review."
                    if escalated
                    else "Current source, executable, and adversarial checks support the exact learning object."
                    if upheld
                    else "A required deterministic check failed, so the exact item was withdrawn."
                ),
                checks_run=tuple(check.name for check in check_results),
                check_results=check_results,
                affected_objects=(request.target_id,),
                cache_revoked=not escalated and not upheld,
                reason_digest=reason_digest,
                frozen_object_hash=frozen_hash,
                state_version=1,
                revoked_cache_paths=("/api/v1/demo",) if not escalated and not upheld else (),
                dependency_changes=("item removed from session delivery",) if not escalated and not upheld else (),
            )
        state_version = store.record_challenge(
            request.session_id,
            target_id=request.target_id,
            reason_digest=reason_digest,
            withdrawn=outcome.status == "withdrawn",
        )
        outcome = outcome.model_copy(update={"state_version": state_version})
        return outcome.model_dump(mode="json")

    @api.get("/api/v1/proof-card/verify")
    def verify_card() -> dict[str, Any]:
        payload = sample_demo_payload()
        card = payload.proof_card
        release_valid = _sample_proof_is_current(payload)
        return {
            "proof_id": card.proof_id,
            "object_hash": card.object_hash,
            "verification_policy": card.verification_policy,
            "valid": release_valid,
            "algorithm": card.attestation.algorithm if card.attestation else None,
            "key_id": card.attestation.key_id if card.attestation else None,
            "lessons": [
                {
                    "lesson_id": lesson.lesson_id,
                    "proof_id": lesson.proof_card.proof_id,
                    "object_hash": lesson.proof_card.object_hash,
                    "verification_policy": lesson.proof_card.verification_policy,
                    "valid": release_valid,
                    "algorithm": (
                        lesson.proof_card.attestation.algorithm
                        if lesson.proof_card.attestation
                        else None
                    ),
                    "key_id": (
                        lesson.proof_card.attestation.key_id
                        if lesson.proof_card.attestation
                        else None
                    ),
                }
                for lesson in payload.lessons
            ],
        }

    @api.post("/api/v1/build/live")
    async def live_build(
        _: LiveBuildRequest,
        build_token: str | None = Header(default=None, alias="X-ChalkTrace-Build-Token"),
    ) -> dict[str, Any]:
        if not settings.live_build_enabled:
            raise HTTPException(status_code=404, detail="Live build route is disabled")
        if not settings.openai_api_key:
            raise HTTPException(
                status_code=503,
                detail="Live course generation requires OPENAI_API_KEY; the verified workspace remains available.",
            )
        if not settings.live_build_token:
            raise HTTPException(status_code=503, detail="Live build token is not configured")
        if build_token is None or not secrets.compare_digest(build_token, settings.live_build_token):
            raise HTTPException(status_code=403, detail="Live build authorization failed")
        gateway = OpenAIGateway(settings)
        try:
            trace = await gateway.propose_lesson(sample_sources())
        except OpenAIGatewayError as exc:
            status_code = 504 if exc.code == "provider_timeout" else 502
            raise HTTPException(
                status_code=status_code,
                detail={"code": exc.code, "message": str(exc)},
            ) from exc
        return {
            "status": "candidate_only",
            "publishable": False,
            "message": "GPT-5.6 created a typed candidate. Verification is required before publication.",
            **trace.model_dump(mode="json"),
        }

    if mcp_app is not None:
        @api.api_route("/mcp", methods=["GET", "POST", "DELETE"], include_in_schema=False)
        def mcp_canonical_path() -> RedirectResponse:
            return RedirectResponse(url="/mcp/", status_code=307)

        api.mount("/mcp", mcp_app, name="mcp")
    else:
        @api.api_route(
            "/mcp{rest:path}",
            methods=["GET", "POST", "DELETE"],
            include_in_schema=False,
        )
        def mcp_disabled(rest: str) -> None:
            del rest
            raise HTTPException(status_code=404, detail="MCP is disabled")

    web_dist = Path(__file__).resolve().parents[2] / "apps" / "web" / "dist"
    if web_dist.exists():
        assets = web_dist / "assets"
        if assets.exists():
            api.mount("/assets", StaticFiles(directory=assets), name="assets")

        @api.get("/{full_path:path}", include_in_schema=False)
        def spa(full_path: str) -> FileResponse:
            requested = (web_dist / full_path).resolve()
            if requested.is_file() and web_dist.resolve() in requested.parents:
                return FileResponse(requested)
            return FileResponse(web_dist / "index.html")

    return api


app = create_app()
