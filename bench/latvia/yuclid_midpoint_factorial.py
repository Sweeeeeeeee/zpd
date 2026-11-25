"""Run the predeclared eight-subset midpoint diagnostic in a pinned solver tree."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import fcntl
import hashlib
from itertools import product
import os
from pathlib import Path
import re

from bench.latvia.scan import write_json
from bench.latvia.scan_plan import ROOT, sha256
from bench.latvia.translation_status import GT, problem_line
from bench.latvia.yuclid_followup import BUDGET, DEFAULT as NATIVE, load, record_path, runtime
import pipeline.solve as solver

DEFAULT = ROOT / "results/latvia-domains/yuclid-saturation-control/open2009"
CONSTRUCTORS = ("u = midpoint u a d", "v = midpoint v b e", "w = midpoint w c f")


def inputs():
    path = DEFAULT / "plan.json"
    plan = load(path)
    name = plan["name"]
    native_path = NATIVE / "inputs.json"
    native = load(native_path)
    prior = record_path(NATIVE, name)
    if (plan["native_plan_sha256"] != sha256(native_path) or plan["native_record_sha256"] != sha256(prior)
            or load(prior)["result"]["failure_reason"] != "DDAR saturated and no proposer tools are enabled"
            or plan["budget"] != asdict(BUDGET) or plan["seed"] != 0 or plan["python_hash_seed"] != 0
            or plan["constructors"] != list(CONSTRUCTORS)):
        raise ValueError("Unexpected factorial conditions or source saturation")
    for key in ("source_statement", "proof_reference"):
        if plan[key + "_sha256"] != sha256(ROOT / plan[key]):
            raise ValueError(f"Frozen reference changed: {key}")
    problem = problem_line(GT / Path(name).relative_to("latvia").with_suffix(".txt"))
    setup, marker, goals = problem.partition(" ? ")
    if not marker or any(re.search(rf"\b{p}\b", problem) for p in "uvw"):
        raise ValueError("Expected a frozen goal and fresh midpoint names")
    cells = {}
    for bits in product((0, 1), repeat=3):
        label = "".join(map(str, bits))
        added = [clause for bit, clause in zip(bits, CONSTRUCTORS, strict=True) if bit]
        text = "; ".join([setup, *added]) + " ? " + goals
        digest = hashlib.sha256(text.encode()).hexdigest()
        if plan["cells"][label] != {"constructors": added, "problem_sha256": digest}:
            raise ValueError(f"Predeclared condition changed: {label}")
        cells[label] = text
    if plan["cells"]["000"]["problem_sha256"] != native["cases"][name] or list(plan["cells"]) != list(cells):
        raise ValueError("Invalid frozen baseline or cell order")
    return plan, native, cells, sha256(path)


def used_midpoints(proof):
    assumptions, _, trace = proof.partition("# Proof:")
    trace = trace.partition("# Appendix:")[0]
    facts = re.findall(r"^\[(C\d+)\] : ([UVW]) is the midpoint of (?:AD|BE|CF)$", assumptions, re.M)
    return sorted(point for fact, point in facts if f"[{fact}]" in trace)


def summarize(output, cells, plan_hash):
    rows = {}
    for label, text in cells.items():
        path = output / (label + ".json")
        if not path.exists():
            continue
        row = load(path)
        r = row["result"]
        if (row["condition"] != label or row["problem"] != text or row["plan_sha256"] != plan_hash
                or r["solved"] != bool(r["proof"]) or r["solved"] == bool(r["failure_reason"])
                or r["depth"] or r["aux"]):
            raise ValueError(f"Invalid saved factorial cell {label}")
        used = used_midpoints(r["proof"]) if r["solved"] else []
        if any(label["UVW".index(p)] != "1" for p in used):
            raise ValueError(f"Proof cites an unprovided midpoint: {label}")
        rows[label] = {"outcome": r["failure_reason"] or "proved", "used_midpoints": used,
                       "wall_time": r["wall_time"], "load_time": r["load_time"], "record_sha256": sha256(path)}
    return {"expected": len(cells), "measured": len(rows), "rows": rows}


def run(output, source, cutoff):
    _, native, cells, plan_hash = inputs()
    if runtime() != native["runtime"]:
        raise ValueError("Use the archived executable, software and CPU allocation")
    solver_inputs = {p: digest for p, digest in native["file_sha256"].items()
                     if p.startswith(("pipeline/", "ddar/"))}
    if any(sha256(source / name) != expected for name, expected in solver_inputs.items()):
        raise ValueError("The isolated solver tree differs from the archived source hashes")
    solver.ROOT = source
    os.environ["PYTHONPATH"] = str(source)
    config = source / "pipeline/configs/ddar_only.json"
    output.mkdir(parents=True, exist_ok=True)
    fd = os.open(output, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        completed = summarize(output, cells, plan_hash)["rows"]
        for label, text in cells.items():
            if label in completed:
                continue
            if cutoff and datetime.now(timezone.utc) >= cutoff:
                break
            result = asdict(solver.solve(text, config, BUDGET))
            write_json(output / (label + ".json"), {"condition": label, "problem": text, "plan_sha256": plan_hash,
                                                     "result": result})
            write_json(output / "summary.json", summarize(output, cells, plan_hash))
            print(label, result["failure_reason"] or "proved", flush=True)
        write_json(output / "summary.json", summarize(output, cells, plan_hash))
    finally:
        os.close(fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--stop-at", type=datetime.fromisoformat)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        _, _, cells, plan_hash = inputs()
        summary = summarize(args.output, cells, plan_hash)
        if summary != load(args.output / "summary.json"):
            raise ValueError("Factorial summary differs from the records")
        print(f"Verified {summary['measured']}/{summary['expected']} factorial cells")
    else:
        if args.source is None or (args.stop_at and args.stop_at.tzinfo is None):
            parser.error("Supply --source and use a UTC offset for any cutoff")
        run(args.output.resolve(), args.source.resolve(), args.stop_at)


if __name__ == "__main__":
    main()
