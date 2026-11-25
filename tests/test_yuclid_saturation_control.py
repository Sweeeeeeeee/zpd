from dataclasses import asdict

import pytest

from bench.latvia.scan import write_json
from bench.latvia.yuclid_saturation_control import CONDITIONS, DEFAULT, add_construction, collect, control_inputs
from pipeline.solve import SolveResult


def test_predeclared_constructor_keeps_frozen_collinearity_goal():
    plan, problems, metadata = control_inputs()
    original, aided = (problems[key] for key in CONDITIONS)
    before, goal = original.split(" ? ")
    after, aided_goal = aided.split(" ? ")
    assert goal == aided_goal == "coll x a c"
    assert after == f"{before}; {plan['intervention']}"
    assert plan["budget"]["time_s"] == 8 and metadata["runtime"]["cpu_affinity"] == [11]
    with pytest.raises(ValueError, match="fresh predeclared"):
        add_construction("z = free z; a c = segment a c ? coll a c z", plan["intervention"])


def test_collect_requires_the_matched_input_and_execution_manifest(tmp_path):
    result = SolveResult(True, "proof", 1, 180, 0.5, 0, tools_used=["ddar"], ddar_calls=1)
    problem = "frozen"
    label = CONDITIONS[0]
    metadata = {"plan_sha256": "plan"}
    row = {"condition": label, "problem": problem, "execution": metadata, "result": asdict(result)}
    output = tmp_path / f"{label}.json"
    write_json(output, row)
    assert collect(tmp_path, metadata, {label: problem})[label]["outcome"] == "proved"

    with pytest.raises(ValueError, match="Invalid stored matched result"):
        collect(tmp_path, metadata, {label: "different"})


def test_baltic_way_plan_appends_one_constructor_with_independent_inputs():
    plan, problems, _ = control_inputs(DEFAULT / "bw2022/plan.json")
    before, goal = problems["unaugmented"].split(" ? ")
    after, aided_goal = problems["parallelogram_pcq"].split(" ? ")
    assert goal == aided_goal == "coll c r k"
    assert plan["intervention"].split() == ["e", "=", "parallelogram", "e", "p", "c", "q"]
    assert after == f"{before}; {plan['intervention']}"
