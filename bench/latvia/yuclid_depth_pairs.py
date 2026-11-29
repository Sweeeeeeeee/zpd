"""Matched depth-one/depth-two tests after both automatic policies failed."""
import argparse
import fcntl
from copy import deepcopy
from pathlib import Path
import re

from bench.latvia.scan import write_json
from bench.latvia.scan_plan import sha256
from bench.latvia.yuclid_followup import load
from bench.latvia.yuclid_proposers import OUTPUT, augmented, check_record, measure, plan, record, summarize


def pairs(out, run=False, source=OUTPUT):
    baseline = load(source / "inputs.json")
    if run and plan() != baseline:
        raise ValueError("Use the same source, hardware and package configuration as the first study")
    original = summarize(source, baseline)
    if original != load(source / "summary.json"):
        raise ValueError("Primary archive differs from its published summary")
    won = {r["case"] for r in original["rows"] if r["outcome"].startswith("proved")}
    cohort = {name: text for name, text in baseline["cases"].items() if name not in won}
    if len(cohort) != 10:
        raise ValueError("Unexpected follow-up cohort")
    source_hash = sha256(source / "inputs.json")
    settings = dict(primary_inputs_sha256=source_hash, primary_summary_sha256=sha256(source / "summary.json"),
                    protocol_sha256=sha256(OUTPUT / "depth-two/protocol.md"))
    manifest_path = out / "inputs.json"
    if manifest_path.exists() and load(manifest_path) != settings:
        raise ValueError("The source experiment or follow-up protocol changed")
    if run and not manifest_path.exists():
        if any(out.glob("*/records/**/*.json")):
            raise ValueError("Cannot resume an incomplete study without its input manifest")
        write_json(manifest_path, settings)
    summary = []
    files = set()
    for i, (name, text) in enumerate(cohort.items()):
        for j, policy in enumerate(("heuristics", "mid")):
            for depth in ((1, 2) if (i + j) % 2 == 0 else (2, 1)):
                output = out / f"depth-{depth}"
                cfg = deepcopy(baseline["configurations"][policy])
                cfg["search"].update(max_depth=depth, max_ddar_calls=21)
                path = record(output, name, policy)
                if run:
                    measure(output, name, policy, text, cfg, source_hash)
                result = check_record(path, name, policy, text, depth)
                files.add(path)
                row = dict(case=name, policy=policy, depth_limit=depth, record_sha256=sha256(path),
                           outcome=result["failure_reason"] or f"proved at depth {result['depth']}")
                if result["solved"] and result["depth"]:
                    replays = {"full": result["aux"]}
                    if result["depth"] == 2:
                        first, second = result["aux"]
                        first_names = {n for c in first["clauses"] for n in c.split("=")[0].split()}
                        replays["first"] = [first]
                        if not any(first_names.intersection(re.findall(r"\w+", c)) for c in second["clauses"]):
                            replays["second"] = [second]
                    row["replays"] = {}
                    for label, proposals in replays.items():
                        key = f"{policy}-{label}-replay"
                        extended = augmented(text, {"aux": proposals})
                        replay_path = record(output, name, key)
                        if run:
                            measure(output, name, key, extended, baseline["configurations"]["deduction"], source_hash)
                        replay = check_record(replay_path, name, key, extended)
                        files.add(replay_path)
                        row["replays"][label] = dict(outcome=replay["failure_reason"] or "proved",
                                                     same_transcript=replay["proof"] == result["proof"],
                                                     record_sha256=sha256(replay_path))
                summary.append(row)
    if files != set(out.glob("depth-*/records/**/*.json")):
        raise ValueError("Unexpected follow-up records")
    return dict(primary_inputs_sha256=sha256(source / "inputs.json"),
                primary_summary_sha256=sha256(source / "summary.json"),
                protocol_sha256=sha256(OUTPUT / "depth-two/protocol.md"), rows=summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=OUTPUT / "depth-two")
    parser.add_argument("--source", type=Path, default=OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = args.output / "summary.json"
    if args.check:
        if pairs(args.output, source=args.source) != load(path):
            raise ValueError("Summary differs from raw data")
        print("Verified 40 paired search records and all eligible replays")
    else:
        args.output.mkdir(parents=True, exist_ok=True)
        with (args.output / "study.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if path.exists():
                if pairs(args.output, source=args.source) != load(path):
                    raise ValueError("Existing completed archive differs from its summary")
            else:
                write_json(path, pairs(args.output, source=args.source, run=True))
