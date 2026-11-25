"""Check literal constant handling against Newclid's rule matcher."""
from fractions import Fraction

import pytest
from newclid.jgex.problem_builder import JGEXProblemBuilder
from newclid.rule_matching.mapping_matcher import FilterMapper

from ddar.engine import SkipDegenerateMapper, build_solver
from ddar.rule_config import DDARConfig, RULES_BY_ID


@pytest.mark.parametrize("end", ["a", "b"])
def test_midpoint_rule_proves_each_half(end):
    problem = f"a b = segment a b; m = midpoint m a b ? rconst m {end} a b 1/2"
    setup = JGEXProblemBuilder(rng=0).with_problem_from_txt(problem).build()
    config = DDARConfig(engine="python", enabled_rules=["r51"], ar=False)
    solver = build_solver(setup, config)

    assert solver.run()
    goal, = solver.proof_state.goals
    assert goal.value in (Fraction(1, 2), Fraction(2))  # Canonical order can invert the ratio.
    assert solver.proof_state.graph.hyper_graph[goal].rule.id == "r51"


def test_unbound_point_variable_is_never_replaced_by_its_spelling(monkeypatch):
    monkeypatch.setattr(FilterMapper, "mappings", lambda *args: iter([{"A": "a", "B": "b"}]))
    mapper = SkipDegenerateMapper()

    assert list(mapper.mappings(RULES_BY_ID["r51"], ["a", "b"], None)) == []


@pytest.mark.parametrize("rule_id", [f"r{i}" for i in range(83, 91)])
def test_native_equations_are_filtered_before_python_matching(monkeypatch, rule_id):
    def fail(*args):
        pytest.fail("unsupported equation reached the Python matcher")

    monkeypatch.setattr(FilterMapper, "mappings", fail)

    assert list(SkipDegenerateMapper().mappings(RULES_BY_ID[rule_id], [], None)) == []
