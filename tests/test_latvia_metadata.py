"""Working-set metadata preserves the frozen study and its archival identities."""

from collections import Counter

import pytest

from bench.latvia.metadata import OUTPUT, ROOT, build_metadata, render_metadata


@pytest.fixture(scope="module")
def records():
    return {row["study_id"]: row for row in build_metadata()}


def test_working_set_and_generated_metadata(records):
    assert len(records) == 80
    assert Counter(row["translation_stage"] for row in records.values()) == {
        "accepted": 65, "review": 10, "rejected": 5,
    }
    assert sum(len(row["occurrences"]) for row in records.values()) == 81
    assert (ROOT / OUTPUT).read_bytes() == render_metadata(list(records.values())).encode("utf-8")


@pytest.mark.parametrize(
    ("season", "study_grade", "official_grade", "page"),
    [("2005-06_56", "12", "11", 2), ("2008-09_59", "10", "9", 1)],
)
def test_grade_comes_from_the_official_statement(records, season, study_grade, official_grade, page):
    study_id = f"latvia/national/{season}/grade{study_grade}/p4"
    entry = records[study_id]["occurrences"][0]
    assert entry["catalog_id"] == f"latvia/national/{season}/grade{official_grade.zfill(2)}/p4"
    assert entry["difficulty_proxies"] == {"grade": official_grade, "item_position": 4}
    assert entry["source_attribution"]["source_url"].endswith(f"#page={page}")
    assert entry["official_solution"]["item_evidence"]["item_label"] == f"{official_grade}.4"


def test_archival_duplicate_keeps_both_occurrences(records):
    case = records["latvia/regional/1990-91_41/grade08/p2"]
    first, second = case["occurrences"]
    assert first["printed_label"] == "41.17"
    assert second["printed_label"] == "42.17"
    assert first["difficulty_proxies"] == second["difficulty_proxies"] == {"grade": "8", "item_position": 2}
    assert first["statement_source_url"] != second["statement_source_url"]
    assert first["official_solution"]["item_evidence"] != second["official_solution"]["item_evidence"]


def test_same_formalization_detected_across_archival_editions(records):
    early = "latvia/national/1977-78_28/grade11/p4"
    later = "latvia/national/2021-22_72/grade10/p2"
    assert {study_id: row["same_formalization_as"] for study_id, row in records.items()
            if row["same_formalization_as"]} == {early: [later], later: [early]}
    assert records["latvia/national/2005-06_56/grade12/p4"]["same_formalization_as"] is None


def test_evidence_distinctions(records):
    occurrence = records["latvia/open/1976-77_04/grade10/p1"]["occurrences"][0]
    assert occurrence["official_solution"]["item_evidence"]["kind"] == "hint"
    assert occurrence["official_scores"] == {"status": "unknown", "item_evidence": None}
    occurrence = records["latvia/national/2015-16_66/grade09/p2"]["occurrences"][0]
    assert occurrence["official_scores"]["status"] == "item_verified"
    score = occurrence["official_scores"]["item_evidence"]
    assert (score["mean_points"], score["participants"], score["max_points"]) == (3.92, 81, 10)
    assert score["source_url"].endswith("#page=147")


@pytest.mark.parametrize(("grade", "participants"), [("09", 73), ("12", 67)])
def test_2025_scores_match_their_grade_cohorts(records, grade, participants):
    study = records[f"latvia/national/2024-25_75/grade{grade}/p2"]
    assert study["translation_stage"] == ("accepted" if grade == "09" else "review")
    score = study["occurrences"][0]["official_scores"]["item_evidence"]
    assert score["participants"] == participants
    assert score["locator"] == {"workbook_sheet": "Sheet1", "workbook_item_column": "F"}
