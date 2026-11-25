import json
from dataclasses import asdict

import pytest

from bench.latvia import yuclid_followup
from bench.latvia.yuclid_followup import SOURCE, check_replays, inputs, record_path, summarize
from bench.latvia.scan import write_json
from bench.latvia.scan_plan import sha256
from pipeline.solve import SolveResult


def test_selection_matches_frozen_proofless_cohort():
    cases, plan = inputs()
    published = json.loads((SOURCE / "failure-audit/failure-summary.json").read_text())
    assert list(cases) == published["problems_with_no_proof_in_original_or_merge_retry"]
    assert len(cases) == 43 and len(set(plan["cases"].values())) == 42
    assert plan["budget"]["time_s"] == 8 and plan["budget"]["memory_mb"] == 2048


def test_summary_distinguishes_unmeasured_and_requires_frozen_input(tmp_path):
    plan = {"cases": {"latvia/a": "first", "latvia/b": "second"}}
    row = {"name": "latvia/a", "formalization_sha256": "first", "result": {
        "depth": 0, "aux": [], "solved": True, "proof": "proof", "failure_reason": None,
        "wall_time": 1.1, "load_time": 0.5, "tools_used": ["ddar"], "ddar_calls": 1,
    }}
    output = record_path(tmp_path, "latvia/a")
    write_json(output, row)
    summary = summarize(tmp_path, plan)
    assert summary["outcomes"] == {"proved": 1}
    assert summary["unmeasured"] == ["latvia/b"] and not summary["complete"]

    write_json(output, {**row, "formalization_sha256": "changed"})
    with pytest.raises(ValueError, match="Inconsistent frozen input"):
        summarize(tmp_path, plan)


def test_replay_checker_rejects_a_changed_transcript(tmp_path):
    name = "latvia/a"
    result = {"solved": True, "proof": "proof", "failure_reason": None,
              "depth": 0, "aux": [], "tools_used": ["ddar"], "ddar_calls": 1}
    write_json(record_path(tmp_path, name), {"result": result})
    summary = {"rows": [{"name": name, "outcome": "proved", "record_sha256": "source"}]}
    replay = {"name": name, "source_record_sha256": "source", "same_transcript": True, "result": result}
    path = tmp_path / "replays.json"
    write_json(path, [replay])
    check_replays(tmp_path, summary)

    write_json(path, [{**replay, "result": {**result, "proof": "changed"}}])
    with pytest.raises(ValueError, match="did not reproduce"):
        check_replays(tmp_path, summary)


def test_retry_replaces_a_failed_replay_after_validating_source_records(tmp_path, monkeypatch):
    name = "latvia/a"
    plan = {"cases": {name: "fingerprint"}}
    runtime = {"fixture": True}
    solved = SolveResult(True, "proof", 1.1, 180, 0.5, 0, tools_used=["ddar"], ddar_calls=1)
    write_json(tmp_path / "inputs.json", {**plan, "runtime": runtime})
    write_json(record_path(tmp_path, name),
               {"name": name, "formalization_sha256": "fingerprint", "result": asdict(solved)})
    write_json(tmp_path / "summary.json", summarize(tmp_path, plan))
    write_json(tmp_path / "replays.json", [])
    monkeypatch.setattr(yuclid_followup, "inputs", lambda **_: ({name: "problem"}, plan))
    monkeypatch.setattr(yuclid_followup, "runtime", lambda: runtime)
    monkeypatch.setattr(yuclid_followup, "solve", lambda *_: solved)

    with pytest.raises(ValueError, match="Replay coverage"):
        yuclid_followup.check(tmp_path)
    yuclid_followup.replay_two(tmp_path)
    assert yuclid_followup.check(tmp_path)["complete"]


def test_archive_check_is_independent_of_live_sources_but_execution_rejects_changes(tmp_path):
    engine = tmp_path / "ddar/engine.py"
    engine.parent.mkdir()
    engine.write_text("archived implementation")
    static = {"cases": {"case": "frozen-text"}, "file_sha256": {"results/archive.json": "frozen-data"}}
    plan = {**static, "file_sha256": {**static["file_sha256"], "ddar/engine.py": sha256(engine)}}
    yuclid_followup.require_solver_sources(plan, tmp_path)
    engine.write_text("revised implementation")
    assert yuclid_followup.matches_archive_inputs(plan, static)
    with pytest.raises(ValueError, match="Live solver source differs"):
        yuclid_followup.require_solver_sources(plan, tmp_path)
