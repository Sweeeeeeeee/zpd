"""Retest every seed-zero winning literal midpoint on a source-compatible drawing."""
import argparse
import fcntl
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path

from bench.latvia.scan import write_json
from bench.latvia.scan_plan import sha256
from bench.latvia.yuclid_followup import BUDGET, load
from bench.latvia.yuclid_midpoint_sweep import DEFAULT, experiment
from bench.latvia.yuclid_proposers import OUTPUT, check_native_goals
from bench.latvia.yuclid_source_drawings import TANGENT_TRIANGLE, check_printed_points, inspect
from pipeline.solve import solve


def study(out, sweep, check):
    summary = load(sweep / "summary.json")
    if experiment(sweep, OUTPUT, False) != summary:
        raise ValueError("Invalid source sweep")
    source = load(sweep / "inputs.json")
    rows = {}
    for name, case in summary["cases"].items():
        if not case["wins"]:
            continue
        texts = {"root": source["problems"][name]}
        for win in case["wins"]:
            label = f"rank-{win['rank']:03d}"
            texts[label] = load(sweep / "records" / name / (label + ".json"))["problem"]
        screens = []
        for seed in range(1, 65):
            draws = {key: inspect(name, text, seed) for key, text in texts.items()}
            screens.append({key: drawing["checks"] for key, drawing in draws.items()})
            if all(all(d["checks"].values()) for d in draws.values()):
                break
        else:
            raise ValueError(f"No joint source-compatible drawing for {name}")
        cfg = deepcopy(source["config"])
        cfg["tools"]["ddar"]["options"]["seed"] = seed
        inputs = dict(sweep_sha256=sha256(sweep / "summary.json"), protocol_sha256=sha256(DEFAULT / "positions.md"),
                      config=cfg, budget=asdict(BUDGET), screened=screens, drawings=draws, texts=texts, seed=seed)
        if name == TANGENT_TRIANGLE:
            inputs["additional_protocol_sha256"] = sha256(DEFAULT / "positions-2025.md")
        path = out / (name + ".json")
        if not check and not path.exists():
            cells = {label: asdict(solve(text, cfg, BUDGET)) for label, text in texts.items()}
            replays = {label: asdict(solve(texts[label], cfg, BUDGET)) for label, res in cells.items() if res["solved"]}
            write_json(path, dict(inputs=inputs, cells=cells, replays=replays))
        row = load(path)
        if row["inputs"] != inputs or set(row["cells"]) != set(texts):
            raise ValueError(f"Input mismatch in {name}")
        wins = [key for key, res in row["cells"].items() if res["solved"]]
        if set(wins) != set(row["replays"]):
            raise ValueError(f"Replay set differs in {name}")
        for collection in (row["cells"], row["replays"]):
            for label, res in collection.items():
                if res["solved"] != bool(res["proof"]) or res["solved"] == bool(res["failure_reason"]) or res["aux"]:
                    raise ValueError(f"Inconsistent outcome in {name}/{label}")
                if res["solved"]:
                    check_native_goals(texts[label], res["proof"])
                    check_printed_points(name, res["proof"], draws[label])
        rows[name] = dict(seed=seed, outcomes={k: v["failure_reason"] or "proved" for k, v in row["cells"].items()},
                          same_transcript={k: row["replays"][k]["proof"] == row["cells"][k]["proof"] for k in wins},
                          record_sha256=sha256(path))
    if {out / (name + ".json") for name in rows} != set((out / "latvia").rglob("*.json")):
        raise ValueError("Unexpected source-position records")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=DEFAULT / "positions")
    parser.add_argument("--sweep", type=Path, default=DEFAULT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rows = study(args.output, args.sweep, args.check)
        target = args.output / "summary.json"
        if args.check:
            if rows != load(target):
                raise ValueError("Summary differs from records")
            print("Verified source-position retests and replays")
        else:
            write_json(target, rows)
