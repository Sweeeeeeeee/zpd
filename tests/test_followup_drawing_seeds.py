from bench.latvia.followup_drawing_seeds import (
    archive_evidence,
    new_builder,
    select_cases,
    trace_build,
    unbuilt_cells,
    unbuilt_overview,
)
from bench.latvia.scan import accepted_cases


def test_drawing_followup_counts_contest_and_literal_formalizations():
    evidence, selected = archive_evidence()
    assert evidence["by_contest_id"]["unproved"]["cases"] == 43
    assert evidence["by_exact_formalization"]["unproved"]["cases"] == 42
    assert evidence["by_contest_id"]["proved"]["cases"] == 22
    assert list(range(32, 96)) == evidence["seeds"]
    assert len(selected) == 3
    assert len(unbuilt_cells(evidence)) == 220


def test_seed_selection_excludes_invalid_draws_and_identical_formalizations():
    def row(name, digest, status, unbuilt, degenerate, failed):
        return {
            "name": name,
            "formalization_sha256": digest,
            "archive_status": status,
            "unbuilt": unbuilt,
            "degenerate": degenerate,
            "failed_goals": [{"seed": s, "goals": ["cong a b a c"]} for s in failed],
            "all_goals_hold": 6 - len(unbuilt) - len(degenerate) - len(failed),
        }

    candidates = [
        row("a", "1", "unproved", [2, 3], [0], [1]),
        row("a-copy", "1", "unproved", [2, 3], [0], [1]),
        row("b", "2", "unproved", [1, 3], [], []),
        row("c", "3", "proved", [0, 1, 2, 3, 4], [], []),
        row("d", "4", "unproved", [], [], []),
        row("e", "5", "unproved", [4], [], []),
        row("f", "6", "unproved", [5], [], []),
    ]

    assert select_cases(candidates, range(6)) == [
        {"name": "a", "archived_unbuilt": 2, "seeds": {"all_goals_hold": 4, "unbuilt": 2}},
        {"name": "b", "archived_unbuilt": 2, "seeds": {"all_goals_hold": 0, "unbuilt": 1}},
        {"name": "e", "archived_unbuilt": 1, "seeds": {"all_goals_hold": 0, "unbuilt": 4}},
    ]


def test_observing_builder_keeps_the_retrying_drawing_unchanged():
    problem = accepted_cases()["latvia/national/1998-99_49/grade12/p2"]
    seed = 33
    original = new_builder(problem, seed).build()
    observed, stats = trace_build(new_builder(problem, seed))

    def signature(setup):
        return [(p.name, float(p.num.x), float(p.num.y)) for p in setup.points]

    assert signature(original) == signature(observed)
    assert original.assumptions == observed.assumptions
    assert original.goals == observed.goals
    assert stats["error"] is None
    assert stats["attempts"][0] == "construction_error:JGEXConstructionError"
    assert stats["attempts"][-1] == "accepted"


def test_unbuilt_summary_counts_repeat_text_once_per_seed():
    archival = {"cases": [
        {"name": name, "formalization_sha256": "identical"}
        for name in ("entry_a", "entry_b")
    ]}
    replay = {
        "seed": 32,
        "archive_status": "unproved",
        "attempts": ["construction_error:JGEXConstructionError", "accepted"],
        "error": None,
    }
    rows = [{"name": name, **replay} for name in ("entry_a", "entry_b")]
    summary = unbuilt_overview(archival, rows)
    assert summary["by_contest_id"]["unproved"]["built_after_retry"] == 2
    assert summary["by_exact_formalization"]["unproved"]["built_after_retry"] == 1
