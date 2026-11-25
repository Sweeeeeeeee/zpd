import json

import pytest

from bench.latvia.context_followup import (
    STUDY,
    analyze,
    check_witness,
    geometry_equations,
    term,
    witness,
)


def test_angle_certificate_retains_the_period_and_rejects_halving():
    premises = [
        term("0", "AB ⟂ BC", "AB ⟂ BC"),
        term("1", "BC ⟂ CD", "BC ⟂ CD"),
    ]
    goal = "AB ∥ CD"
    result = witness("Angle", premises, goal)
    assert abs(result["period_coefficient"]) == 1
    check_witness("Angle", goal, result["terms"], result["period_coefficient"])
    with pytest.raises(ValueError, match="required equation"):
        check_witness("Angle", goal, result["terms"], 0)
    with pytest.raises(ValueError, match="dividing"):
        witness("Angle", [term("0", "∠(AB,BC) = ∠(BC,AB)", "∠(AB,BC) = ∠(BC,AB)")], "AB ∥ BC")


def test_ratio_certificate_permits_rational_coefficients():
    length_ratio = "AB:BC = BC:AB"
    result = witness("Ratio", [term("C0", length_ratio, length_ratio)], "AB = BC")
    assert result["terms"][0]["coefficient"] == "1/2"
    assert result["period_coefficient"] is None


def test_incidence_expansion_uses_distinct_chord_endpoints():
    assert ("∠(EA,EB) = ∠(FA,FB)", "inscribed_angle") in geometry_equations("Angle", "ABEF are cyclic")
    assert not list(geometry_equations("Angle", "ABBE are cyclic"))
    assert not list(geometry_equations("Angle", "A, B, C are not collinear"))


def test_report_reproduces_all_twenty_four_previously_open_steps():
    report = analyze()
    saved = json.loads((STUDY / "context-followup/results.json").read_text())
    assert report == saved
    assert len(report["cases"]) == 24
    assert report["outcomes"] == {
        "Angle": {"earlier_equations": 3, "elementary_geometry": 2, "needs_context": 18},
        "Ratio": {"earlier_equations": 1},
    }
    certificates = [case for case in report["cases"] if case["certificate"]]
    assert sum(bool(case["certificate"]["earlier_unreconstructed_ar_steps"]) for case in certificates) == 4
    for case in certificates:
        certificate = case["certificate"]
        assert all(int(t["reference"]) < case["step"] for t in certificate["terms"]
                   if t["reference"].isdigit())
        check_witness(case["kind"], case["goal"], certificate["terms"], certificate["period_coefficient"])
