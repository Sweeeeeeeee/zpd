"""Measure given-point deduction slices and traceback recovery on frozen figures."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path

from bench.difficulty_fleet_solver import BUDGET, config_for, outcome
from bench.difficulty_scanner_mix import attempt, settings
from bench.latvia.scan import ROOT, write_json
from bench.measurement_cache import measurements, require_single_thread


POLICIES = {"given_6s": (6, None), "given_12s": (12, None), "given_20s_recovery": (20, 3)}


def run(path, output, rows_to_check=()):
    require_single_thread()
    if len(os.sched_getaffinity(0)) != 1:
        raise ValueError("Pin this study to a single logical CPU.")
    raw = path.read_bytes()
    baseline = json.loads(raw)
    if baseline["budget"] != vars(BUDGET):
        raise ValueError("Baseline must use the same outer budget.")
    if not set(rows_to_check) <= {row["row"] for row in baseline["records"]}:
        raise ValueError("A requested row is missing from the frozen baseline.")
    config, rules = settings({}, (0, 0))
    sources = ("bench/difficulty_fleet_budget.py", "bench/difficulty_fleet_solver.py", "bench/difficulty_scanner_mix.py",
               "bench/scanner_certificate.py", "bench/scanner_replay.py", "pipeline/tools.py", "pipeline/solve.py",
               "pipeline/search.py", "ddar/engine.py")
    provenance = {"baseline_sha256": sha256(raw).hexdigest(), "design_sha256": baseline["design_sha256"],
                  "budget": vars(BUDGET), "slices_and_recovery_seconds": {name: list(limits) for name, limits in POLICIES.items()},
                  "selected_rows": sorted(rows_to_check),
                  "source_sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in sources}}
    rows = []
    with measurements(output, provenance) as get:
        for i, original in enumerate(baseline["records"]):
            if rows_to_check and original["band"] != "control" and original["row"] not in rows_to_check:
                continue
            old = original["results"]["given"]
            reason = old.get("reason") or ""
            if reason.startswith("problem could not be built"):
                continue  # Retain exactly the figures accepted by the original numeric preflight.
            problem = original["problem"]
            results = {}
            ordered = list(POLICIES)
            offset = i % len(POLICIES)
            for name in ordered[offset:] + ordered[:offset]:
                seconds, recovery = POLICIES[name]
                options = config_for(config, problem, [])
                engine = options["tools"]["ddar"]["options"]
                engine.update(initial_slice_s=seconds, traceback_recovery_s=recovery)
                new = get(original["row"], name, lambda: attempt(problem, options, rules, BUDGET))
                if new["original_figure"] != old["original_figure"]:
                    raise ValueError(f"Starting drawing changed for row {original['row']}.")
                results[name] = {"outcome": outcome(new), "transcript": new["transcript"],
                                 "verified": new["verification"]["status"] == "verified",
                                 "traceback_recovered": new["traceback_recovered"],
                                 "wall_time_s": new["wall_time_s"], "reason": new["reason"],
                                 "replay_limit": new["verification"].get("reason")}
                if results[name]["verified"]:
                    results[name]["verified_proof"] = new["proof"]
            rows.append({"row": original["row"], "band": original["band"], "input": problem, "original_outcome": outcome(old),
                         "original_transcript": old["transcript"], "policies": results})
            print(original["row"], outcome(old), [(name, item["outcome"]) for name, item in results.items()], flush=True)
        control, *cases = rows
        if control["band"] != "control" or not all(item["verified"] for item in control["policies"].values()):
            raise ValueError("The known positive control failed.")
        summary = {name: {"outcomes": dict(Counter(row["policies"][name]["outcome"] for row in cases)),
                          "gained_transcripts": sum(not row["original_transcript"] and row["policies"][name]["transcript"]
                                                    for row in cases),
                          "lost_transcripts": sum(row["original_transcript"] and not row["policies"][name]["transcript"]
                                                  for row in cases),
                          "recovered_tracebacks": sum(row["policies"][name]["traceback_recovered"] for row in cases)}
                   for name in POLICIES}
        write_json(output, {**provenance, "positive_control": control, "figures": len(cases), "summary": summary,
                            "records": cases})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--row", type=int, action="append", default=[], help="repeat only this frozen row and the positive control")
    args = parser.parse_args()
    run(args.baseline, args.output, args.row)
