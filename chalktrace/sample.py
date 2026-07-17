from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal, TypedDict

from chalktrace.cegis import (
    CandidateVersion,
    Counterexample,
    VerificationReport,
    VerificationRound,
    create_candidate,
    run_verification_round,
)
from chalktrace.contracts.models import (
    Activity,
    AssessmentClaim,
    CheckResult,
    CheckStatus,
    Choice,
    Concept,
    DemoPayload,
    ItemPublic,
    LessonRelease,
    ProofCard,
    Rejection,
    SourceBinding,
    SourceSpan,
)
from chalktrace.domain import verify_motion_sign_properties
from chalktrace.pedagogy import HintStage
from chalktrace.verification.gate import (
    DEFAULT_VERIFICATION_POLICY,
    bind_check,
    candidate_hash,
)
from chalktrace.verification.proof import verify_proof_bundle

ROOT = Path(__file__).resolve().parent.parent


def _sha(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


SOURCE_TEXTS = (
    (
        "src_lecture_03_p4",
        "Lecture 3 — Motion in One Dimension",
        "Lecture 3, “Signed velocity and acceleration”",
        "Acceleration describes how velocity changes. Velocity and acceleration are signed; an object speeds up when they share a sign and slows down when their signs differ.",
    ),
    (
        "src_notes_sign_table",
        "Maya's sign-table note",
        "Image region: velocity/acceleration row",
        "v < 0 and a < 0: magnitude of velocity grows. The object moves left and speeds up.",
    ),
    (
        "src_quiz_feedback_02",
        "Quiz 2 feedback",
        "Quiz 2, Question 3 feedback",
        "Do not equate negative acceleration with slowing down. Compare the directions of velocity and acceleration.",
    ),
)

NASA_BGA_URL = "https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/newtons-laws-of-motion/"
NASA_BGA_LICENSE = "Public domain — U.S. government work (17 U.S.C. § 105)"

REAL_SOURCE_TEXTS = (
    (
        "nasa_bga_newton_accel_def",
        "NASA Beginner's Guide to Aeronautics — Newton's Laws of Motion",
        "Second law: definition of acceleration",
        "The change in velocity divided by the change in time is the definition of the acceleration a.",
    ),
    (
        "nasa_bga_newton_vectors",
        "NASA Beginner's Guide to Aeronautics — Newton's Laws of Motion",
        "Vector quantities in the laws of motion",
        "The velocity, force, acceleration, and momentum have both a magnitude and a direction associated with them.",
    ),
)


HINT_COPY: dict[HintStage, str] = {
    HintStage.ORIENT: "Track the sign of velocity and acceleration separately before predicting speed.",
    HintStage.PRINCIPLE: (
        "Speed changes according to whether velocity and acceleration point together or apart."
    ),
    HintStage.NEXT_STEP: (
        "Write the velocity sign first, then place the acceleration sign beside it and compare them."
    ),
    HintStage.WORKED_SOLUTION: (
        "Here v = −4 m/s and a = −2 m/s². Their signs match, so |v| grows during the interval."
    ),
    HintStage.REFLECTION: "Which comparison—not the word ‘negative’—decided the speed change?",
    HintStage.FRESH_TRANSFER: "Try the new graph item without reopening this solution.",
}

GRAPH_HINT_COPY: dict[HintStage, str] = {
    HintStage.ORIENT: "Read the graph's vertical value first: it is the velocity itself at each moment.",
    HintStage.PRINCIPLE: (
        "A velocity–time graph shows direction through the sign of the value and speed change "
        "through whether that value moves toward or away from zero."
    ),
    HintStage.NEXT_STEP: (
        "Check whether the line crosses the time axis anywhere inside the interval before "
        "deciding on a direction."
    ),
    HintStage.WORKED_SOLUTION: (
        "Here the value falls from 6 to 2 m/s and never reaches zero, so the cart keeps moving "
        "forward while its speed drops."
    ),
    HintStage.REFLECTION: "Which graph feature—value or slope—told you the direction of motion?",
    HintStage.FRESH_TRANSFER: "Try the acceleration-definition item using a table instead of a graph.",
}

ACCEL_HINT_COPY: dict[HintStage, str] = {
    HintStage.ORIENT: "Write down the starting and ending velocities with their signs before computing.",
    HintStage.PRINCIPLE: (
        "Acceleration is the change in velocity divided by the change in time—signs included."
    ),
    HintStage.NEXT_STEP: (
        "Subtract the initial velocity from the final velocity first; only then divide by the "
        "elapsed time."
    ),
    HintStage.WORKED_SOLUTION: (
        "Δv = (−8) − (−4) = −4 m/s over 2 s, so a = −2 m/s²; the sign records direction, not "
        "“slowing down.”"
    ),
    HintStage.REFLECTION: "What would a positive result have said about the directions involved?",
    HintStage.FRESH_TRANSFER: "Try the graph item and read Δv/Δt off the slope instead.",
}


@dataclass(frozen=True)
class LessonSpec:
    """One released lesson: its public item, executable artifact, and verification recipe."""

    lesson_id: str
    activity_id: str
    title: str
    subtitle: str
    duration_min: int
    concept_id: str
    proof_id: str
    claim_ids: tuple[str, ...]
    item_id: str
    objective_id: str
    prompt: str
    choices: tuple[tuple[str, str], ...]
    source_span_ids: tuple[str, ...]
    required_source_phrases: tuple[tuple[str, str], ...]
    seed: int
    initial_velocity: int
    acceleration: int
    duration: int
    oracle: Literal["sign_alignment", "graph_reading", "delta_v_over_delta_t"]
    correct_fragment: str
    hint_copy: dict[HintStage, str]
    forbidden_early_hints: tuple[str, ...]
    bind_all_sources: bool = False


LESSONS: tuple[LessonSpec, ...] = (
    LessonSpec(
        lesson_id="lesson_sign_contrast",
        activity_id="activity_sign_contrast",
        title="When negative acceleration speeds you up",
        subtitle="Compare velocity and acceleration signs across motion, graph, and symbolic representations.",
        duration_min=8,
        concept_id="con_sign_reasoning",
        proof_id="proof_motion_sign_v3",
        claim_ids=("claim_sign_alignment", "claim_speed_change", "claim_course_convention"),
        item_id="item_motion_sign_accepted_v3",
        objective_id="obj_reason_about_sign",
        prompt=(
            "A cart is moving left at 4 m/s. Its acceleration is 2 m/s² to the left. "
            "What happens to its speed during the next second?"
        ),
        choices=(
            ("c_slow", "It decreases because acceleration is negative."),
            ("c_speed_up", "It increases because velocity and acceleration align."),
            ("c_reverse", "The cart immediately reverses direction."),
            ("c_constant", "It stays constant because both values are signed."),
        ),
        source_span_ids=(
            "src_lecture_03_p4",
            "src_notes_sign_table",
            "nasa_bga_newton_accel_def",
            "nasa_bga_newton_vectors",
        ),
        required_source_phrases=(
            ("src_lecture_03_p4", "share a sign"),
            ("src_notes_sign_table", "magnitude of velocity grows"),
            ("nasa_bga_newton_accel_def", "change in velocity divided by the change in time"),
            ("nasa_bga_newton_vectors", "magnitude"),
            ("nasa_bga_newton_vectors", "direction"),
        ),
        seed=18472,
        initial_velocity=-4,
        acceleration=-2,
        duration=3,
        oracle="sign_alignment",
        correct_fragment="increases",
        hint_copy=HINT_COPY,
        forbidden_early_hints=("it increases", "|v| grows", "their signs match, so"),
        bind_all_sources=True,
    ),
    LessonSpec(
        lesson_id="lesson_graph_transfer",
        activity_id="activity_graph_transfer",
        title="Read the motion from a velocity graph",
        subtitle="Translate between a velocity–time graph and the motion it actually describes.",
        duration_min=7,
        concept_id="con_graphs",
        proof_id="proof_graph_transfer_v1",
        claim_ids=("claim_graph_value_gives_direction", "claim_no_reversal_in_window"),
        item_id="item_graph_transfer_accepted_v1",
        objective_id="obj_read_velocity_graph",
        prompt=(
            "A cart's velocity–time graph starts at +6 m/s and falls in a straight line to "
            "+2 m/s at t = 2 s. What does the cart do during these two seconds?"
        ),
        choices=(
            ("c_forward_slowing", "It keeps moving forward while slowing down."),
            ("c_backward", "It moves backward, because the graph slopes downward."),
            ("c_reverses", "It stops and reverses direction before t = 2 s."),
            ("c_constant_speed", "Its speed stays constant, because the slope is constant."),
        ),
        source_span_ids=("src_lecture_03_p4", "nasa_bga_newton_vectors"),
        required_source_phrases=(
            ("src_lecture_03_p4", "slows down when their signs differ"),
            ("nasa_bga_newton_vectors", "magnitude and a direction"),
        ),
        seed=20117,
        initial_velocity=6,
        acceleration=-2,
        duration=2,
        oracle="graph_reading",
        correct_fragment="keeps moving forward",
        hint_copy=GRAPH_HINT_COPY,
        forbidden_early_hints=("keeps moving forward", "never reaches zero", "forward while slowing"),
    ),
    LessonSpec(
        lesson_id="lesson_accel_definition",
        activity_id="activity_accel_definition",
        title="Acceleration is a change in velocity",
        subtitle="Compute Δv/Δt with signs, straight from the bundled NASA course source.",
        duration_min=6,
        concept_id="con_acceleration",
        proof_id="proof_accel_definition_v1",
        claim_ids=("claim_delta_v_over_delta_t", "claim_sign_records_direction"),
        item_id="item_accel_definition_accepted_v1",
        objective_id="obj_apply_accel_definition",
        prompt=(
            "A cart's velocity changes from −4 m/s to −8 m/s during a 2-second interval. "
            "What is its acceleration?"
        ),
        choices=(
            ("c_neg_two", "−2 m/s², because acceleration is the change in velocity divided by the change in time."),
            ("c_pos_two", "+2 m/s², because the cart's speed is increasing."),
            ("c_neg_four", "−4 m/s², because the final velocity is −8 m/s over 2 seconds."),
            ("c_zero", "0 m/s², because the cart never changes direction."),
        ),
        source_span_ids=("nasa_bga_newton_accel_def", "nasa_bga_newton_vectors", "src_lecture_03_p4"),
        required_source_phrases=(
            ("nasa_bga_newton_accel_def", "change in velocity divided by the change in time"),
            ("nasa_bga_newton_vectors", "magnitude and a direction"),
        ),
        seed=20493,
        initial_velocity=-4,
        acceleration=-2,
        duration=2,
        oracle="delta_v_over_delta_t",
        correct_fragment="−2 m/s²",
        hint_copy=ACCEL_HINT_COPY,
        forbidden_early_hints=("−2 m/s²", "a = −2"),
    ),
)

LESSON_BY_ITEM: dict[str, LessonSpec] = {spec.item_id: spec for spec in LESSONS}
LESSON_BY_ID: dict[str, LessonSpec] = {spec.lesson_id: spec for spec in LESSONS}
HINT_COPY_BY_ITEM: dict[str, dict[HintStage, str]] = {
    spec.item_id: spec.hint_copy for spec in LESSONS
}


def hint_copy_for(item_id: str) -> dict[HintStage, str]:
    return HINT_COPY_BY_ITEM.get(item_id, HINT_COPY)


def lesson_item(spec: LessonSpec) -> ItemPublic:
    return ItemPublic(
        item_id=spec.item_id,
        objective_id=spec.objective_id,
        prompt=spec.prompt,
        choices=tuple(Choice(choice_id=choice_id, text=text) for choice_id, text in spec.choices),
        source_span_ids=spec.source_span_ids,
    )


def lesson_artifact(spec: LessonSpec) -> dict[str, object]:
    return {
        "type": "motion-sign-explorer.v1",
        "seed": spec.seed,
        "initial_velocity": spec.initial_velocity,
        "acceleration": spec.acceleration,
        "duration": spec.duration,
        "parameter_domain": {"velocity": [-8, 8], "acceleration": [-4, 4]},
        "representations": ["motion_track", "velocity_time_plot", "sign_table"],
    }


def lesson_candidate(spec: LessonSpec) -> dict[str, object]:
    return {
        "schema_version": "learning-object.v1",
        "item": lesson_item(spec).model_dump(mode="json"),
        "artifact": lesson_artifact(spec),
    }


def sample_sources() -> tuple[SourceSpan, ...]:
    synthetic = tuple(
        SourceSpan(
            span_id=span_id,
            document_title=title,
            locator=locator,
            text=text,
            confidence=0.94 if span_id == "src_notes_sign_table" else 0.99,
            media_type="image/svg+xml" if span_id == "src_notes_sign_table" else "text/markdown",
            content_hash=_sha(text),
            preview_url="/sample/sign-table.svg" if span_id == "src_notes_sign_table" else None,
        )
        for span_id, title, locator, text in SOURCE_TEXTS
    )
    real = tuple(
        SourceSpan(
            span_id=span_id,
            document_title=title,
            locator=locator,
            text=text,
            confidence=0.99,
            media_type="text/html",
            content_hash=_sha(text),
            license=NASA_BGA_LICENSE,
            attribution_url=NASA_BGA_URL,
        )
        for span_id, title, locator, text in REAL_SOURCE_TEXTS
    )
    return synthetic + real


def sample_concepts() -> tuple[Concept, ...]:
    return (
        Concept(
            concept_id="con_position",
            title="Position & displacement",
            description="Interpret signed position and changes in position.",
            mastery=1.0,
            importance=0.65,
            x=10,
            y=54,
            source_span_ids=("src_lecture_03_p4",),
            state="mastered",
        ),
        Concept(
            concept_id="con_velocity",
            title="Signed velocity",
            description="Connect velocity sign to direction of motion.",
            mastery=0.91,
            importance=0.82,
            x=31,
            y=25,
            source_span_ids=("src_lecture_03_p4",),
            prerequisite_ids=("con_position",),
            state="mastered",
        ),
        Concept(
            concept_id="con_acceleration",
            title="Signed acceleration",
            description="Interpret acceleration as change in velocity.",
            mastery=0.72,
            importance=0.9,
            x=31,
            y=74,
            source_span_ids=("src_lecture_03_p4", "nasa_bga_newton_accel_def"),
            prerequisite_ids=("con_position",),
            state="learning",
            lesson_id="lesson_accel_definition",
        ),
        Concept(
            concept_id="con_sign_reasoning",
            title="Velocity × acceleration",
            description="Reason about speed using both signs.",
            mastery=0.58,
            importance=0.98,
            x=56,
            y=49,
            source_span_ids=("src_lecture_03_p4", "src_notes_sign_table", "nasa_bga_newton_vectors"),
            prerequisite_ids=("con_velocity", "con_acceleration"),
            state="learning",
            lesson_id="lesson_sign_contrast",
        ),
        Concept(
            concept_id="con_graphs",
            title="Motion graphs",
            description="Translate among motion, velocity, and graph representations.",
            mastery=0.31,
            importance=0.87,
            x=79,
            y=22,
            source_span_ids=("src_lecture_03_p4",),
            prerequisite_ids=("con_sign_reasoning",),
            state="ready",
            lesson_id="lesson_graph_transfer",
        ),
        Concept(
            concept_id="con_transfer",
            title="Novel motion transfer",
            description="Apply sign reasoning in a changed surface context.",
            mastery=0.0,
            importance=0.75,
            x=79,
            y=76,
            source_span_ids=("src_quiz_feedback_02",),
            prerequisite_ids=("con_sign_reasoning",),
            state="locked",
        ),
    )


def sample_item() -> ItemPublic:
    return lesson_item(LESSONS[0])


def sample_candidate() -> dict[str, object]:
    return lesson_candidate(LESSONS[0])


def sample_artifact() -> dict[str, object]:
    return lesson_artifact(LESSONS[0])


def _repository_evidence(relative: str) -> str:
    path = ROOT / relative
    return f"repo:{relative}#{_sha(path.read_text(encoding='utf-8'))}"


def _computed_check(
    *,
    name: str,
    passed: bool,
    pass_code: str,
    fail_code: str,
    summary: str,
    failure_summary: str,
    evidence_refs: tuple[str, ...],
) -> CheckResult:
    return CheckResult(
        name=name,
        status=CheckStatus.PASS if passed else CheckStatus.FAIL,
        code=pass_code if passed else fail_code,
        summary=summary if passed else failure_summary,
        evidence_refs=evidence_refs,
    )


def _schema_check(spec: LessonSpec) -> CheckResult:
    candidate = lesson_candidate(spec)
    item = candidate.get("item")
    artifact = candidate.get("artifact")
    try:
        ItemPublic.model_validate(item)
    except ValueError:
        item_valid = False
    else:
        item_valid = True
    artifact_valid = isinstance(artifact, dict) and {
        "type",
        "seed",
        "initial_velocity",
        "acceleration",
        "duration",
        "parameter_domain",
        "representations",
    } == set(artifact)
    return _computed_check(
        name="schema",
        passed=candidate.get("schema_version") == "learning-object.v1"
        and item_valid
        and artifact_valid,
        pass_code="schema_valid",
        fail_code="schema_invalid",
        summary="The exact item validates against the public contract and the artifact has every required field.",
        failure_summary="The item or executable artifact does not satisfy the release contract.",
        evidence_refs=(
            _repository_evidence("chalktrace/contracts/models.py"),
            f"candidate:{candidate_hash(candidate)}",
        ),
    )


def _source_support_check(spec: LessonSpec) -> CheckResult:
    sources = {source.span_id: source for source in sample_sources()}
    cited = set(lesson_item(spec).source_span_ids)
    hashes_valid = all(source.content_hash == _sha(source.text) for source in sources.values())
    course_claims_present = all(
        span_id in sources and phrase.lower() in sources[span_id].text.lower()
        for span_id, phrase in spec.required_source_phrases
    )
    return _computed_check(
        name="source_support",
        passed=cited <= set(sources) and hashes_valid and course_claims_present,
        pass_code="exact_source_support",
        fail_code="source_support_missing",
        summary=(
            "Every cited claim resolves to a content-addressed course region, including the "
            "public-domain NASA instructional regions."
        ),
        failure_summary="A cited region, content hash, or required course claim is missing.",
        evidence_refs=tuple(
            f"source:{source.span_id}#{source.content_hash}" for source in sources.values()
        ),
    )


def _oracle_verdict(spec: LessonSpec) -> tuple[bool, str]:
    """Deterministically recompute this lesson's accepted behaviour from its exact artifact."""

    velocity = spec.initial_velocity
    acceleration = spec.acceleration
    grader = PRIVATE_GRADER[spec.item_id]
    item = lesson_item(spec)
    choice_ids = [choice.choice_id for choice in item.choices]
    exact_answer = next(
        (choice for choice in item.choices if choice.choice_id == grader["correct_choice_id"]),
        None,
    )
    well_formed = (
        len(choice_ids) == len(set(choice_ids))
        and exact_answer is not None
        and spec.correct_fragment.lower() in exact_answer.text.lower()
        and sum(
            spec.correct_fragment.lower() in choice.text.lower() for choice in item.choices
        )
        == 1
    )
    if spec.oracle == "sign_alignment":
        horizon = 1
        final = velocity + acceleration * horizon
        return (
            well_formed and abs(final) > abs(velocity) and velocity * final > 0,
            "oracle:motion-sign-one-second-v1",
        )
    if spec.oracle == "graph_reading":
        final = velocity + acceleration * spec.duration
        no_reversal = velocity > 0 and final > 0
        slowing = abs(final) < abs(velocity)
        return well_formed and no_reversal and slowing, "oracle:velocity-graph-window-v1"
    final = velocity + acceleration * spec.duration
    computed = (final - velocity) / spec.duration
    sign = "−" if computed < 0 else "+"
    formatted = f"{sign}{abs(computed):g} m/s²"
    return (
        well_formed and computed == acceleration and formatted in (exact_answer.text if exact_answer else ""),
        "oracle:delta-v-over-delta-t-v1",
    )


def _adversarial_check(spec: LessonSpec) -> CheckResult:
    passed, oracle_ref = _oracle_verdict(spec)
    return _computed_check(
        name="adversarial_solve",
        passed=passed,
        pass_code="single_answer_under_stated_horizon",
        fail_code="answer_ambiguity_detected",
        summary="The private oracle finds one accepted answer and no conflicting description within the stated horizon.",
        failure_summary="The stated horizon permits a conflicting answer or the answer set is malformed.",
        evidence_refs=(
            f"candidate:{candidate_hash(lesson_candidate(spec))}",
            oracle_ref,
        ),
    )


def _hint_leakage_check(spec: LessonSpec) -> CheckResult:
    early_stages = (HintStage.ORIENT, HintStage.PRINCIPLE, HintStage.NEXT_STEP)
    early_copy = " ".join(spec.hint_copy[stage].lower() for stage in early_stages)
    passed = all(fragment.lower() not in early_copy for fragment in spec.forbidden_early_hints)
    return _computed_check(
        name="hint_leakage",
        passed=passed,
        pass_code="no_early_answer",
        fail_code="early_answer_exposed",
        summary="The first three help stages teach a comparison procedure without asserting this item’s answer.",
        failure_summary="An early help stage exposes the scenario-specific answer.",
        evidence_refs=(_repository_evidence("chalktrace/sample.py"),),
    )


def _accessibility_check() -> CheckResult:
    app = (ROOT / "apps/web/src/App.tsx").read_text(encoding="utf-8")
    index = (ROOT / "apps/web/index.html").read_text(encoding="utf-8")
    styles = (ROOT / "apps/web/src/styles.css").read_text(encoding="utf-8")
    browser_contract = (ROOT / "scripts/browser_layout_audit.mjs").read_text(encoding="utf-8")
    required_app_patterns = (
        'role="dialog"',
        'role="radiogroup"',
        'aria-checked=',
        'inert={',
        'aria-hidden={',
        'event.key === "Escape"',
        'aria-live="polite"',
        "describeVelocityTrend(acceleration)",
    )
    passed = (
        all(pattern in app for pattern in required_app_patterns)
        and 'class="skip-link"' in index
        and "outline: 3px solid #a33d2d" in styles
        and "prefers-reduced-motion: reduce" in styles
        and "width: 320" in browser_contract
        and "width: 390" in browser_contract
        and "layout.overflow.length > 0" in browser_contract
        and "interactionChecks.challengeOutcome" in browser_contract
        and "Accessibility.getFullAXTree" in browser_contract
    )
    return _computed_check(
        name="accessibility",
        passed=passed,
        pass_code="automated_accessibility_contract_passed",
        fail_code="accessibility_contract_failed",
        summary=(
            "JSDOM contracts cover landmarks, keyboard paths, focus, and status announcements; "
            "the release Chromium script checks core interactions, accessible control names, and horizontal overflow at 390 px and 320 px."
        ),
        failure_summary="A required accessible-interaction contract is absent from the release source.",
        evidence_refs=(
            _repository_evidence("apps/web/src/App.tsx"),
            _repository_evidence("apps/web/src/styles.css"),
            _repository_evidence("apps/web/index.html"),
            _repository_evidence("apps/web/src/App.test.tsx"),
            _repository_evidence("scripts/browser_layout_audit.mjs"),
        ),
    )


def _sandbox_check() -> CheckResult:
    app = (ROOT / "chalktrace/api/app.py").read_text(encoding="utf-8")
    browser = (ROOT / "apps/web/src/App.tsx").read_text(encoding="utf-8")
    worker = (ROOT / "apps/web/public/sw.js").read_text(encoding="utf-8")
    passed = (
        "Content-Security-Policy" in app
        and "connect-src 'self'" in app
        and "object-src 'none'" in app
        and "dangerouslySetInnerHTML" not in browser
        and "eval(" not in browser
        and "SAFE_PUBLIC_API" in worker
        and 'url.search === ""' in worker
        and "responseCanBeStored" in worker
    )
    return _computed_check(
        name="sandbox",
        passed=passed,
        pass_code="constrained_browser_runtime",
        fail_code="browser_boundary_failed",
        summary="The code-native runtime uses a same-origin CSP, no generated-script execution, and an explicit offline API allowlist.",
        failure_summary="The browser execution or offline-cache boundary does not satisfy release policy.",
        evidence_refs=(
            _repository_evidence("chalktrace/api/app.py"),
            _repository_evidence("apps/web/public/sw.js"),
        ),
    )


def lesson_checks(spec: LessonSpec) -> tuple[CheckResult, ...]:
    physics_check = verify_motion_sign_properties().model_copy(
        update={
            "evidence_refs": (
                "physics-motion-properties.v1",
                _repository_evidence("chalktrace/domain/physics.py"),
                _repository_evidence("tests/unit/test_physics_domain.py"),
                _repository_evidence("apps/web/src/motion.ts"),
                _repository_evidence("apps/web/src/motion.test.ts"),
            )
        }
    )
    raw_checks = (
        _schema_check(spec),
        _source_support_check(spec),
        physics_check,
        _adversarial_check(spec),
        _hint_leakage_check(spec),
        _accessibility_check(),
        _sandbox_check(),
    )
    object_hash = candidate_hash(lesson_candidate(spec))
    return tuple(
        bind_check(
            check,
            object_hash=object_hash,
            verification_policy=DEFAULT_VERIFICATION_POLICY,
            verifier_version="2026.07.15",
        )
        for check in raw_checks
    )


def sample_checks() -> tuple[CheckResult, ...]:
    return lesson_checks(LESSONS[0])


def unsigned_lesson_proof_card(spec: LessonSpec) -> ProofCard:
    if spec.bind_all_sources:
        bound_sources = sample_sources()
    else:
        by_id = {source.span_id: source for source in sample_sources()}
        bound_sources = tuple(by_id[span_id] for span_id in spec.source_span_ids)
    return ProofCard(
        proof_id=spec.proof_id,
        object_hash=candidate_hash(lesson_candidate(spec)),
        object_type="learning_object",
        source_span_ids=tuple(source.span_id for source in bound_sources),
        source_bindings=tuple(
            SourceBinding(span_id=source.span_id, content_hash=source.content_hash)
            for source in bound_sources
        ),
        claim_ids=spec.claim_ids,
        verification_policy=DEFAULT_VERIFICATION_POLICY,
        checks=lesson_checks(spec),
        model_ids=(),
        prompt_hashes=(),
        model_lineage_status="declared_fixture",
        created_at=datetime(2026, 7, 14, 12, 0, tzinfo=timezone.utc),
    )


def unsigned_proof_card() -> ProofCard:
    return unsigned_lesson_proof_card(LESSONS[0])


def sample_proof_card() -> ProofCard:
    fixture = ROOT / "sample_course" / "expected" / "proof-card.json"
    if fixture.exists():
        return ProofCard.model_validate_json(fixture.read_text(encoding="utf-8"))
    raise FileNotFoundError("The signed sample ProofCard release artifact is missing")


def lesson_proof_card(spec: LessonSpec) -> ProofCard:
    if spec.lesson_id == LESSONS[0].lesson_id:
        return sample_proof_card()
    fixture = ROOT / "sample_course" / "expected" / "proof-cards.json"
    if not fixture.exists():
        raise FileNotFoundError("The signed lesson ProofCard release artifacts are missing")
    parsed = json.loads(fixture.read_text(encoding="utf-8"))
    entry = parsed.get(spec.lesson_id)
    if entry is None:
        raise FileNotFoundError(f"No signed ProofCard is released for {spec.lesson_id}")
    return ProofCard.model_validate(entry)


def sample_lessons_release() -> tuple[LessonRelease, ...]:
    return tuple(
        LessonRelease(
            lesson_id=spec.lesson_id,
            activity_id=spec.activity_id,
            title=spec.title,
            subtitle=spec.subtitle,
            duration_min=spec.duration_min,
            concept_id=spec.concept_id,
            item=lesson_item(spec),
            artifact=lesson_artifact(spec),
            proof_card=lesson_proof_card(spec),
        )
        for spec in LESSONS
    )


def sample_trusted_release_keys() -> dict[str, str]:
    fixture = ROOT / "sample_course" / "expected" / "trusted-release-keys.json"
    if not fixture.exists():
        raise FileNotFoundError("The trusted release-key registry is missing")
    parsed = json.loads(fixture.read_text(encoding="utf-8"))
    if not isinstance(parsed, dict) or not all(
        isinstance(key, str) and isinstance(value, str) for key, value in parsed.items()
    ):
        raise ValueError("The trusted release-key registry is invalid")
    return parsed


def sample_release_is_publishable() -> bool:
    """Recompute and verify every signed released lesson before any delivery path uses it."""

    try:
        trusted_keys = sample_trusted_release_keys()
        return all(
            verify_proof_bundle(
                card=lesson_proof_card(spec),
                candidate=lesson_candidate(spec),
                sources=sample_sources(),
                expected_checks=lesson_checks(spec),
                trusted_keys=trusted_keys,
            )
            for spec in LESSONS
        )
    except (OSError, ValueError):
        return False


class AmbiguityVerifier:
    name = "adversarial_solve"
    version = "1.1.0"

    def __call__(self, candidate: CandidateVersion) -> VerificationReport:
        motion = candidate.payload["motion"]
        velocity = float(motion["initial_velocity"])
        acceleration = float(motion["acceleration"])
        duration = float(motion["duration"])
        final_velocity = velocity + acceleration * duration
        reversal_time = -velocity / acceleration if acceleration else None
        two_descriptions_hold = (
            reversal_time is not None
            and 0 < reversal_time < duration
            and abs(abs(final_velocity) - abs(velocity)) < 1e-9
        )
        status = CheckStatus.FAIL if two_descriptions_hold else CheckStatus.PASS
        code = "second_defensible_answer" if two_descriptions_hold else "single_answer"
        summary = (
            "Two response descriptions are true: speed reaches zero inside the interval and returns to its starting magnitude at the endpoint."
            if two_descriptions_hold
            else "The stated interval supports only one response description."
        )
        counterexamples = (
            Counterexample(
                counterexample_id="counterexample_motion_turnaround_t0_5",
                verifier_name=self.name,
                candidate_hash=candidate.object_hash,
                code=code,
                summary=summary,
                evidence_refs=(
                    "computed:v(0)=-4m/s",
                    "computed:v(0.5s)=0m/s",
                    "computed:v(1s)=4m/s",
                ),
            ),
        ) if two_descriptions_hold else ()
        return VerificationReport(
            candidate_hash=candidate.object_hash,
            check=CheckResult(
                name=self.name,
                status=status,
                code=code,
                summary=summary,
                evidence_refs=("oracle:constant-acceleration-turnaround.v1",),
            ),
            counterexamples=counterexamples,
        )


class EarlyHintLeakageVerifier:
    name = "hint_leakage"
    version = "1.1.0"
    _answer_fragments = ("speed increases", "magnitude grows", "signs match, so")

    def __call__(self, candidate: CandidateVersion) -> VerificationReport:
        early_copy = " ".join(str(value).casefold() for value in candidate.payload["early_hints"])
        exposed = next(
            (fragment for fragment in self._answer_fragments if fragment in early_copy),
            None,
        )
        status = CheckStatus.FAIL if exposed else CheckStatus.PASS
        code = "conceptual_hint_asserts_answer" if exposed else "no_early_answer"
        summary = (
            "A pre-solution hint states the scenario-specific conclusion instead of only teaching a method."
            if exposed
            else "Pre-solution hints teach a method without stating the scenario-specific conclusion."
        )
        counterexamples = (
            Counterexample(
                counterexample_id="counterexample_conceptual_hint_answer_clause",
                verifier_name=self.name,
                candidate_hash=candidate.object_hash,
                code=code,
                summary=summary,
                evidence_refs=("stage:conceptual", "policy:answer-protection-before-worked-solution"),
            ),
        ) if exposed else ()
        return VerificationReport(
            candidate_hash=candidate.object_hash,
            check=CheckResult(
                name=self.name,
                status=status,
                code=code,
                summary=summary,
                evidence_refs=("verifier:staged-hint-leakage.v1",),
            ),
            counterexamples=counterexamples,
        )


def sample_blocked_rounds() -> tuple[tuple[CandidateVersion, VerificationRound], ...]:
    ambiguous = create_candidate(
        candidate_id="cand_motion_sign_v1",
        payload={
            "schema_version": "learning-object-candidate.v1",
            "prompt": "A cart moves left at 4 m/s with acceleration 8 m/sÂ² to the right. Which description is true during the next second?",
            "response_descriptions": (
                "Its speed reaches zero, then increases.",
                "Its final speed equals its starting speed.",
                "Its speed decreases throughout the interval.",
            ),
            "motion": {"initial_velocity": -4, "acceleration": 8, "duration": 1},
        },
    )
    leaking_hint = create_candidate(
        candidate_id="cand_motion_sign_v2",
        payload={
            "schema_version": "learning-object-candidate.v1",
            "item_id": "item_motion_sign_accepted_v3",
            "early_hints": (
                "Compare the velocity and acceleration signs.",
                "Their signs match, so speed increases in this scenario.",
            ),
        },
    )
    return (
        (
            ambiguous,
            run_verification_round(
                ambiguous,
                (AmbiguityVerifier(),),
                required_checks=frozenset({"adversarial_solve"}),
            ),
        ),
        (
            leaking_hint,
            run_verification_round(
                leaking_hint,
                (EarlyHintLeakageVerifier(),),
                required_checks=frozenset({"hint_leakage"}),
            ),
        ),
    )


def _rejection_from_round(
    candidate: CandidateVersion,
    round_result: VerificationRound,
    *,
    public_excerpt: str,
    redaction_reason: str,
    replacement_id: str,
    candidate_manifest: dict[str, Any],
    manifest_scope: Literal["exact_public_candidate", "answer_redacted_projection"],
) -> Rejection:
    blocking_check = next(check for check in round_result.checks if check.status is not CheckStatus.PASS)
    counterexample = round_result.counterexamples[0]
    if round_result.publishable:
        raise ValueError("A published round cannot be presented as a rejection")
    return Rejection(
        candidate_id=candidate.candidate_id,
        version=candidate.version,
        stage=blocking_check.name,
        code=blocking_check.code,
        summary=blocking_check.summary,
        candidate_hash=candidate.object_hash,
        evidence_hash=blocking_check.evidence_hash or "",
        evidence_refs=blocking_check.evidence_refs,
        public_excerpt=public_excerpt,
        redaction_reason=redaction_reason,
        replacement_id=replacement_id,
        candidate_manifest=candidate_manifest,
        manifest_scope=manifest_scope,
        blocking_check=blocking_check,
        counterexample_id=counterexample.counterexample_id,
        counterexample_summary=counterexample.summary,
    )


def sample_demo_payload() -> DemoPayload:
    (ambiguous_candidate, ambiguous_round), (hint_candidate, hint_round) = sample_blocked_rounds()
    payload = DemoPayload(
        release_hash="sha256:pending",
        workspace_id="ws_demo_mechanics",
        course_title="Engineering Mechanics I",
        learner_name="Maya",
        assessment_label="Midterm 2",
        days_to_assessment=10,
        due_reviews=4,
        sources=sample_sources(),
        concepts=sample_concepts(),
        lessons=sample_lessons_release(),
        current_item=sample_item(),
        next_activity=Activity(
            activity_id="activity_sign_contrast",
            title="When negative acceleration speeds you up",
            reason="Your last answer suggests that negative acceleration always means slowing down.",
            representation="motion + graph + sign table",
            target_p_correct=0.68,
            verified=True,
        ),
        assessment_claims=(
            AssessmentClaim(
                claim_id="claim_exam_frequency",
                text="This misconception may recur on Midterm 2.",
                status="provisional",
                source_span_ids=("src_quiz_feedback_02",),
                planning_weight=0.18,
            ),
        ),
        proof_card=sample_proof_card(),
        rejections=(
            _rejection_from_round(
                ambiguous_candidate,
                ambiguous_round,
                public_excerpt="A cart moves left under rightward acceleration. What happens during the next second?",
                redaction_reason="The public manifest is safe to inspect; no canonical-answer mapping is included.",
                replacement_id="cand_motion_sign_v2",
                candidate_manifest=ambiguous_candidate.payload,
                manifest_scope="exact_public_candidate",
            ),
            _rejection_from_round(
                hint_candidate,
                hint_round,
                public_excerpt="Conceptual hint: compare both signs; [scenario-specific conclusion redacted].",
                redaction_reason="The answer-bearing clause is redacted until the worked-solution stage.",
                replacement_id="item_motion_sign_accepted_v3",
                candidate_manifest={
                    "schema_version": hint_candidate.payload["schema_version"],
                    "item_id": hint_candidate.payload["item_id"],
                    "early_hints": (
                        "Compare the velocity and acceleration signs.",
                        "[answer-bearing clause redacted]",
                    ),
                },
                manifest_scope="answer_redacted_projection",
            ),
        ),
        artifact=sample_artifact(),
    )
    return payload.model_copy(update={"release_hash": demo_fixture_hash(payload)})


def demo_fixture_hash(payload: DemoPayload) -> str:
    projection = payload.model_dump(mode="json")
    projection.pop("release_hash", None)
    return _sha(
        json.dumps(
            projection,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
    )


class GraderSpec(TypedDict):
    correct_choice_id: str
    misconceptions: dict[str, str]


PRIVATE_GRADER: dict[str, GraderSpec] = {
    "item_motion_sign_accepted_v3": {
        "correct_choice_id": "c_speed_up",
        "misconceptions": {
            "c_slow": "mis_negative_accel_means_slower",
            "c_reverse": "mis_acceleration_causes_instant_reversal",
            "c_constant": "mis_signed_values_cancel_change",
        },
    },
    "item_graph_transfer_accepted_v1": {
        "correct_choice_id": "c_forward_slowing",
        "misconceptions": {
            "c_backward": "mis_graph_read_as_position",
            "c_reverses": "mis_downward_slope_means_reversal",
            "c_constant_speed": "mis_slope_confused_with_value",
        },
    },
    "item_accel_definition_accepted_v1": {
        "correct_choice_id": "c_neg_two",
        "misconceptions": {
            "c_pos_two": "mis_speeding_up_means_positive_accel",
            "c_neg_four": "mis_final_velocity_over_time",
            "c_zero": "mis_no_direction_change_means_no_accel",
        },
    },
}

MISCONCEPTION_FEEDBACK: dict[str, str] = {
    "mis_negative_accel_means_slower": (
        "That choice treats ‘negative’ as ‘slower.’ Keep the velocity direction and "
        "acceleration direction separate; the answer remains protected while you retry."
    ),
    "mis_graph_read_as_position": (
        "That reading treats the graph line like a picture of the road. The vertical value is "
        "the velocity itself; check its sign before assigning a direction."
    ),
    "mis_downward_slope_means_reversal": (
        "A downward slope alone does not reverse the cart. Reversal needs the velocity value to "
        "cross zero inside the interval; check where the line meets the axis."
    ),
    "mis_slope_confused_with_value": (
        "That choice reads the slope where the question asks about the value. A straight line "
        "means constant acceleration—the speed can still change every second."
    ),
    "mis_speeding_up_means_positive_accel": (
        "Speeding up does not force a positive sign. Acceleration keeps the sign of the velocity "
        "change; recompute Δv with signs before dividing."
    ),
    "mis_final_velocity_over_time": (
        "That divides the final velocity by time instead of the change in velocity. Subtract the "
        "initial velocity first, then divide."
    ),
    "mis_no_direction_change_means_no_accel": (
        "No reversal does not mean no acceleration. Any change in the velocity value—including a "
        "growing magnitude—is acceleration."
    ),
}


def assert_public_payload_has_no_key(payload: DemoPayload) -> None:
    encoded = json.dumps(payload.model_dump(mode="json"), sort_keys=True).lower()
    forbidden = ("correct_choice_id", "canonical_answer", "private_rationale")
    if any(term in encoded for term in forbidden):
        raise RuntimeError("Public sample payload contains private grader data")
