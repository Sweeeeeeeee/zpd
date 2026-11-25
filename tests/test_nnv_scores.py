import json
from types import SimpleNamespace

import pytest

from bench.latvia import nnv_scores


def layout(rows):
    return "\n".join([
        "Neklātienes nodarbības vidusskolēniem",
        nnv_scores.SCORE_TITLE,
        " ".join(nnv_scores.SCORE_HEADER),
        *["Synthetic Fixture  " + "  ".join(str(mark) for mark in marks) for marks in rows],
    ])


def test_parser_checks_totals_and_keeps_only_aggregate_scores():
    rows = [[7, 1, 2, 3, 4, 5, 6, 0, 28]] + [[0] * 9 for _ in range(14)]
    report = nnv_scores.parse_score_layout(layout(rows))
    assert report["participants"] == 15
    assert [i["total_points"] for i in report["items"]] == [7, 1, 2, 3, 4, 5, 6, 0]
    assert all(i["maximum_total_points"] == 105 for i in report["items"])
    assert report["items"][0]["score_histogram_0_to_7"] == [14, 0, 0, 0, 0, 0, 0, 1]
    assert report["items"][4]["homework"] == 2 and report["items"][4]["homework_item"] == 1
    assert "Synthetic" not in str(report) and "Fixture" not in str(report)


@pytest.mark.parametrize("rows", [
    [[0] * 9 for _ in range(14)],
    [[8, 0, 0, 0, 0, 0, 0, 0, 8]] + [[0] * 9 for _ in range(14)],
    [[7, 0, 0, 0, 0, 0, 0, 0, 6]] + [[0] * 9 for _ in range(14)],
])
def test_parser_rejects_bad_cohorts_bounds_and_row_totals_without_names(rows):
    with pytest.raises(ValueError) as caught:
        nnv_scores.parse_score_layout(layout(rows))
    assert "Synthetic" not in str(caught.value) and "Fixture" not in str(caught.value)


def test_goal_filter_never_replaces_the_first_hypothesis_valid_seed(monkeypatch):
    from newclid.jgex import problem_builder

    seen = []

    class Builder:
        def __init__(self, rng):
            self.seed = rng

        def with_problem(self, formulation):
            assert not formulation.goals
            return self

        def build(self, max_attempts_to_satisfy_goals_numerically):
            assert max_attempts_to_satisfy_goals_numerically == 1
            seen.append(("goal blind", self.seed))
            points = ((self.seed, 0), (2 + self.seed, 0), (self.seed, 2))
            return SimpleNamespace(points=[SimpleNamespace(name=name, num=SimpleNamespace(x=x, y=y))
                                           for name, (x, y) in zip("abc", points, strict=True)])

    def restored(text, seed):
        seen.append(("restored", seed))
        raise ValueError("fixture goal failure")

    monkeypatch.setattr(problem_builder, "JGEXProblemBuilder", Builder)
    monkeypatch.setattr(nnv_scores, "first_solver_geometry", restored)
    outcome = nnv_scores.choose_seed("a b c = triangle a b c ? perp a b a c", lambda p: p["a"].real > 0)
    assert seen == [("goal blind", 0), ("goal blind", 1), ("restored", 1)]
    assert outcome["status"] == "unrun" and outcome["seed"] == 1
    assert outcome["rejected"]["source_condition"] == [0]


def test_baseline_config_changes_only_the_selected_geometry_seed():
    baseline = nnv_scores.full_config(0)
    selected = nnv_scores.full_config(17)
    baseline["tools"]["ddar"]["options"]["seed"] = 17
    assert selected == baseline
    assert selected["search"]["max_depth"] == 0
    assert not selected["tools"]["heuristics"]["enabled"]
    assert selected["budget"]["time_s"] == 60 and selected["budget"]["memory_mb"] == 2048


def test_circle_followup_preserves_ar_and_deduction_limits():
    selected = nnv_scores.deduction_config("circles", 17)
    options = selected["tools"]["ddar"]["options"]
    rules = json.loads((nnv_scores.ROOT / options["config"]).read_text())
    assert options["seed"] == 17 and len(rules["enabled_rules"]) == 29 and rules["ar"]
    assert selected["search"]["max_depth"] == 0 and not selected["proposer_order"]
    assert selected["budget"] == nnv_scores.full_config(17)["budget"]


def test_comparison_preserves_unrun_and_error_cases_and_checks_identity(tmp_path):
    protocol_path = tmp_path / "protocol.json"
    protocol_path.write_bytes(nnv_scores.PROTOCOL.read_bytes())
    protocol = json.loads(protocol_path.read_text())
    marks = [7, 6, 5, 4, 3, 2, 1, 0]
    score = nnv_scores.parse_score_layout(layout([marks + [sum(marks)]] * 15))
    score["source"] = protocol["score_source"] + "#page=1"
    nnv_scores.write_json(tmp_path / "scores.json", score)
    expected = ("proved", "resource-limit", "builder-error", "unrun",
                "unproved", "proved", "unproved", "resource-limit")
    for specification in protocol["booklets"]:
        homework = specification["homework"]
        inputs = tmp_path / f"homework{homework}" / "inputs.json"
        prepared, results = [], []
        for item in specification["items"]:
            status = expected[item - 1]
            if status == "unrun":
                prepared.append({"item": item, "status": "unrun", "seed": None})
                results.append({"item": item, "status": "unrun", "reason": "fixture exclusion"})
                continue
            proof = status == "proved"
            prepared.append({"item": item, "status": "ready", "seed": 0,
                             "geometry_sha256": "same-root", "formalization_sha256": "same-input"})
            results.append({"item": item, "status": status, "seed": 0,
                            "root_geometry_sha256": "same-root", "formalization_sha256": "same-input",
                            "solved": proof, "proof": "fixture proof" if proof else None})
        nnv_scores.write_json(inputs, {"homework": homework, "source": specification["source"],
                                     "protocol_sha256": nnv_scores.sha256(protocol_path),
                                     "environment": "fixture", "cases": prepared})
        nnv_scores.write_json(inputs.with_name("results.json"), {"homework": homework,
                                   "input_sha256": nnv_scores.sha256(inputs), "cpu_affinity": [0], "cases": results})

    report = nnv_scores.compare_study(tmp_path)
    assert [r["solver_status"] for r in report["items"]] == list(expected)
    assert report["within_homework"] == [
        {"homework": 1, "pairs_with_exactly_one_proof_within_budget": 1,
         "proved_item_scored_higher": 1, "same_total": 0, "proved_item_scored_lower": 0},
        {"homework": 2, "pairs_with_exactly_one_proof_within_budget": 3,
         "proved_item_scored_higher": 2, "same_total": 0, "proved_item_scored_lower": 1},
    ]
    changed = tmp_path / "homework1" / "results.json"
    update = json.loads(changed.read_text())
    update["cases"][0]["root_geometry_sha256"] = "wrong-root"
    nnv_scores.write_json(changed, update)
    with pytest.raises(ValueError, match="Unverified input"):
        nnv_scores.compare_study(tmp_path)
