import json

import pytest

from bench.latvia.context_followup import check_witness
from bench.latvia.context_geometry import (
    DESTINATION,
    OPEN_CASE,
    SCHOOL_CASE,
    analyze,
)


@pytest.fixture(scope="module")
def report():
    return analyze()


def test_exact_counterexamples_distinguish_angle_step_from_original_goal(report):
    obtuse = report["branch_counterexamples"][OPEN_CASE]
    assert set(obtuse["nonzero_determinants"]) == {"A_E_C", "A_N_O", "C_M_O"}
    assert "0" not in obtuse["nonzero_determinants"].values()
    assert report["branch_counterexamples"][SCHOOL_CASE]["both_goal_squared_lengths"] == "7"


def test_eliminated_equation_is_absent_from_newclid_traceback(report):
    traceback = report["engine_example"]
    assert traceback["cited_labels"] == ["second"]
    assert traceback["expr_delta"] and traceback["nonzero_constant_residual"] == "-1/2"


def test_report_reproduces_witnesses_and_branch_measurements(report):
    result = report
    assert result == json.loads(DESTINATION.read_text())
    assert result["outcomes"] == {"branch_only": 3, "geometry_identity": 4, "integer_lattice": 11}
    for record in result["cases"]:
        if record["outcome"] != "integer_lattice":
            continue
        certificate = record["certificate"]
        assert not certificate["earlier_unreconstructed_ar_steps"]
        for term in certificate["terms"]:
            for ref in term["sources"]:
                assert not ref.isdigit() or int(ref) < record["step"]
                if ref.startswith("J"):
                    assert ref in result["construction_facts"][record["name"]]
        check_witness("Angle", record["goal"], certificate["terms"], certificate["period_coefficient"])

    drawings = result["goal_blind_drawings"]
    assert drawings[OPEN_CASE]["counts"] == {"ordinary_120": 1, "ordinary_60": 59}
    assert drawings[OPEN_CASE]["rows"][29] == {
        "seed": 29, "branch": "ordinary_120", "step_4": False, "step_15": False,
        "first_goal": False, "second_goal": False,
    }
    school = drawings[SCHOOL_CASE]
    assert school["counts"] == {"opposite_orientation": 30, "same_orientation": 30}
    assert all(row["goal"] for row in school["rows"])
    assert all(row["step_0"] == (row["branch"] == "same_orientation") for row in school["rows"])
