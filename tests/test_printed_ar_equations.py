from fractions import Fraction

from bench.latvia.printed_ar_audit import entail, equation


def test_ratio_proof_requires_the_missing_four_premises():
    premises = [
        "AD:AK = BC:CK",
        "AE:AM = BE:BC",
        "AE:BE = EM:CE",
        "AK:CK = DK:BK",
        "BK:CE = DK:EM",
    ]
    status, weights = entail("AM = AD", premises)
    assert status == "certified"
    assert [weights[str(i)] for i in range(5)] == ["-1", "-1", "1", "-1", "1"]
    for i in range(len(premises)):
        assert entail("AM = AD", premises[:i] + premises[i + 1 :])[0] == "outside_span"


def test_line_congruence_division_and_explicit_integer_witness():
    doubled = "∠(AB,CD) = ∠(CD,AB)"
    goal = "AB ∥ CD"
    assert entail(goal, [doubled])[0] == "requires_angle_branch"
    status, weights = entail(goal, [doubled, "AB ⟂ EF", "CD ⟂ EF"])
    assert status == "certified_by_integer_lattice"
    implied = {}
    for i, weight in weights.items():
        weight = Fraction(weight)
        assert weight.denominator == 1
        columns = (
            {("!", "pi"): 1}
            if i == "whole_pi"
            else equation([doubled, "AB ⟂ EF", "CD ⟂ EF"][int(i)])[1]
        )
        for variable, coefficient in columns.items():
            implied[variable] = implied.get(variable, 0) + weight * coefficient
    assert {k: v for k, v in implied.items() if v} == equation(goal)[1]


def test_restored_algebra_checks_the_claimed_prior_origin():
    import pytest

    from bench.latvia.restore_historical_algebra import verify_equations

    term = {"equation": "AM = BM", "origin": "source 0 (midpoint)", "coefficient": "1"}
    data = {
        "assumptions": ["M is the midpoint of AB"],
        "chain": [{"fact": "AM = BM", "algebra": [term], "whole_pi": None}],
        "goals": {"AM = BM": True},
    }
    verify_equations(data)
    term["origin"] = "step 0"
    with pytest.raises(ValueError, match="earlier origin"):
        verify_equations(data)
