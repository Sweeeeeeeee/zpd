"""Compare depth one and two on the unproved cases that finished the original circle heuristic search."""
import argparse
import json
import os
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

from bench.latvia.completed_policies import analyze
from bench.latvia.paired_ar import records
from bench.measurement_cache import measurements, require_single_thread
from bench.latvia.scan import prepare, write_json
from bench.latvia.scan_plan import ROOT, sha256
from pipeline.solve import solve

ARCHIVE = ROOT / "results/latvia-domains/completed"
CONFIG = "circles-heuristics"


def select_cases():
    original = json.loads((ARCHIVE / "original-inputs.json").read_text())
    summary = json.loads((ARCHIVE / "summary.json").read_text())
    settings = analyze(ARCHIVE, summary, original["problems"])
    proved = {name for setting in settings.values() for name in setting["any_policy"]}
    retries = [json.loads(line) for line in (ARCHIVE / "retries.jsonl").read_text().splitlines()]
    proved.update(row["name"] for row in retries if row["solved"])
    baseline = records(ARCHIVE / (CONFIG + ".jsonl"), CONFIG)
    return sorted(name for name, row in baseline.items()
                  if name not in proved and row["failure_reason"] == "not solved within depth 1")


def run(output, extend=None):
    require_single_thread()
    names = select_cases()
    if extend is not None:
        previous = json.loads(extend.read_text())
        if (previous["selected"] != names or previous["base_config"] != CONFIG
                or previous["revised_inputs_sha256"] != sha256(ARCHIVE / "revised-inputs.json")
                or previous["original_circle_records_sha256"] != sha256(ARCHIVE / (CONFIG + ".jsonl"))
                or previous["retries_sha256"] != sha256(ARCHIVE / "retries.jsonl")
                or "prior_report_sha256" in previous):
            raise ValueError("Use the original matched 60-second follow-up report")
        cells = {(r["name"], r["configured_depth"]): r for r in previous["measurements"]}
        expected = {(name, d) for name in names for d in (1, 2)}
        if cells.keys() != expected or len(cells) != len(previous["measurements"]):
            raise ValueError("The 60-second follow-up is incomplete")
        names = [n for n in names if cells[n, 1]["failure_reason"] == "not solved within depth 1"
                 and cells[n, 2]["failure_reason"] == "time limit (60s)"]
    with TemporaryDirectory() as temporary:
        work = Path(temporary)
        problems, _ = prepare(work)
        manifest = ARCHIVE / "revised-inputs.json"
        if json.loads(manifest.read_text()) != json.loads((work / "inputs.json").read_text()):
            raise ValueError("Use the solver revision and environment in the revised scan manifest")
        base = work / "configs" / (CONFIG + ".json")
        cfg = json.loads(base.read_text())
        if cfg["search"]["max_depth"] != 1:
            raise ValueError("Expected a depth-one base configuration")
        deeper = work / "depth-two.json"
        cfg["search"]["max_depth"] = 2
        write_json(deeper, cfg)
        paths = {1: base, 2: deeper}
        report = {"base_config": CONFIG, "revised_inputs_sha256": sha256(manifest),
                  "original_circle_records_sha256": sha256(ARCHIVE / (CONFIG + ".jsonl")),
                  "retries_sha256": sha256(ARCHIVE / "retries.jsonl"),
                  "config_sha256": {str(d): sha256(p) for d, p in paths.items()},
                  "cpu_affinity": sorted(os.sched_getaffinity(0)), "selected": names,
                  "measurements": []}
        if extend is not None:
            if previous["config_sha256"] != report["config_sha256"]:
                raise ValueError("The original experiment used different search configurations")
            report["prior_report_sha256"] = sha256(extend)
            for depth, path in list(paths.items()):
                long_config = json.loads(path.read_text())
                long_config["budget"]["time_s"] = 180
                long_path = work / f"depth-{depth}-180.json"
                write_json(long_path, long_config)
                paths[depth] = long_path
                report["config_sha256"][str(depth)] = sha256(long_path)
        with measurements(output, {k: v for k, v in report.items() if k != "measurements"}) as get:
            for index, name in enumerate(names):
                for depth in ((1, 2) if index % 2 == 0 else (2, 1)):
                    result = get(name, depth, lambda: asdict(solve(problems[name], paths[depth])))
                    report["measurements"].append({"name": name, "configured_depth": depth, **result})
                    print(name, depth, result["failure_reason"] or "proved", flush=True)
            write_json(output, report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--extend", type=Path, help="Matched 60-second report; extend eligible pairs to 180 seconds")
    args = parser.parse_args()
    run(args.output, args.extend)
