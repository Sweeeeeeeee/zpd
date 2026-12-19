import pytest

from pipeline.translate import UntranslatableAux, aux_to_clauses


@pytest.mark.parametrize("arguments", [
    "a b a c a b b d",
    "a c a b d b a b",
    "b d a b a c a b",
    "a b d b a b a c",
])
def test_translate_angle_locus_preserves_all_equivalent_positions(arguments):
    names = {name: name for name in "abc"}
    clause, = aux_to_clauses(f"d : eqangle {arguments}", names)
    assert clause == "d = on_aline0 d a b a c a b b"


def test_translate_angle_locus_rejects_an_undefined_reference_direction():
    with pytest.raises(UntranslatableAux, match="degenerate line"):
        aux_to_clauses("d : eqangle a a a c a b b d", {name: name for name in "abc"})
