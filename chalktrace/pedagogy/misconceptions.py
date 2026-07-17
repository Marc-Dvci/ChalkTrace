"""Externally documented misconceptions.

Every misconception ChalkTrace is willing to diagnose must name a documented misconception
family from peer-reviewed physics-education research, not one the authors invented. The
registry binds each diagnosable ID to its published source so the claim "this is a real
student error" is checkable by a reader rather than asserted by us.

Scope, stated precisely: these citations document the *misconception family*. They do not
endorse ChalkTrace's items, wording, or measurements.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ResearchCitation:
    citation_id: str
    authors: str
    title: str
    publication: str
    year: int
    locator: str
    doi: str

    @property
    def url(self) -> str:
        return f"https://doi.org/{self.doi}"

    @property
    def short(self) -> str:
        return f"{self.authors.split(',')[0].strip()} et al. ({self.year})" if "," in self.authors else f"{self.authors} ({self.year})"


TROWBRIDGE_MCDERMOTT_1981 = ResearchCitation(
    citation_id="trowbridge_mcdermott_1981",
    authors="Trowbridge, D. E., & McDermott, L. C.",
    title="Investigation of student understanding of the concept of acceleration in one dimension",
    publication="American Journal of Physics",
    year=1981,
    locator="49(3), 242–253",
    doi="10.1119/1.12525",
)

BEICHNER_1994 = ResearchCitation(
    citation_id="beichner_1994",
    authors="Beichner, R. J.",
    title="Testing student interpretation of kinematics graphs",
    publication="American Journal of Physics",
    year=1994,
    locator="62(8), 750–762",
    doi="10.1119/1.17449",
)

CITATIONS: dict[str, ResearchCitation] = {
    citation.citation_id: citation
    for citation in (TROWBRIDGE_MCDERMOTT_1981, BEICHNER_1994)
}


@dataclass(frozen=True)
class DocumentedMisconception:
    misconception_id: str
    documented_family: str
    description: str
    citation_id: str

    @property
    def citation(self) -> ResearchCitation:
        return CITATIONS[self.citation_id]


DOCUMENTED_MISCONCEPTIONS: dict[str, DocumentedMisconception] = {
    entry.misconception_id: entry
    for entry in (
        DocumentedMisconception(
            misconception_id="mis_negative_accel_means_slower",
            documented_family="Acceleration direction conflated with speed change",
            description=(
                "Students treat the sign of acceleration as a verdict about speeding up or "
                "slowing down instead of comparing the directions of velocity and acceleration."
            ),
            citation_id="trowbridge_mcdermott_1981",
        ),
        DocumentedMisconception(
            misconception_id="mis_speeding_up_means_positive_accel",
            documented_family="Acceleration direction conflated with speed change",
            description=(
                "Students infer a positive acceleration from an increase in speed, without "
                "computing the signed change in velocity."
            ),
            citation_id="trowbridge_mcdermott_1981",
        ),
        DocumentedMisconception(
            misconception_id="mis_final_velocity_over_time",
            documented_family="Acceleration computed as v/t rather than Δv/Δt",
            description=(
                "Students divide a velocity by an elapsed time instead of dividing the change "
                "in velocity by the change in time."
            ),
            citation_id="trowbridge_mcdermott_1981",
        ),
        DocumentedMisconception(
            misconception_id="mis_no_direction_change_means_no_accel",
            documented_family="Acceleration recognised only when direction reverses",
            description=(
                "Students conclude that motion without a reversal is unaccelerated, missing "
                "that any change in the velocity value is an acceleration."
            ),
            citation_id="trowbridge_mcdermott_1981",
        ),
        DocumentedMisconception(
            misconception_id="mis_acceleration_causes_instant_reversal",
            documented_family="Acceleration direction conflated with instantaneous motion",
            description=(
                "Students expect an object to move immediately in the direction of its "
                "acceleration rather than to change velocity gradually."
            ),
            citation_id="trowbridge_mcdermott_1981",
        ),
        DocumentedMisconception(
            misconception_id="mis_signed_values_cancel_change",
            documented_family="Qualitative use of the ratio Δv/Δt with signs",
            description=(
                "Students treat two signed quantities as cancelling into no change rather than "
                "reasoning about the ratio of the changes."
            ),
            citation_id="trowbridge_mcdermott_1981",
        ),
        DocumentedMisconception(
            misconception_id="mis_graph_read_as_position",
            documented_family="Graph as picture",
            description=(
                "Students read a kinematics graph as a literal picture of the path travelled "
                "instead of as a plot of the quantity on the vertical axis."
            ),
            citation_id="beichner_1994",
        ),
        DocumentedMisconception(
            misconception_id="mis_slope_confused_with_value",
            documented_family="Slope/height confusion",
            description=(
                "Students substitute the slope of a kinematics graph for the height of the "
                "curve, or the reverse."
            ),
            citation_id="beichner_1994",
        ),
        DocumentedMisconception(
            misconception_id="mis_downward_slope_means_reversal",
            documented_family="Graph as picture",
            description=(
                "Students read a downward-sloping velocity graph as motion reversing or heading "
                "backwards, rather than checking whether the value crosses zero."
            ),
            citation_id="beichner_1994",
        ),
    )
}


def documented_misconception(misconception_id: str) -> DocumentedMisconception | None:
    return DOCUMENTED_MISCONCEPTIONS.get(misconception_id)


def misconception_evidence(misconception_id: str) -> dict[str, object] | None:
    """Public, inspectable provenance for a diagnosed misconception."""

    entry = documented_misconception(misconception_id)
    if entry is None:
        return None
    citation = entry.citation
    return {
        "misconception_id": entry.misconception_id,
        "documented_family": entry.documented_family,
        "description": entry.description,
        "evidence_scope": "documents_the_misconception_family_not_this_item",
        "citation": {
            "authors": citation.authors,
            "title": citation.title,
            "publication": citation.publication,
            "year": citation.year,
            "locator": citation.locator,
            "doi": citation.doi,
            "url": citation.url,
        },
    }
