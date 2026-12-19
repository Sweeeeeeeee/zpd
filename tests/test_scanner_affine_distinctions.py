"""Certify distinct endpoints only when the exact affine model forces them apart."""

from bench.scanner_certificate import calculate
from bench.scanner_replay import angle_fact, ratio_fact, segment, thales_follows, triangle_fact, triangle_rule_follows


def test_distinct_midpoints_follow_from_a_certified_triangle():
    problem = ("a b c = triangle a b c; m = midpoint m a b; n = midpoint n a c; d = free d"
               " ? cong a m b m")
    requests = (("n", "m"), ("d", "m"))
    without_basis = calculate(problem, distinct=requests)
    assert not without_basis.get("distinct")
    result = calculate(problem, noncollinear=(("a", "b", "c"),), distinct=requests)
    assert result["status"] == "verified"
    assert result["distinct"] == [{"points": ["m", "n"], "basis": ["a", "b", "c"],
                                   "coefficients": ["-1/2", "1/2"]}]


def test_parallel_cuts_scale_the_bases_of_the_two_triangles():
    premises = [("coll", ("a", "b", "p")), ("coll", ("a", "c", "q")), ("ncoll", ("a", "b", "c")),
                angle_fact(segment("b", "c"), segment("p", "q"))]
    expected = ratio_fact(segment("a", "b"), segment("b", "c"), segment("a", "p"), segment("p", "q"))
    wrong = ratio_fact(segment("a", "b"), segment("b", "c"), segment("a", "c"), segment("p", "q"))
    assert thales_follows(premises, expected)
    assert not thales_follows(premises, wrong)


def test_similar_triangle_ratios_do_not_need_the_directed_angle_orientation():
    ab, ac, pq, pr = ("a", "b"), ("a", "c"), ("p", "q"), ("p", "r")
    premises = [triangle_fact("similar", ("a", "b", "c"), ("p", "q", "r"))]
    assert triangle_rule_follows("r52", premises, ratio_fact(ab, ac, pq, pr), set())
    assert not triangle_rule_follows("r52", premises, ratio_fact(ab, ac, pr, pq), set())
    assert not triangle_rule_follows("r52", premises, angle_fact(ab, ac, pq, pr), set())
