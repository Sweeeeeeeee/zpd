"""Negative controls for the derivations of the proofless Latvian formalizations."""
import json

import sympy as sp

from bench.latvia.exact_coordinates import ROOT, check, reduced


def test_nonzero_residual_rejects_false_congruence():
    row = check("a b c = triangle a b c; m = midpoint m a b ? cong a m a c")
    assert row["outcome"] == "nonzero residual"
    assert row["branches"][0]["goals"][0]["residuals"] != ["0"]


def test_equilateral_construction_checks_both_orientations():
    true = check("a b = segment a b; c = eq_triangle c a b ? cong a b b c")
    assert true["outcome"] == "identity"
    assert [r["equilateral_signs"] for r in true["branches"]] == [[-1], [1]]
    opposite = ("a b = segment a b; c = eq_triangle c a b; "
                "d = s_angle b a d 60o ? coll a c d")
    result = check(opposite)
    assert result["outcome"] == "nonzero residual"
    assert any(r["goals"][0]["residuals"] == ["0"] for r in result["branches"])


def test_degenerate_and_unsupported_constructions_have_no_certificates():
    degenerate = "a b c = triangle a b c; p = on_line p a b, on_pline p c a b ? coll p a b"
    assert check(degenerate)["outcome"] == "degenerate"
    assert check("a b c = triangle a b c; i = incenter i a b c ? coll a b i") == {
        "outcome": "outside language", "unsupported": ["incenter"]}
    ambiguous = "a b c = triangle a b c; p = on_line p a b, on_circle p a c ? coll p a b"
    assert check(ambiguous)["outcome"] == "unsupported intersection"
    second_intersection = "a b c = triangle a b c; p = on_line p a b, on_circle p c a ? coll p a b"
    assert check(second_intersection)["outcome"] == "identity"


def test_zero_times_algebraic_number_serializes_as_zero():
    zero = sp.Mul(sp.S.Zero, sp.sqrt(3), evaluate=False)
    assert reduced(zero) == sp.S.Zero


def test_archived_selection_has_all_distinct_unproved_ids():
    folder = ROOT / "results/latvia-domains"
    audit = json.loads((folder / "exact-coordinates/residuals.json").read_text())
    records = [json.loads(line) for line in (folder / "failure-audit/problem-outcomes.jsonl").read_text().splitlines()]
    expected = {r["name"]: r["formalization_sha256"] for r in records
                if "proved" not in (*r["original"].values(), *r["merge_retry"].values())}
    assert {r["name"]: r["formalization_sha256"] for r in audit["cases"]} == expected
    assert len(audit["cases"]) == len(expected) == 43
