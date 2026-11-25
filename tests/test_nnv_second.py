from math import sqrt

from bench.latvia.nnv_second import FORMALIZATIONS, inside_segment, source_conditions


def test_second_book_encodes_all_four_scoring_columns():
    expected = {
        5: "coll s p q",
        6: "perp v m a m",
        7: "cyclic p q s t",
        8: "coll a f p",
    }
    assert {item: text.split("?")[1].strip() for item, text in FORMALIZATIONS.items()} == expected
    for item, text in FORMALIZATIONS.items():
        assert expected[item] not in text.split("?")[0]


def test_guard_requires_strict_segment_interior():
    assert inside_segment(0.5 + 0.5j, 0, 1 + 1j)
    assert not inside_segment(1 + 1j, 0, 1 + 1j)
    assert not inside_segment(1.5 + 1.5j, 0, 1 + 1j)
    assert not inside_segment(0.5 + 0.7j, 0, 1 + 1j)


def test_square_circle_source_conditions():
    p, q = ((1 + sign * sqrt(6) / 2) * (1 + 1j) for sign in (1, -1))
    coords = dict(a=-1, b=-1j, c=1, d=1j, s=0, u=2j, v=2, p=p, q=q)
    assert source_conditions(5, coords)
    assert not source_conditions(5, {**coords, "q": p})


def test_tangent_at_a_source_conditions():
    coords = dict(a=2j, b=-1, c=1, m=0, n=1j, u=-1 + 1.5j, p=-0.8 + 0.4j, v=-0.5)
    assert source_conditions(6, coords)
    assert not source_conditions(6, {**coords, "p": -1.2 - 0.4j})


def test_secant_must_cross_both_tangent_segments():
    coords = dict(a=5 / 3, b=0.6 + 0.8j, c=0.6 - 0.8j, o=0,
                  k=0.8 + 0.65j, l=0.8 - 0.65j, p=0.8 + 0.6j, q=0.8 - 0.6j,
                  s=0.6 + 0.5j, t=0.6 - 0.5j)
    assert source_conditions(7, coords)
    assert not source_conditions(7, {**coords, "k": coords["b"]})


def test_double_intersection_uses_the_nonshared_point():
    coords = dict(a=2j, b=-1, c=1, f=0, u=1j, m=-0.8 + 0.4j, n=0.8 + 0.4j,
                  x=2j / 9, v=-17 / 36 - 1j / 72, w=17 / 36 - 1j / 72, p=-1j / 4)
    assert source_conditions(8, coords)
    assert not source_conditions(8, {**coords, "p": coords["x"]})
