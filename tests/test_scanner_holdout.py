"""Source-domain checks do not run the solver or evaluate the target."""
import pytest

from bench.scanner_holdout import check_segment_divisions
from bench.scanner_placements import check_drawing, convex, internal_bisector, opposite, segment


def test_endpoint_distances_distinguish_the_two_sides_of_a_line_segment():
    source = {"point": "x", "from": "a", "to": "b", "parameter": "1/3"}
    check_segment_divisions("x = rconst a b a x 3/1, rconst b a b x 3/2", [source])
    with pytest.raises(ValueError, match="signed segment division"):
        check_segment_divisions("x = rconst a b a x 3/1, rconst a b b x 3/4", [source])
    check_segment_divisions("x = rconst a b a x 3/1, rconst a b b x 3/4",
                            [{**source, "parameter": "-1/3"}])


def test_agreeing_projection_does_not_establish_that_a_point_is_on_the_line():
    source = {"point": "x", "from": "a", "to": "b", "parameter": "1/2"}
    with pytest.raises(ValueError, match="signed segment division"):
        check_segment_divisions("x = rconst a b a x 1/1, rconst a b b x 1/1", [source])


def test_source_branch_checks_detect_wrong_intersections():
    a, b, c = 0j, 2+0j, 2j
    assert internal_bisector(1+1j, a, b, c)
    for wrong in (-1-1j, 1-1j, 1+0.5j):
        assert not internal_bisector(wrong, a, b, c)
    with pytest.raises(ValueError, match="Sakrīt punkti"):
        internal_bisector(a, a, b, c)
    assert convex(a, b, 2+2j, c)
    assert not convex(a, 2+2j, b, c)
    assert opposite(a, b, 1+1j, 1-1j)
    assert not opposite(a, b, 1+1j, 2+1j)
    assert not opposite(a, b, 1+1j, 1+0j)
    assert segment(1+0j, a, b)
    assert not segment(b, a, b)
    assert segment(b, a, b, closed=True)
    assert not segment(3+0j, a, b, closed=True)


def test_saved_figure_check_binds_to_reviewed_input_and_ignores_outcome():
    from hashlib import sha256

    text = "synthetic input for placement check"
    row = {"placement_review": {"draft_sha256": sha256(text.encode()).hexdigest(),
                                "checks": [["different q b", "Q and B must differ."]]}}
    data = {"input": text, "original_figure": [["a", 0, 0], ["b", 1, 0], ["c", 0, 1], ["q", 1, 0]],
            "independently_verified": True}
    assert check_drawing(row, data) == ["Q and B must differ."]
    data["original_figure"][-1][1] = -1
    assert check_drawing(row, data) == []
    with pytest.raises(ValueError, match="ievade atšķiras"):
        check_drawing(row, {**data, "input": "a different input"})
