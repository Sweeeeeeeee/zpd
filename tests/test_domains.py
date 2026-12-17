"""Geometry domains and the easy setting (task 6), and the engine fixes they need."""

import json

import pytest

import bench.store as store
from ddar.rule_config import DDARConfig, coverage_warnings
from ddar.domains import catalog, domain_config
from ddar.runner import solve_jgex
from pipeline.solve import Budget, config_budget
from pipeline.tools import ROOT

DOMAINS = ["full", "circles", "no_similarity"]
SIMILARITY = {"r07", "r34", "r35", "r52", "r53", "r60", "r61", "r62", "r63", "r68", "r69"}
ORTHO_REFLECTION = "a b c = triangle a b c; h = orthocenter h a b c; d = reflect d h b c ? cyclic a b c d"


def ddar_domain(name):
    return DDARConfig.from_json(ROOT / f"ddar/configs/domains/{name}.json")


def test_domains_are_subsets_of_full_and_come_with_and_without_ar():
    full = set(ddar_domain("full").rule_ids())
    assert coverage_warnings(ddar_domain("full")) == []
    circles = set(ddar_domain("circles").rule_ids())
    assert circles < full and {"r03", "r04", "r15", "r49"} <= circles
    assert not circles & (SIMILARITY | {"r36", "r37", "r64", "r65", "r66", "r67", "r85", "r86"})
    assert set(ddar_domain("no_similarity").rule_ids()) == full - SIMILARITY
    for name in DOMAINS:
        with_ar, without = ddar_domain(name), ddar_domain(f"{name}_no_ar")
        assert with_ar.ar and not without.ar and with_ar.rule_ids() == without.rule_ids()
        assert with_ar.engine == "python"   # yuclid cannot switch rules off


def test_scanner_topics_are_distinct_executable_subsets_and_keep_historical_rules():
    full = set(ddar_domain("full").rule_ids())
    topics = [domain for domain in catalog()["domains"] if not domain["archived"]]
    unique = {tuple(domain["rules"]) for domain in topics}
    assert len(unique) == len(topics) > 10
    for domain in catalog()["domains"]:
        config = DDARConfig.from_dict(domain_config(domain["id"], "angles"))
        assert config.rule_ids() == sorted(domain["rules"]) and config.ar == "angles"
        if domain["archived"]:
            assert config.rule_ids() == ddar_domain(domain["id"]).rule_ids()
        else:
            assert 0 < len(domain["rules"]) and set(domain["rules"]) < full
            # r83–r90 require native equation predicates missing in Newclid's Python engine.
            assert not set(domain["rules"]) & {f"r{i}" for i in range(83, 91)}
    for choice in ("angle", 0, 1, None):
        with pytest.raises(ValueError):
            domain_config("midpoints", choice)
    with pytest.raises(ValueError):
        DDARConfig.from_dict({"engine": "yuclid", "ar": "angles"})


def test_angle_and_ratio_tables_act_independently_on_the_same_four_points():
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    from newclid.problem import PredicateConstruction
    from ddar.engine import build_solver

    checks = [
        ("para a b c d", ("perp a b b c", "perp b c c d"), "angles"),
        ("cong a b c d", ("cong a b b c", "cong b c c d"), "ratios"),
    ]
    for goal, givens, needed in checks:
        # Use the square only for its coordinates. Restrict its formal assumptions
        # to two premises and remove all theorem rules to isolate the AR table.
        setup = JGEXProblemBuilder(rng=0).with_problem_from_txt("a b c d = isquare a b c d ? " + goal).build()
        setup = setup.model_copy(update={"assumptions": tuple(PredicateConstruction.from_str(g) for g in givens)})
        for mode in ("none", "angles", "ratios", "all"):
            config = DDARConfig.from_dict({"ar": mode, "enabled_rules": []})
            assert build_solver(setup, config).run() == (mode in ("all", needed))


@pytest.mark.parametrize("name", DOMAINS + [d + "_no_ar" for d in DOMAINS])
def test_easy_setting(name):
    path = ROOT / f"pipeline/configs/domains/{name}.json"
    config = json.loads(path.read_text())
    assert config["search"]["max_depth"] == 1
    assert config["tools"]["ddar"]["options"]["config"] == f"ddar/configs/domains/{name}.json"
    assert config_budget(path) == Budget(time_s=60, memory_mb=2048, cpu_s=0)
    assert config_budget(path, time_s=120) == Budget(time_s=120, memory_mb=2048, cpu_s=0)
    assert store.settings_summary(path)["budget"] == {"time_s": 60, "memory_mb": 2048, "cpu_s": 0}


def test_config_without_budget_gets_defaults():
    assert config_budget(ROOT / "pipeline/configs/ddar_only.json") == Budget()


def test_ar_traceback_is_completed_for_the_proof():
    # Newclid alone: "Could not find premises for AR deduction" while writing the proof
    result = solve_jgex(ORTHO_REFLECTION, ddar_domain("circles"))
    assert result["success"]


def test_reflected_triangles_imply_equality_of_corresponding_sides():
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    from newclid.problem import PredicateConstruction
    from ddar.engine import build_solver

    figure = "a b c = triangle a b c; p = reflect p a b c ? cong a c p c"
    setup = JGEXProblemBuilder(rng=0).with_problem_from_txt(figure).build()
    # Saglabā koordinātas, bet par vienīgo pieņēmumu dod ABC un PBC vienādību.
    assumption = PredicateConstruction.from_str("contrir a b c p b c")
    setup = setup.model_copy(update={"assumptions": (assumption,)})
    solver = build_solver(setup, DDARConfig(engine="python", enabled_rules=["r78"], ar=False))
    assert solver.run()
    goal, = solver.proof_state.goals
    assert solver.proof_state.graph.hyper_graph[goal].rule.id == "r78"


def test_congruence_ratio_mapper_preserves_newclid_predicates_and_premises():
    from newclid.jgex.problem_builder import JGEXProblemBuilder

    from ddar.engine import build_solver, prepare_rule

    figure = ("a b c = triangle a b c; o = circle o a b c; p = on_circle p o a; "
              "q = on_circle q o b ? cong o p o a")
    config = DDARConfig(engine="python", enabled_rules=["r79"], ar=False)
    rule, = map(prepare_rule, config.rules())
    legacy = rule.model_copy(update={"id": "legacy-r79"})

    def applications(version):
        setup = JGEXProblemBuilder(rng=0).with_problem_from_txt(figure).build()
        state = build_solver(setup, config).proof_state
        return {(dep.predicate, dep.premises) for dep in state.match_theorem(version)}

    expected = applications(legacy)
    assert expected
    assert applications(rule) == expected
