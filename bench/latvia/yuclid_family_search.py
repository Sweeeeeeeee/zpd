"""Compare single-family heuristic orderings on the other twelve native saturations."""
import argparse
from collections import Counter
from copy import deepcopy
import fcntl
from pathlib import Path

from bench.latvia.midpoint_priority import CASE
from bench.latvia.scan import write_json
from bench.latvia.scan_plan import sha256
from bench.latvia.yuclid_followup import load
from bench.latvia.yuclid_proposers import OUTPUT, augmented, check_record, measure, plan, record, summarize

POLICIES = ("mixed", "midpoint", "circle", "foot")


def study(output, source, run=False):
    inputs = load(source / "inputs.json")
    if run and plan() != inputs:
        raise ValueError("Use the primary runtime, solver and CPU")
    if summarize(source, inputs) != load(source / "summary.json"):
        raise ValueError("Source primary archive is inconsistent")
    cases = {name: text for name, text in inputs["cases"].items() if name != CASE}
    source_hash = sha256(source / "inputs.json")
    settings = dict(primary_inputs_sha256=source_hash, primary_summary_sha256=sha256(source / "summary.json"),
                    protocol_sha256=sha256(OUTPUT / "family-protocol.md"))
    manifest_path = output / "inputs.json"
    if manifest_path.exists() and load(manifest_path) != settings:
        raise ValueError("The source experiment or follow-up protocol changed")
    if run and not manifest_path.exists():
        if any(output.glob("*/records/**/*.json")):
            raise ValueError("Cannot resume an incomplete study without its input manifest")
        write_json(manifest_path, settings)
    totals = {p: Counter() for p in POLICIES}
    rows = []
    files = set()
    for i, (name, text) in enumerate(cases.items()):
        offset = i % len(POLICIES)
        for policy in POLICIES[offset:] + POLICIES[:offset]:
            cfg = deepcopy(inputs["configurations"]["heuristics"])
            if policy != "mixed":
                kind = "circumcenter" if policy == "circle" else policy
                cfg["tools"]["heuristics"]["options"]["kinds"] = [kind]
            directory = output / policy
            path = record(directory, name, "heuristics")
            if run:
                measure(directory, name, "heuristics", text, cfg, source_hash)
            res = check_record(path, name, "heuristics", text)
            files.add(path)
            outcome = res["failure_reason"] or f"proved at depth {res['depth']}"
            totals[policy][outcome] += 1
            row = dict(case=name, policy=policy, outcome=outcome, record_sha256=sha256(path))
            if res["solved"] and res["depth"]:
                extended = augmented(text, res)
                key = "heuristics-replay"
                if run:
                    measure(directory, name, key, extended, inputs["configurations"]["deduction"], source_hash)
                replay_path = record(directory, name, key)
                replay = check_record(replay_path, name, key, extended)
                files.add(replay_path)
                row.update(clauses=res["aux"][0]["clauses"], replayed=replay["solved"],
                           same_transcript=replay["proof"] == res["proof"], replay_sha256=sha256(replay_path))
            rows.append(row)
    if files != set(output.glob("*/records/**/*.json")):
        raise ValueError("Unexpected records")
    return dict(primary_inputs_sha256=sha256(source / "inputs.json"), excluded_discovery_case=CASE,
                primary_summary_sha256=sha256(source / "summary.json"),
                protocol_sha256=sha256(OUTPUT / "family-protocol.md"), totals=totals, rows=rows)


def repeat_ordered_triangle(output, source):
    from dataclasses import asdict
    from bench.latvia.yuclid_proposers import BUDGET
    from bench.latvia.yuclid_source_drawings import ORDERED_TRIANGLE, inspect
    from pipeline.solve import solve

    path = output / "source-position.json"
    if path.exists():
        raise FileExistsError(path)
    inputs = plan()
    if inputs != load(source / "inputs.json") or study(output, source) != load(output / "summary.json"):
        raise ValueError("The source runs or runtime changed")
    case = ORDERED_TRIANGLE
    root = inputs["cases"][case]
    win = load(record(output / "circle", case, "heuristics"))["result"]
    supplied = augmented(root, win)
    screened = []
    for seed in range(65):
        draws = {label: inspect(case, text, seed) for label, text in (("root", root), ("supplied", supplied))}
        screened.append({k: d["checks"] for k, d in draws.items()})
        if seed and all(all(d["checks"].values()) for d in draws.values()):
            break
    else:
        raise ValueError("No eligible source position in the first 64 positive seeds")
    records = {}
    for label in ("deduction", "mixed", "circle", "supplied"):
        policy = "heuristics" if label in ("mixed", "circle") else "deduction"
        cfg = deepcopy(inputs["configurations"][policy])
        cfg["tools"]["ddar"]["options"]["seed"] = seed
        if label == "circle":
            cfg["tools"]["heuristics"]["options"]["kinds"] = ["circumcenter"]
        text = supplied if label == "supplied" else root
        res = asdict(solve(text, cfg, BUDGET))
        records[label] = dict(config=cfg, problem=text, result=res)
        if res["aux"]:
            records[label]["winning_drawing"] = inspect(case, augmented(text, res), seed)
    write_json(path, dict(case=case, seed=seed, family_summary_sha256=sha256(output / "summary.json"),
                          primary_inputs_sha256=sha256(source / "inputs.json"), budget=asdict(BUDGET),
                          protocol_sha256=sha256(OUTPUT / "families/source-position.md"),
                          screened=screened, drawings=draws, records=records))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, default=OUTPUT / "families", nargs="?")
    parser.add_argument("--source", type=Path, default=OUTPUT)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--repeat-ordered-triangle", action="store_true")
    args = parser.parse_args()
    path = args.output / "summary.json"
    if args.repeat_ordered_triangle:
        repeat_ordered_triangle(args.output, args.source)
    elif args.check:
        if study(args.output, args.source) != load(path):
            raise ValueError("Summary differs from raw records")
        print("Verified 48 family comparison cells and their proof replays")
    else:
        args.output.mkdir(parents=True, exist_ok=True)
        with (args.output / "study.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if path.exists():
                if study(args.output, source=args.source) != load(path):
                    raise ValueError("Existing completed archive differs from its summary")
            else:
                write_json(path, study(args.output, source=args.source, run=True))
