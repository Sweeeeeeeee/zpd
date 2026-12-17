"""Check which reorderings the held-out figure audit recognizes."""

from bench.difficulty_training_neighbors import same_figure_with_reordered_clauses


def test_symmetric_figure_audit_keeps_ratio_segment_swaps_coupled():
    anchors = tuple(((i,), ((f"anchor_{i}", (i,)),)) for i in range(8))

    def figure(args):
        return (*anchors, ((8,), (("eqratio", args),)))

    original = figure(tuple(range(8)))
    endpoints = figure((1, 0, 3, 2, 5, 4, 7, 6))
    both_ratios_reversed = figure((2, 3, 0, 1, 6, 7, 4, 5))
    one_ratio_reversed = figure((2, 3, 0, 1, 4, 5, 6, 7))
    assert not same_figure_with_reordered_clauses(original, endpoints)
    assert same_figure_with_reordered_clauses(original, endpoints, symmetric_arguments=True)
    assert same_figure_with_reordered_clauses(original, both_ratios_reversed, symmetric_arguments=True)
    assert not same_figure_with_reordered_clauses(original, one_ratio_reversed, symmetric_arguments=True)
