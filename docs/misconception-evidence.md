# Where ChalkTrace's misconceptions come from

ChalkTrace diagnoses reasoning errors. A learning system that invents the errors it claims to
find is grading its own homework, so every misconception this product is willing to diagnose is
bound to a documented misconception family from peer-reviewed physics-education research.

The binding is enforced, not decorative: `scripts/release_check.py` fails the release if any
diagnosable misconception in `PRIVATE_GRADER` lacks a citation with a resolvable DOI, and
`tests/unit/test_misconception_evidence.py` fails if a citation is missing or malformed. The
registry lives in `chalktrace/pedagogy/misconceptions.py`; the API returns it with every
diagnosis, and the learner sees it in the feedback panel.

## What the citations do and do not claim

These papers document that the **misconception family is real and common among introductory
physics students**. They do not endorse ChalkTrace's items, wording, interface, or measurements,
and we do not present them as doing so. Every response carries this scope explicitly as
`evidence_scope: documents_the_misconception_family_not_this_item`.

## The sources

**Trowbridge, D. E., & McDermott, L. C. (1981). Investigation of student understanding of the
concept of acceleration in one dimension.** *American Journal of Physics*, 49(3), 242–253.
[doi:10.1119/1.12525](https://doi.org/10.1119/1.12525)

A study at the University of Washington built on individual demonstration interviews with
introductory physics students. It found that students frequently lack even a qualitative
understanding of acceleration as the ratio Δv/Δt, and it documents the conflation of the
direction of acceleration with speeding up or slowing down.

Misconceptions bound to it:

| ID | Documented family |
| --- | --- |
| `mis_negative_accel_means_slower` | Acceleration direction conflated with speed change |
| `mis_speeding_up_means_positive_accel` | Acceleration direction conflated with speed change |
| `mis_final_velocity_over_time` | Acceleration computed as v/t rather than Δv/Δt |
| `mis_no_direction_change_means_no_accel` | Acceleration recognised only when direction reverses |
| `mis_acceleration_causes_instant_reversal` | Acceleration direction conflated with instantaneous motion |
| `mis_signed_values_cancel_change` | Qualitative use of the ratio Δv/Δt with signs |

**Beichner, R. J. (1994). Testing student interpretation of kinematics graphs.** *American
Journal of Physics*, 62(8), 750–762. [doi:10.1119/1.17449](https://doi.org/10.1119/1.17449)

The paper introducing the Test of Understanding Graphs in Kinematics (TUG-K), developed and
analysed with data from 895 high-school and college students. It names a consistent set of
student difficulties with kinematics graphs, including reading graphs as pictures and confusing
the slope of a line with its height.

Misconceptions bound to it:

| ID | Documented family |
| --- | --- |
| `mis_graph_read_as_position` | Graph as picture |
| `mis_downward_slope_means_reversal` | Graph as picture |
| `mis_slope_confused_with_value` | Slope/height confusion |

## Why this matters for the gate yield

The measured publication-gate yield (30/30 seeded defects blocked, 20/20 clean candidates
published) is computed on a corpus this repository seeds, and it is reported as exactly that: a
deterministic measurement of the gate against known defects, not an outcome study. What the
citations above establish is the other half of the argument — that the reasoning errors the
released lessons target are the ones real students actually make, on the evidence of published
research rather than our assertion.

Learning-outcome claims need a course, a term, and learners. The two-week pilot in
[pilot-playbook.md](pilot-playbook.md) is written to produce exactly that evidence, and until it
runs, this product claims measurement of its gate and citation of its misconceptions — not
learning gains.
