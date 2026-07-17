from __future__ import annotations

from collections.abc import Callable
from typing import Literal

from pydantic import Field

from chalktrace.contracts.models import CheckResult, CheckStatus, StrictModel

SpeedChange = Literal["faster", "slower", "unchanged", "indeterminate"]


class MotionPropertyFailure(StrictModel):
    velocity: float
    acceleration: float
    duration: float = Field(gt=0)
    expected: SpeedChange
    observed: SpeedChange


class MotionPropertyReport(StrictModel):
    schema_version: str = "physics-motion-properties.v1"
    cases_run: int = Field(ge=0)
    failures: tuple[MotionPropertyFailure, ...]
    passed: bool
    suite_definition: str = "16_nonzero_velocities_x_8_nonzero_accelerations_x_16_safe_horizons"


def classify_speed_change(velocity: float, acceleration: float) -> SpeedChange:
    product = velocity * acceleration
    if product > 0:
        return "faster"
    if product < 0:
        return "slower"
    return "unchanged"


def _numeric_change(velocity: float, acceleration: float, duration: float) -> SpeedChange:
    before = abs(velocity)
    after = abs(velocity + acceleration * duration)
    tolerance = 1e-12
    if after > before + tolerance:
        return "faster"
    if after < before - tolerance:
        return "slower"
    return "unchanged"


def run_motion_sign_properties(
    classifier: Callable[[float, float], SpeedChange] = classify_speed_change,
) -> MotionPropertyReport:
    velocities = tuple(float(value) for value in range(-8, 9) if value)
    accelerations = tuple(value / 2 for value in range(-8, 9, 2) if value)
    horizon_fractions = tuple(index / 17 for index in range(1, 17))
    failures: list[MotionPropertyFailure] = []
    cases = 0
    for velocity in velocities:
        for acceleration in accelerations:
            # Opposing signs are evaluated strictly before reversal; aligned signs
            # cannot reverse. This tests the exact local speed-change claim without
            # smuggling a different whole-interval interpretation into the oracle.
            safe_horizon = (
                1.0
                if velocity * acceleration > 0
                else 0.9 * abs(velocity / acceleration)
            )
            for fraction in horizon_fractions:
                duration = safe_horizon * fraction
                expected = _numeric_change(velocity, acceleration, duration)
                observed = classifier(velocity, acceleration)
                cases += 1
                if observed != expected:
                    failures.append(
                        MotionPropertyFailure(
                            velocity=velocity,
                            acceleration=acceleration,
                            duration=duration,
                            expected=expected,
                            observed=observed,
                        )
                    )
    return MotionPropertyReport(
        cases_run=cases,
        failures=tuple(failures),
        passed=not failures,
    )


def verify_motion_sign_properties() -> CheckResult:
    report = run_motion_sign_properties()
    return CheckResult(
        name="executable_correctness",
        status=CheckStatus.PASS if report.passed else CheckStatus.FAIL,
        code="physics_cases_pass" if report.passed else "physics_counterexample",
        summary=(
            f"{report.cases_run:,} generated sign and pre-reversal boundary cases passed."
            if report.passed
            else f"Executable physics suite found {len(report.failures)} counterexamples."
        ),
        evidence_refs=("physics-motion-properties.v1",),
    )
