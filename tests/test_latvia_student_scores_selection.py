import hashlib
import json
from types import SimpleNamespace

import pytest

from bench.latvia import score_selection
from bench.latvia.score_selection import EVIDENCE, aggregate_scores, exact_counterexample
from bench.latvia.scan_plan import sha256

HEADER = "Klase Kods 1.u. 2.u. 3.u. 4.u. 5.u. 6.u. 7.u. 8.u. 1. 2. 3. 4. NNV 1. d 2. d 3.d. Kopā"


def test_score_row_aggregation_excludes_missing_days_and_preserves_no_codes():
    complete = "11 MAT-2025-001 0 0 0 4 0 0 0 0 0 0 7 0 1 4 0 7 12"
    partial = "9 MAT-2025-002 0 0 0 4 0 0 0 0 0 4 0 4"
    result = aggregate_scores("\n".join([HEADER, complete, partial]))
    assert result == {
        "published_rows": 2,
        "numeric_row_width_counts": {12: 1, 17: 1},
        "matched_rows": 1,
        "item_histograms": [{4: 1}, {7: 1}],
        "item_totals": [4, 7],
        "paired_difference_histogram_day3_minus_day1": {3: 1},
    }
    for rows, error in [
        ([complete, complete], "repeated participant"),
        ([complete.removesuffix("12") + "13"], "mismatched total"),
        ([partial], "No complete"),
    ]:
        with pytest.raises(ValueError, match=error):
            aggregate_scores("\n".join([HEADER, *rows]))


def test_archived_selection_scope_and_exact_unsigned_counterexample():
    measurements = json.loads((EVIDENCE / "measurements.json").read_text())
    assert measurements["design_sha256"] == sha256(EVIDENCE / "design.json")
    assert measurements["unsigned_counterexample"] == exact_counterexample()
    assert measurements["unsigned_counterexample"]["w"] == ["875/5952", "1915/17856"]
    for run in measurements["preflight"].values():
        assert sum(run["counts"].values()) == 256
        assert run["counts"]["goal_holds"] == len(run["source_valid_seeds"]) > 0
        assert run["chosen_seed"] == min(run["source_valid_seeds"])
    assert set(measurements["runs"]) == {"day1-p4-directed", "day3-p3"}
    assert all(row["solved"] is False and row["failure_reason"] == "time limit (60s)"
               for row in measurements["runs"].values())
    day3 = measurements["preflight"]["day3-p3"]
    verified = measurements["run_execution"]["day3-p3"]
    coordinates_sha = hashlib.sha256(json.dumps(day3["chosen_coordinates"], sort_keys=True).encode()).hexdigest()
    assert verified["diagram_seed"] == day3["chosen_seed"] == 137
    assert verified["deduction_setup_sha256"] == coordinates_sha
    day1 = measurements["preflight"]["day1-p4-directed"]
    posthoc = measurements["posthoc_deduction_setup_checks"]["day1-p4-directed"]
    coordinates_sha = hashlib.sha256(json.dumps(day1["chosen_coordinates"], sort_keys=True).encode()).hexdigest()
    assert posthoc["diagram_seed"] == day1["chosen_seed"] == 7
    assert posthoc["deduction_setup_sha256"] == coordinates_sha
    assert posthoc["reproduced_saved_goal_blind_coordinates"] is True


def test_first_source_admissible_seed_is_kept_when_its_goal_fails(monkeypatch):
    from newclid.jgex import problem_builder

    class Builder:
        def __init__(self, rng):
            self.seed = rng

        def with_problem(self, formulation):
            assert not formulation.goals
            return self

        def build(self, **kwargs):
            t = (0, 2) if self.seed == 0 else (1, 1)
            points = [SimpleNamespace(name=name, num=SimpleNamespace(x=x, y=y))
                      for name, (x, y) in zip("abct", [(0, 0), (1, 0), (0, 1), t])]
            return SimpleNamespace(points=points)

    monkeypatch.setattr(problem_builder, "JGEXProblemBuilder", Builder)
    monkeypatch.setattr(score_selection, "SEEDS", range(2))
    monkeypatch.setattr(score_selection, "source_conditions", lambda case, coords: True)

    audit = score_selection.preflight("day3-p3")
    assert audit["source_valid_seeds"] == [0, 1]
    assert audit["chosen_seed"] == 0
    assert audit["chosen_coordinates"]["t"] == [0, 2]
    assert audit["counts"] == {"goal_failed": 1, "goal_holds": 1}
