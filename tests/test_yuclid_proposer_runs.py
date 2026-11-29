"""Protect resume identities and geometric branch selection in the new follow-ups."""
from dataclasses import asdict

import pytest

from bench.latvia import yuclid_proposers as study
from bench.latvia.scan import write_json
from bench.latvia.yuclid_source_drawings import CYCLIC, DIAMETER, checks
from pipeline.solve import SolveResult


def test_reusing_record_requires_same_inputs_and_configuration(tmp_path, monkeypatch):
    result = SolveResult(solved=False, proof=None, wall_time=1, peak_memory_mb=1, cpu_time=1,
                         depth=1, failure_reason="not solved within depth 1")
    cfg = {"search": {"max_depth": 1}, "tools": {"heuristics": {"options": {"kinds": ["midpoint"]}}}}
    monkeypatch.setattr(study, "solve", lambda *args: result)
    assert study.measure(tmp_path, "case", "heuristics", "root ? goal", cfg, "first") == asdict(result)

    def prohibit_new_solve(*args):
        pytest.fail("A completed measurement must be reused or rejected")

    monkeypatch.setattr(study, "solve", prohibit_new_solve)
    assert study.measure(tmp_path, "case", "heuristics", "root ? goal", cfg, "first") == asdict(result)
    for other, fingerprint in ((cfg, "second"), (dict(cfg, tools={}), "first")):
        with pytest.raises(ValueError, match="different or unknown configuration"):
            study.measure(tmp_path, "case", "heuristics", "root ? goal", other, fingerprint)
    old_path = study.record(tmp_path, "case", "heuristics")
    write_json(old_path, dict(case="case", policy="heuristics", problem="root ? goal", result=asdict(result)))
    with pytest.raises(ValueError, match="unknown configuration"):
        study.measure(tmp_path, "case", "heuristics", "root ? goal", cfg, "first")


def test_convex_order_rejects_crossing_and_collinear_vertices():
    square = dict(a=(0, 0), b=(3, 0), c=(3, 2), d=(0, 2))
    assert all(checks(CYCLIC, square).values())
    assert not all(checks(CYCLIC, dict(square, b=square["c"], c=square["b"])).values())
    assert not all(checks(CYCLIC, dict(square, b=(1.5, 1))).values())


def test_minor_arc_rejects_opposite_arc_even_when_lengths_and_segments_pass():
    from math import cos, sin, pi
    p = lambda t: (cos(t), sin(t))
    pts = dict(m=(0, 0), x=(-1, 0), y=(1, 0), a=p(2*pi/3), b=(-0.3, 0), c=(0.3, 0),
               p=p(pi/3), q=p(5*pi/6))
    assert all(checks(DIAMETER, pts).values())
    invalid = checks(DIAMETER, dict(pts, p=p(-pi/3)))
    assert [name for name, passed in invalid.items() if not passed] == ["p_on_open_minor_arc_ay"]


def test_printed_subscript_and_rounded_coordinates():
    from bench.latvia.yuclid_source_drawings import check_printed_points

    drawing = {"points": {"o1": [0.123451, -0.678949]}}
    check_printed_points("bisector", "- O₁(0.1235, -0.6789)", drawing)
    with pytest.raises(ValueError, match="Printed and screened"):
        check_printed_points("bisector", "- O₁(0.1290, -0.6789)", drawing)


def test_trapezoid_screen_rejects_exterior_side_point():
    from bench.latvia.yuclid_source_drawings import TRAPEZOID

    pts = dict(a=(-1, 0), b=(1, 0), c=(2, 3), d=(-2, 3), x=(0, 1), y=(-4/3, 1))
    assert all(checks(TRAPEZOID, pts).values())
    assert not checks(TRAPEZOID, dict(pts, y=(-3, 6)))["Y_inside_AD"]


def test_native_transcript_must_prove_both_goals():
    proof = "# Goals\n\nAB = CD : Proved [5]\n\n# Proof:\n"
    study.check_native_goals("setup ? cong a b c d", proof)
    with pytest.raises(ValueError, match="each input goal"):
        study.check_native_goals("setup ? cong a b c d; perp a b c d", proof)
