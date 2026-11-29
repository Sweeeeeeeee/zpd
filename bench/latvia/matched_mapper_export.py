"""Run the ordinary historical proof-return pipeline after two final-goal checks."""

import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import subprocess
import tempfile
from unittest.mock import patch

import historical_stage_timing
from matched_mapper_omissions import OUTPUT
from native_rule_replay import TRANSFER, selected_cases
from python_midpoint_control import digest, frozen_solver, read, write

NAME = "latvia/regional/1975-76_26/grade09/p3"


def trial(checkout, repeat):
    records = OUTPUT / "records" / NAME
    captures = [records / f"repeat-{i}.json" for i in (1, 2)]
    histories = [read(path) for path in captures]
    if any(r["result"]["initial_goal"] is not True for r in histories):
        raise ValueError("Both selected replays must have reached the final goal")
    cpu = histories[0]["inputs"]["cpu"]
    plan = dict(read(TRANSFER), cpu_affinity=[cpu])
    if os.nice(0) < plan["nice"]:
        os.setpriority(os.PRIO_PROCESS, 0, plan["nice"])
    config, solve = frozen_solver(checkout, "original", plan)
    case = selected_cases()[NAME]
    if case["augmented"]:
        raise ValueError("Expected an original-points case")
    observer = Path(historical_stage_timing.__file__).resolve()
    inputs = dict(name=NAME, cpu=cpu, repeat=repeat, selected_by=[digest(p) for p in captures],
                  code_sha256=digest(Path(__file__)), observer_sha256=digest(observer),
                  protocol_sha256=digest(OUTPUT / "export-protocol.md"))
    path = records / f"pipeline-{repeat}.json"
    if path.exists():
        if read(path)["inputs"] != inputs:
            raise ValueError(path)
        return
    popen = subprocess.Popen
    with tempfile.TemporaryDirectory() as temp:
        events = Path(temp) / "events.jsonl"

        def traced(argv, **kwargs):
            if argv[1:4] != ["-m", "pipeline.solve", "--_child"] or Path(kwargs["cwd"]) != checkout:
                raise ValueError("Unexpected historical pipeline command")
            return popen([argv[0], str(observer), "--child", argv[4], "--events", str(events)], **kwargs)

        with patch.object(subprocess, "Popen", traced):
            result = asdict(solve(case["text"], config))
        log = [json.loads(line) for line in events.read_text().splitlines()]
    if not log or result["solved"] != bool(result["proof"]):
        raise ValueError("Pipeline result does not agree with its trace")
    write(path, dict(inputs=inputs, result=result, events=log))
    print(repeat, result["failure_reason"] or "proved", log[-1], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", required=True, type=Path)
    parser.add_argument("--repeat", required=True, type=int, choices=(1, 2))
    args = parser.parse_args()
    trial(args.checkout.resolve(), args.repeat)
