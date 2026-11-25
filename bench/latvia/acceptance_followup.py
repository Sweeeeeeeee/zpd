"""Retest automatic acceptances with sparse drawings or a line-merge error in either translation."""
import argparse
import csv
import json
import os
import re
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

from bench.measurement_cache import measurements, require_single_thread
from bench.latvia.scan import prepare, write_json
from bench.latvia.scan_plan import ROOT, sha256
from bench.latvia.translation_status import DEFAULT_CONFIG, GT, WORK, cached, digest, problem_line
from pipeline.check_figure import check_figure, summarize
from pipeline.solve import Budget, solve

MANIFEST = ROOT / "results/latvia-domains/completed/revised-inputs.json"


def cohort():
    selected = []
    with (GT / "status.csv").open(newline="") as stream:
        automatic = [r for r in csv.DictReader(stream) if r["stage"] == "accepted" and not r["decision"]]
    for row in sorted(automatic, key=lambda r: r["id"]):
        rel = Path(row["id"]).relative_to("latvia")
        versions = {}
        for variant in ("A", "B"):
            source = WORK / variant / rel.with_suffix(".txt")
            filename = rel.with_suffix(f".{variant}.json")
            checks = cached(WORK / "checks" / filename, digest(source))
            result = cached(WORK / "solve" / filename, digest(source))
            if not checks or not checks["figure_ok"] or not result:
                raise ValueError(f"Incomplete historical acceptance evidence for {rel} {variant}")
            count = re.search(r"goal holds in all (\d+) drawing", checks["figure"])
            if not count or result["config"] != DEFAULT_CONFIG or result["time_s"] != 60:
                raise ValueError(f"Unexpected historical check or solver settings for {rel} {variant}")
            versions[variant] = dict(source_sha256=sha256(source), built=int(count[1]),
                                     original_solved=result["solved"], original_failure=result["failure"])
        sparse = any(v["built"] < 5 for v in versions.values())
        merge = any("LineMerge" in (v["original_failure"] or "") for v in versions.values())
        if sparse or merge:
            selected.append(dict(name=row["id"], sparse_drawings=sparse, merge_error=merge, versions=versions))
    return len(automatic), selected


def run(output):
    require_single_thread()
    total, selected = cohort()
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        prepare(work)
        if json.loads((work / "inputs.json").read_text()) != json.loads(MANIFEST.read_text()):
            raise ValueError("Use the revised scan environment")
    inputs = dict(archive=sha256(MANIFEST), config=sha256(ROOT / DEFAULT_CONFIG), sources=[v["source_sha256"] for r in selected for v in r["versions"].values()], affinity=sorted(os.sched_getaffinity(0)))
    with measurements(output, inputs) as get:
        for i, row in enumerate(selected):
            rel = Path(row["name"]).relative_to("latvia")
            for variant in (("A", "B") if i % 2 == 0 else ("B", "A")):
                source = WORK / variant / rel.with_suffix(".txt")
                problem = problem_line(source)
                if not problem:
                    raise ValueError(f"No formalization in {source}")
                evidence = row["versions"][variant]
                if row["sparse_drawings"]:
                    drawings = check_figure(problem, seeds=16)
                    ok, _ = summarize(drawings)
                    evidence["drawings"] = [dict(seed=d.seed, built=d.built, min_distance=d.min_distance,
                                                 goals=d.goals) for d in drawings]
                    evidence["passes_five_drawing_check"] = (
                        ok and sum(d.built for d in drawings) >= 5
                        and all(d.goals for d in drawings if d.built))
                if row["merge_error"]:
                    res = get(row["name"], variant, lambda: asdict(solve(problem, DEFAULT_CONFIG, Budget(time_s=60, memory_mb=2048))))
                    evidence["revised_solver"] = res
                    print(row["name"], variant, res["failure_reason"] or "proved", flush=True)
        write_json(output, dict(automatic=total, selection_status_sha256=sha256(GT / "status.csv"),
                                revised_inputs_sha256=sha256(MANIFEST), config_sha256=sha256(ROOT / DEFAULT_CONFIG),
                                cpu_affinity=sorted(os.sched_getaffinity(0)), cases=selected))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
