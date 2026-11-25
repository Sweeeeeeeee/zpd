import pytest

from bench.latvia.rule_addback import FULL, REDUCED, cell_path, source_plan, summarize
from bench.latvia.scan import write_json


def test_restore_every_subset_of_rules_cited_in_original_full_proofs():
    plan, rules = source_plan()
    expected = {
        "latvia/national/2015-16_66/grade09/p2": ["r53", "r63"],
        "latvia/regional/2015-16_66/grade11/p3": ["r34"],
        "latvia/school/1987-88_38/grade07/p2": ["r53", "r61"],
    }
    assert {case["name"]: case["cited_removed_rules"] for case in plan["cases"]} == expected
    base = set(rules[REDUCED]["enabled_rules"])
    for case in plan["cases"]:
        assert case["variants"][0] == REDUCED
        assert case["variants"][-1] == FULL
        subsets = [frozenset(plan["variants"][v]["restored_rules"]) for v in case["variants"][:-1]]
        assert len(set(subsets)) == 2 ** len(expected[case["name"]])
        for variant, subset in zip(case["variants"][:-1], subsets, strict=True):
            assert subset <= set(expected[case["name"]])
            assert base | subset == set(rules[variant]["enabled_rules"])
            assert rules[variant]["ar"] is True


def test_partial_resume_reader_detects_changed_input_and_disabled_rule(tmp_path):
    plan, _ = source_plan()
    case = plan["cases"][0]
    label = "restore-r53"
    path = cell_path(tmp_path, case, label)
    row = {
        "name": case["name"], "config": label,
        "formalization_sha256": case["formalization_sha256"],
        "rule_config_sha256": plan["variants"][label]["rule_config_sha256"],
        "result": {"solved": True, "proof": "deduction", "failure_reason": None, "depth": 0, "aux": [],
                   "rules_in_proof": {"r53": 1}, "wall_time": 2, "load_time": 0.5, "cpu_time": 1,
                   "peak_memory_mb": 200},
    }
    write_json(path, row)
    partial = summarize(tmp_path, plan)
    assert not partial["complete"] and partial["expected"] == 13 and partial["attempts"] == 1
    assert partial["rows"][0]["cited_restored_rules"] == ["r53"]

    write_json(path, {**row, "formalization_sha256": "changed"})
    with pytest.raises(ValueError, match="differs from the experiment plan"):
        summarize(tmp_path, plan)

    write_json(path, {**row, "result": {**row["result"], "rules_in_proof": {"r63": 1}}})
    with pytest.raises(ValueError, match="disabled rule"):
        summarize(tmp_path, plan)

    write_json(path, row)
    write_json(tmp_path / "records" / "unplanned.json", row)
    with pytest.raises(ValueError, match="unplanned experiment record"):
        summarize(tmp_path, plan)
