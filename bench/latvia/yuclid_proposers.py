"""Compare unaided depth-one proposal policies on every archived Yuclid saturation."""
import argparse
import fcntl
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from bench.latvia.scan import accepted_cases, write_json
from bench.latvia.scan_plan import ROOT, sha256
from bench.latvia.yuclid_followup import DEFAULT as NATIVE, check as check_native, load, runtime
from pipeline.solve import Budget, solve

OUTPUT = ROOT / "results/latvia-domains/yuclid-proposers"
BUDGET = Budget(time_s=60, load_s=30, memory_mb=2048)
POLICIES = {"deduction": "ddar_only", "heuristics": "heuristics_only", "mid": "mid_model"}
SATURATED = "DDAR saturated and no proposer tools are enabled"


def configurations():
    configs = {}
    for policy, stem in POLICIES.items():
        cfg = load(ROOT / f"pipeline/configs/{stem}.json")
        cfg.pop("_comment", None)
        cfg["strict_tools"] = True
        if policy != "deduction":
            cfg["search"] = dict(max_depth=1, branching=4, max_frontier=4, max_ddar_calls=5)
        configs[policy] = cfg
    return configs


def cases():
    previous = check_native(NATIVE)
    if not previous["complete"]:
        raise ValueError("Incomplete source cohort")
    frozen = accepted_cases()
    cohort = {row["name"]: frozen[row["name"]] for row in previous["rows"] if row["outcome"] == SATURATED}
    if len(cohort) != 13:
        raise ValueError("Source cohort changed")
    return cohort


def plan():
    from importlib.metadata import version
    paths = [NATIVE / "summary.json", OUTPUT / "protocol.md", ROOT / "ddar/configs/yuclid.json",
             ROOT / "geo-lm/runs/mid/best.pt", *sorted((ROOT / "geo-lm/geo_lm").glob("*.py")),
             *sorted((ROOT / "ddar").glob("*.py")), *sorted((ROOT / "pipeline").glob("*.py"))]
    return dict(runtime=runtime(), packages={p: version(p) for p in ("numpy", "torch", "sympy", "pydantic")},
                budget=asdict(BUDGET), configurations=configurations(), cases=cases(), hash_seed=0, geometry_seed=0,
                sources={str(p.relative_to(ROOT)): sha256(p) for p in paths})


def augmented(text, result):
    setup, goal = text.split("?")
    clauses = [clause for proposal in result["aux"] for clause in proposal["clauses"]]
    return "; ".join([setup.strip(), *clauses]) + " ? " + goal.strip()


def record(out, name, policy):
    return out / "records" / name / (policy + ".json")


def check_native_goals(text, proof):
    expected = [goal for goal in text.partition("?")[2].split(";") if goal.strip()]
    block = proof.partition("# Goals")[2].partition("# Proof:")[0]
    lines = [line.strip() for line in block.splitlines() if line.strip()]
    if not expected or len(lines) != len(expected) or any(": Proved" not in line for line in lines):
        raise ValueError("The native transcript must mark each input goal as proved")


def check_record(path, name, policy, text, max_depth=1):
    row = load(path)
    res = row["result"]
    if (row["case"], row["policy"], row["problem"]) != (name, policy, text):
        raise ValueError(f"Inconsistent input in {path}")
    if res["solved"] != bool(res["proof"]) or res["solved"] == bool(res["failure_reason"]):
        raise ValueError(f"Inconsistent outcome in {path}")
    if res["solved"]:
        check_native_goals(text, res["proof"])
        if res["depth"] != len(res["aux"]) or res["depth"] > max_depth:
            raise ValueError(f"Unexpected winning depth in {path}")
        if (policy == "deduction" or policy.endswith("-replay")) and res["depth"] != 0:
            raise ValueError(f"Unexpected search construction in {path}")
        if any(a["source"] != {"mid": "transformer", "heuristics": "heuristics"}[policy] for a in res["aux"]):
            raise ValueError(f"Unexpected proposer in {path}")
    return res


def summarize(out, manifest):
    totals = {policy: Counter() for policy in POLICIES}
    rows = []
    expected = set()
    for name, text in manifest["cases"].items():
        for policy in POLICIES:
            path = record(out, name, policy)
            result = check_record(path, name, policy, text)
            expected.add(path)
            outcome = result["failure_reason"] or f"proved at depth {result['depth']}"
            totals[policy][outcome] += 1
            row = dict(case=name, policy=policy, outcome=outcome, record_sha256=sha256(path))
            if result["solved"] and result["depth"]:
                replay_path = record(out, name, policy + "-replay")
                replay = check_record(replay_path, name, policy + "-replay", augmented(text, result))
                expected.add(replay_path)
                row.update(replay_solved=replay["solved"], same_transcript=replay["proof"] == result["proof"],
                           replay_sha256=sha256(replay_path), clauses=result["aux"][0]["clauses"])
            rows.append(row)
    if set((out / "records").rglob("*.json")) != expected:
        raise ValueError("Unexpected records in the study archive")
    return dict(totals=totals, rows=rows)


def measure(out, name, policy, problem, config, source_hash):
    path = record(out, name, policy)
    settings = dict(source_hash=source_hash, config=config, budget=asdict(BUDGET))
    if path.exists():
        if load(path).get("settings") != settings:
            raise ValueError(f"Cached measurement has a different or unknown configuration: {path}")
    else:
        result = asdict(solve(problem, config, BUDGET))
        write_json(path, dict(case=name, policy=policy, problem=problem, settings=settings, result=result))
        print(name, policy, result["failure_reason"] or "proved", flush=True)
    return check_record(path, name, policy, problem, config["search"]["max_depth"])


def run(out):
    manifest = plan()
    out.mkdir(parents=True, exist_ok=True)
    with (out / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        path = out / "inputs.json"
        if path.exists() and load(path) != manifest:
            raise ValueError("Existing experiment has different inputs")
        summary_path = out / "summary.json"
        if summary_path.exists():
            if not path.exists() or summarize(out, manifest) != load(summary_path):
                raise ValueError("Inconsistent completed primary archive")
            return
        write_json(path, manifest)
        source_hash = sha256(path)
        for i, (name, text) in enumerate(manifest["cases"].items()):
            order = ("mid", "heuristics") if i % 2 else ("heuristics", "mid")
            for policy in ("deduction", *order):
                result = measure(out, name, policy, text, manifest["configurations"][policy], source_hash)
                if result["solved"] and result["depth"]:
                    measure(out, name, policy + "-replay", augmented(text, result), manifest["configurations"]["deduction"], source_hash)
        write_json(out / "summary.json", summarize(out, manifest))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        manifest = load(args.output / "inputs.json")
        if (manifest["cases"] != cases() or manifest["configurations"] != configurations()
                or manifest["budget"] != asdict(BUDGET)
                or summarize(args.output, manifest) != load(args.output / "summary.json")):
            raise ValueError("Archive differs from cohort, protocol or raw measurements")
        print("Verified all 39 policy records and all required proof replays")
    else:
        run(args.output)
