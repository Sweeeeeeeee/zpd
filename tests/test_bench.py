"""Uzdevumu apraksti, risinātāja iestatījumi un rezultātu saglabāšana."""

import json

import bench.store as store
from pipeline.solve import Budget, SolveResult


def test_problem_file_metadata(tmp_path):
    folder = tmp_path / "myset"
    folder.mkdir()
    (folder / "p1.txt").write_text(
        "# Varignon: midpoints form a parallelogram.\n# source: classical\n# tags: midpoints\n"
        "a b c d = quadrangle a b c d; e = midpoint e a b; f = midpoint f b c; "
        "g = midpoint g c d; h = midpoint h d a ? para e f g h\n"
    )
    (p,) = store.load_problems(folder)
    assert p.id == "myset/p1"
    assert p.meta == {"source": "classical", "tags": "midpoints"}
    assert p.description.startswith("Varignon")


def test_settings_summary_describes_rules_and_tools():
    s = store.settings_summary("pipeline/configs/heuristics_only.json")
    assert s["tools"] == ["ddar", "heuristics"]
    assert s["ddar"]["engine"] == "yuclid" and s["ddar"]["ar"] is True
    assert "r43" in s["ddar"]["rules"].split() and s["ddar"]["n_rules"] == 37
    assert s["search"]["max_depth"] == 2


def test_store_respects_budget_skips_repeats_and_replaces_forced_run(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "RESULTS_ROOT", tmp_path / "results")
    problem = store.Problem("piemeri", "rādiusi", "a b c = triangle a b c")
    config = tmp_path / "merijums.json"
    config.write_text(json.dumps({"tools": {}, "budget": {"time_s": 30, "memory_mb": 1500}}))
    calls = []

    def measured_solve(text, config_path, budget):
        assert (text, config_path) == (problem.text, config)
        calls.append(budget)
        return SolveResult(solved=True, proof=f"ieraksts {len(calls)}", wall_time=0.8,
                           cpu_time=0.5, peak_memory_mb=120, depth=0, ddar_calls=1)

    monkeypatch.setattr(store, "solve", measured_solve)
    (first,) = store.run([problem], [config])
    assert first["resources"]["available"] == {"time_s": 30, "memory_mb": 1500, "cpu_s": 0, "load_s": 120}
    assert first["resources"]["used"]["peak_memory_mb"] == 120
    assert store.run([problem], [config]) == []
    store.run([problem], [config], {"time_s": 10})
    store.run([problem], [config], force=True)
    records = store.load_records(problem)
    assert [(r["resources"]["available"]["time_s"], r["proof"]) for r in records] == [
        (10, "ieraksts 2"), (30, "ieraksts 3")]
    assert calls == [Budget(time_s=30, memory_mb=1500), Budget(time_s=10, memory_mb=1500),
                     Budget(time_s=30, memory_mb=1500)]
