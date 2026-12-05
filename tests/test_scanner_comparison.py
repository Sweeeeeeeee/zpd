from copy import deepcopy

import pytest

from bench.scanner_comparison import compare


def test_paired_report_requires_every_goal_and_keeps_unfinished_and_excluded_groups():
    ids = ["a1", "a2", "b", "c"]
    complete = {"status": "transcript", "proof": "steps", "independently_verified": True,
                "goal_certificate": {"status": "verified"}, "transcript_check": {"status": "verified"},
                "local_elapsed_s": 2}
    no_proof = {"status": "search_exhausted", "independently_verified": False, "local_elapsed_s": 8}
    report = {"inputs": [{"id": key} for key in ids], "results": []}
    for key in ids:
        for policy in ("deduction", "one_point"):
            if key == "c" and policy == "one_point":
                continue
            success = key == "a1" or (key == "a2" and policy == "one_point") or (key == "b" and policy == "deduction")
            result = deepcopy(complete if success else no_proof)
            report["results"].append({"id": key, "domain": "full", "ar_mode": "all", "policy": policy, "result": result})
    groups = {"A": ["a1", "a2"], "B": ["b"], "C": ["c"], "D": []}
    result = compare(report, "full", "all", groups)
    assert result["groups"] == 4 and result["net_in_complete_pairs"] == 0
    assert result["counts"] == {"gain": 1, "loss": 1, "both": 0, "neither": 0, "incomplete": 1, "excluded": 1}
    assert result["times"]["deduction"]["p95_local_s"] == 8
    del report["results"][0]["result"]["local_elapsed_s"]
    assert compare(report, "full", "all", groups)["times"]["deduction"]["p95_local_s"] is None
    report["results"][0]["result"]["transcript_check"] = {"status": "unchecked"}
    with pytest.raises(ValueError, match="trūkst"):
        compare(report, "full", "all", groups)


def test_paired_report_rejects_duplicate_attempts_or_missing_members():
    row = {"id": "a", "domain": "full", "ar_mode": "all", "policy": "deduction", "result": {"status": "invalid_input"}}
    report = {"inputs": [{"id": "a"}], "results": [row, row]}
    with pytest.raises(ValueError, match="atkārtots"):
        compare(report, "full", "all")
    with pytest.raises(ValueError, match="vienā grupā"):
        compare(report, "full", "all", {"excluded": []})


def test_strict_pairs_preserve_groups_with_wrong_figures_or_unmatched_inputs():
    text = "a b = segment a b ? cong a b a b"
    figure = [["a", 0, 0], ["b", 1, 0]]
    inputs = [{"id": name, "input": text} for name in ("first", "second")]
    results = [{"id": item["id"], "domain": "full", "ar_mode": "all", "policy": policy,
                "result": {"status": "saturated", "input": text, "original_figure": deepcopy(figure)}}
               for item in inputs for policy in ("deduction", "one_point")]
    report = {"inputs": inputs, "results": results}
    groups = {"one source": ["first", "second"]}
    results[1]["result"]["original_figure"].reverse()
    assert compare(report, "full", "all", groups, check_figures=True)["counts"]["neither"] == 1
    results[2]["result"]["original_figure"][1][1] = 2
    audit = compare(report, "full", "all", groups, check_figures=True)
    assert audit["groups"] == audit["counts"]["unmatched_figure"] == 1
    assert audit["pairs"][0]["figure_issues"][0]["id"] == "second"
    assert audit["counts"]["neither"] == audit["net_in_complete_pairs"] == 0
    results[2]["result"]["input"] = "other"
    assert "saistība" in compare(report, "full", "all", groups, check_figures=True)["pairs"][0]["figure_issues"][0]["reason"]
