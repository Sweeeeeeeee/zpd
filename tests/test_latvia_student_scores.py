import json
from collections import Counter

import pytest

from bench.latvia.student_scores import NATIONAL_2025_PENDING, ROOT, publication_scores, score_audit


@pytest.fixture(scope="module")
def audit():
    return score_audit(ROOT)


def test_verified_score_cases_use_their_own_grades_and_runs(audit):
    newest = audit["rows"][-1]
    assert newest["name"] == "latvia/national/2024-25_75/grade09/p2"
    assert (newest["participants"], newest["mean"], newest["rank_by_mean"]) == (73, 359 / 73, 4)
    assert newest["n_code_rows"] == 4
    assert newest["unattempted_percent"] is None
    configs = newest["configurations"]
    assert Counter(r["original"] for r in configs.values()) == {
        "deduction engine failed: TypeError: unhashable type: 'LineMerge'": 18,
    }
    assert {name for name, row in configs.items() if row["merge_retry"] == "proved"} == {
        "full-combined", "full-deduction", "full-heuristics",
    }
    pending = json.loads((ROOT / NATIONAL_2025_PENDING).read_text())
    assert pending["item_means"][1] == 51 / 67
    assert pending["name"] not in {item["name"] for item in audit["rows"]}
    saved = ROOT / "results/latvia-audit/official-scores/matched-runs.json"
    assert json.loads(saved.read_text()) == audit
    rows = publication_scores(ROOT)
    assert [(row["original"], row["revised"]) for row in rows] == [
        ("proved", "proved"), ("errors", "timeouts"), ("errors", "proved"),
    ]
    assert [(r["mean"], r["rank_by_mean"]) for r in rows[:2]] == [(3.92, 2), (5.69, 1)]
    assert rows[-1]["full_marks_percent"] == 39.7


def test_frozen_working_set_has_no_ordinary_contest_within_cohort_pairs(audit):
    scope = audit["cohort_scope"]
    assert scope["ordinary_occurrences"] == scope["ordinary_edition_grade_cells"] == 55
    assert scope["ordinary_possible_pairs"] == []
    assert scope["selection_occurrences"] == 11
    assert {
        edition: [(row["study_id"].rsplit("/", 1)[-1], row["day"]) for row in items]
        for edition, items in scope["selection_edition_candidates"].items()
    } == {
        "2021_bw": [("p10", None), ("p9", None)],
        "2023_imo": [("p5", "2"), ("p3", "3")],
        "2024_imo": [("p1", "2"), ("p3", "3")],
    }
