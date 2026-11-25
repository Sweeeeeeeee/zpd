import json
from types import SimpleNamespace

import pytest

from bench import compare_external as external


def test_strict_scoring_and_translation_keep_beam_positions():
    problem = "a :; b :; c : ? perp a b b c"
    beams = ["x : coll a b x, perp x a b c", "x : perp x b a c, coll a b x", "g : nonsense a b g"]
    report = external.score(problem, "x", "perp x a b c, coll a b x", beams)
    assert report["strict_matches"] == [True, False, False]
    assert [clauses is not None for clauses in report["newclid_clauses"]] == [True, True, False]


def test_references_use_the_archive_prefix_and_distinct_prompt_hashes():
    pairs = external.sample()
    refs = external.references(pairs)
    assert len(refs) == external.N
    assert [entry["index"] for entry in refs] == list(range(external.N))
    assert len({entry["problem_sha256"] for entry in refs}) == external.N
    assert all(ref["reference"] == f"{point} : {gold}" for ref, (_, point, gold) in zip(refs, pairs, strict=True))


def test_unavailable_memory_does_not_start_model(monkeypatch):
    monkeypatch.setattr(external, "available_memory_mib", lambda: 512)
    monkeypatch.setattr(external.subprocess, "Popen", lambda *a, **k: pytest.fail("spawned without reserve"))
    row = external.guarded_offline("smollm2_135m")
    assert row["stop_reason"] == "insufficient_host_headroom"
    assert row["peak_tree_rss_mib"] is None and row["rows"] == []


def test_jgex_leaves_absent_model_measurement_explicit(monkeypatch, tmp_path):
    result = {"solved": False, "proof": None, "failure_reason": "fixture"}
    monkeypatch.setattr(external, "fingerprints", lambda names: {})
    monkeypatch.setattr(external, "available_memory_mib", lambda: 10000)
    monkeypatch.setattr(external, "asset_paths", lambda name: [external.ROOT / "missing-test-model"])
    monkeypatch.setattr(external, "config_budget", lambda path: SimpleNamespace(memory_mb=2048))
    monkeypatch.setattr(external, "asdict", lambda obj: obj)
    monkeypatch.setattr(external, "solve", lambda case, cfg: result)
    output = tmp_path / "result.json"
    external.run_jgex(output, ["ag1"])
    rows = json.loads(output.read_text())["results"]
    assert rows["ddar"]["status"] == "measured"
    assert rows["ag1"] == {"status": "missing_local_assets"}


def test_metrics_distinguish_absent_timed_out_and_complete_predictions():
    rows = [
        {"index": 0, "status": "measured", "beams": ["p"], "newclid_clauses": [None],
         "strict_matches": [True], "inference_s": 1.0},
        {"index": 2, "status": "inference_error"},
    ]
    result = external.offline_metrics({"rows": rows}, {0, 1, 2, 3})
    assert result["measured"] == [0]
    assert result["errors"] == [2] and result["missing"] == [1, 3]
    assert result["strict_top4"] == 1 and result["translated_beams"] == 0
    timed = {"status": "measured", "solved": False, "proof": None, "failure_reason": "time limit (60s)",
             "tool_calls": {}, "wall_time": 61.0, "load_time": 1.0, "peak_memory_mb": 123}
    assert external.jgex_metrics(timed, "ag1")["invoked"] is None
    assert external.jgex_metrics({**timed, "tool_calls": {"ag1": 1}}, "ag1")["invoked"] is True


def test_observer_keeps_attempt_marker_if_proposer_fails(tmp_path):
    path = tmp_path / "trace.json"

    class StubProposer:
        def run(self, state):
            assert json.loads(path.read_text())[-1]["event"] == "invocation_started"
            if state == "fails":
                raise RuntimeError("test failure")
            return ["one construction"]

    class ObservedStub(external.ObservedProposer, StubProposer):
        pass

    tool = ObservedStub(trace_path=path)
    assert tool.run("worked") == ["one construction"]
    with pytest.raises(RuntimeError):
        tool.run("fails")
    events = json.loads(path.read_text())
    assert [r["event"] for r in events] == [
        "load_started", "load_completed", "invocation_started", "invocation_returned", "invocation_started"
    ]
    assert events[-2]["proposals"] == 1
