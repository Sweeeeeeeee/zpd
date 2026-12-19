"""Guard the exact choice of roots in a doubled right-angle step."""

from fractions import Fraction

from bench.scanner_replay import angle_fact, angle_follows


def test_doubled_right_angle_requires_independent_noncollinearity():
    ac, ao, bc, bo, co = ("a", "c"), ("a", "o"), ("b", "c"), ("b", "o"), ("c", "o")
    premises = [angle_fact(ac, ao, co, ac), angle_fact(bc, bo, co, bc), angle_fact(bo, ao)]
    perpendicular = angle_fact(ac, bc, turn=Fraction(1, 2))
    assert not angle_follows(premises, perpendicular)
    assert not angle_follows(premises, perpendicular, {("ncoll", ("a", "c", "o"))})
    witness = {("ncoll", ("a", "b", "c"))}
    assert angle_follows(premises, perpendicular, witness)
    assert not angle_follows(premises[:2], perpendicular, witness)
    assert not angle_follows(premises, angle_fact(ac, bc), witness)
