"""Observe the historical full deduction pipeline on every original unproved figure."""
import argparse
from collections import Counter
from dataclasses import asdict
import json
import os
from pathlib import Path
import subprocess
import tempfile
from unittest.mock import patch

import historical_stage_timing
from native_rule_replay import TRANSFER
from python_midpoint_control import DOMAIN, REPO, digest, frozen_solver, read, sha, write

OUTPUT = DOMAIN / "original-input-stages"
CPU = 9


def cases():
    audit = DOMAIN / "failure-audit"
    ids = read(audit / "failure-summary.json")["problems_with_no_proof_in_original_or_merge_retry"]
    archive = {r["name"]: r for r in map(json.loads, (audit / "problem-outcomes.jsonl").read_text().splitlines())}
    if len(set(ids)) != 43 or len(ids) != 43:
        raise ValueError("Unexpected historical nonwin cohort")
    for name in sorted(ids):
        src = REPO / "problems/latvia/geometry_translated" / (name.removeprefix("latvia/") + ".txt")
        (text,) = [s.strip() for s in src.read_text().splitlines() if s.strip() and not s.lstrip().startswith("#")]
        row = archive[name]
        if sha(text.encode()) != row["formalization_sha256"]:
            raise ValueError(f"Changed original figure {name}")
        yield name, text, row


def run_one(checkout, text, config, solve, observer):
    launch = subprocess.Popen
    with tempfile.TemporaryDirectory() as temporary:
        events = Path(temporary) / "events.jsonl"

        def traced(argv, **kwargs):
            if argv[1:4] != ["-m", "pipeline.solve", "--_child"] or Path(kwargs["cwd"]) != checkout:
                raise ValueError("Unexpected worker command or checkout")
            return launch([argv[0], str(observer), "--child", argv[4], "--events", str(events)], **kwargs)

        with patch.object(subprocess, "Popen", traced):
            result = asdict(solve(text, config))
        log = [json.loads(line) for line in events.read_text().splitlines()] if events.exists() else []
    if result["solved"] != bool(result["proof"]):
        raise ValueError("A success must include its transcript")
    return result, log


def classify(record):
    result, events = record["result"], record["events"]
    reason = result["failure_reason"] or ""
    if result["solved"]:
        return "proved", "returned transcript"
    if "time limit" in reason.lower():
        active = []
        for event in events:
            stage = event["stage"]
            if event["phase"] == "begin":
                active.append(stage)
            elif stage in active:
                active.remove(stage)
        return "wall_time_limit", active[-1] if active else "outside observed stages"
    if "LineMerge" in reason or "unhashable" in reason:
        return "line_merge_error", next((e["stage"] for e in events if e["phase"] == "exception"), "outside observed stages")
    if "saturated" in reason.lower():
        return "deduction_exhausted", "deduction exhausted"
    return "other", reason


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, help="measure missing records using this original solver")
    args = parser.parse_args()
    observer = Path(historical_stage_timing.__file__).resolve()
    if args.checkout:
        checkout = args.checkout.resolve()
        os.sched_setaffinity(0, {CPU})
        os.setpriority(os.PRIO_PROCESS, 0, 10)
        config, solve = frozen_solver(checkout, "original", dict(read(TRANSFER), cpu_affinity=[CPU]))
    rows = {}
    for name, text, old in cases():
        inputs = dict(name=name, cpu=CPU, formalization_sha256=old["formalization_sha256"],
                      transfer_sha256=digest(TRANSFER), observer_sha256=digest(observer),
                      code_sha256=digest(Path(__file__)), protocol_sha256=digest(OUTPUT / "protocol.md"))
        path = OUTPUT / "records" / (name + ".json")
        if args.checkout and not path.exists():
            result, events = run_one(checkout, text, config, solve, observer)
            write(path, dict(inputs=inputs, result=result, events=events))
        record = read(path)
        if record["inputs"] != inputs:
            raise ValueError(f"Inconsistent inputs for {name}")
        stop, stage = classify(record)
        rows[name] = dict(archive=old["original"]["full-deduction"], replay=stop, stage=stage, sha256=digest(path))
        print(name, stop, stage, flush=True)
    counts = Counter(r["replay"] for r in rows.values())
    timeouts = Counter(r["stage"] for r in rows.values() if r["replay"] == "wall_time_limit")
    agree = sum(r["archive"] == r["replay"] for r in rows.values())
    write(OUTPUT / "summary.json", dict(cases=rows, outcomes=dict(counts), timeout_stages=dict(timeouts), matching=agree))
    lines = ["# Where the original full-rule pipeline stopped", "",
             f"All {len(rows)} original figures were replayed. The final stopping category matched the archived full-rule deduction run in {agree} cases. [Protocol](protocol.md) · [Counts and record hashes](summary.json)", "",
             "| Contest ID | Archived result | Replay result | Observed stage |", "|---|---|---|---|"]
    for n, r in rows.items():
        lines.append(f"| [{n.removeprefix('latvia/')}](records/{n}.json) | {r['archive']} | {r['replay']} | {r['stage']} |")
    lines += ["", "Timing and instrumentation can change how far a run progresses within its budget. Each record preserves the event sequence, raw outcome and any returned transcript."]
    (OUTPUT / "README.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
