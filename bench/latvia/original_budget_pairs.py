"""Compare 60 and 600 seconds on every original figure censored during deduction."""
import argparse
from collections import Counter
from copy import deepcopy
import os
from pathlib import Path

import historical_stage_timing
from original_input_stages import CPU, OUTPUT as STAGES, cases, classify, run_one
from native_rule_replay import TRANSFER
from python_midpoint_control import DOMAIN, digest, frozen_solver, read, write

OUTPUT = DOMAIN / "original-budget-pairs"


def run(checkout):
    source = STAGES / "summary.json"
    population = read(source)["cases"]
    originals = {name: (text, entry) for name, text, entry in cases()}
    if set(population) != set(originals):
        raise ValueError("Original-figure stage cohort changed")
    selected = sorted(name for name, row in population.items()
                      if row["replay"] == "wall_time_limit" and row["stage"] == "deduction")
    observer = Path(historical_stage_timing.__file__).resolve()
    if checkout:
        os.sched_setaffinity(0, {CPU})
        os.setpriority(os.PRIO_PROCESS, 0, 10)
        baseline, solve = frozen_solver(checkout, "original", dict(read(TRANSFER), cpu_affinity=[CPU]))
    fingerprint = {
        "source_summary_sha256": digest(source),
        "transfer_sha256": digest(TRANSFER),
        "observer_sha256": digest(observer),
        "stage_driver_sha256": digest(Path(__file__).with_name("original_input_stages.py")),
        "driver_sha256": digest(Path(__file__)),
        "protocol_sha256": digest(OUTPUT / "protocol.md"),
    }
    rows = {}
    for idx, name in enumerate(selected):
        text, archived = originals[name]
        original_record = STAGES / "records" / (name + ".json")
        if digest(original_record) != population[name]["sha256"]:
            raise ValueError(f"Stage evidence changed for {name}")
        arms = {}
        order = [60, 600] if idx % 2 == 0 else [600, 60]
        for repeat in (1, 2):
            if repeat == 2 and not (arms["1-600"]["transcript"] and not arms["1-60"]["transcript"]):
                break
            for seconds in order if repeat == 1 else reversed(order):
                key = f"{repeat}-{seconds}"
                path = OUTPUT / "records" / name / (key + ".json")
                inputs = dict(fingerprint, name=name, cpu=CPU, repeat=repeat, seconds=seconds,
                              original_sha256=archived["formalization_sha256"], stage_sha256=population[name]["sha256"])
                if checkout and not path.exists():
                    cfg = deepcopy(baseline)
                    cfg["budget"]["time_s"] = seconds
                    result, events = run_one(checkout, text, cfg, solve, observer)
                    write(path, dict(inputs=inputs, result=result, events=events))
                record = read(path)
                if record["inputs"] != inputs:
                    raise ValueError(f"Inconsistent pair record {path}")
                stop, stage = classify(record)
                arms[key] = dict(outcome=stop, stage=stage, transcript=bool(record["result"]["proof"]),
                                 goal_checked_true=any(e.get("goal_check") for e in record["events"]), sha256=digest(path))
                print(name, key, stop, stage, flush=True)
        rows[name] = dict(arms=arms, reproduced=("2-600" in arms and arms["2-600"]["transcript"] and not arms["2-60"]["transcript"]))
    short = Counter(row["arms"]["1-60"]["outcome"] for row in rows.values())
    long = Counter(row["arms"]["1-600"]["outcome"] for row in rows.values())
    reproduced = [name for name, row in rows.items() if row["reproduced"]]
    write(OUTPUT / "summary.json", dict(inputs=fingerprint, eligible=len(selected), short=dict(short), long=dict(long), reproduced=reproduced, cases=rows))
    lines = ["# Post-load time budget on the original figures", "",
             f"The stage audit selected {len(selected)} original figures with a timeout inside deduction. Repeating the 60-second control yielded {short['proved']} transcripts. The 600-second arm yielded {long['proved']}. On {len(reproduced)} inputs only the longer arm returned a transcript in both pairs. [Selection and protocol](protocol.md) · [Counts and record hashes](summary.json)", "",
             "| Contest ID | 60-second outcome | 600-second outcome | Reproduced longer-budget recovery |", "|---|---|---|---|"]
    for name, row in rows.items():
        arms=row["arms"]
        lines.append(f"| [{name.removeprefix('latvia/')}](records/{name}/) | {arms['1-60']['outcome']} / {arms['1-60']['stage']} | {arms['1-600']['outcome']} / {arms['1-600']['stage']} | {'yes' if row['reproduced'] else 'no'} |")
    (OUTPUT / "README.md").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, help="use the archived engine to measure missing arms")
    args=parser.parse_args()
    run(args.checkout.resolve() if args.checkout else None)
