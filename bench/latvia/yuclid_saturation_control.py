"""Compare predeclared supplied constructions with matched stock-Yuclid controls."""
import argparse
from dataclasses import asdict
import fcntl
import hashlib
from importlib.util import find_spec
import os
from pathlib import Path
import re

from bench.latvia.scan import write_json
from bench.latvia.scan_plan import ROOT, sha256
from bench.latvia.yuclid_followup import (
    BUDGET, CONFIG, DEFAULT as NATIVE, inputs, load, matches_archive_inputs, record_path,
    require_solver_sources, runtime,
)
from pipeline.solve import solve

DEFAULT = ROOT / "results/latvia-domains/yuclid-saturation-control"
PLAN = DEFAULT / "plan.json"
CONDITIONS = ("unaugmented", "midpoint_ac")
INTERVENTIONS = {"z = midpoint z a c": "midpoint_ac", "e = parallelogram e p c q": "parallelogram_pcq"}
JGEX_DEFINITION = "newclid.jgex.constructions.complete_figure"


def add_construction(problem, intervention):
    setup, marker, goals = problem.partition("?")
    point = intervention.partition("=")[0].strip()
    if (not marker or not goals.strip() or intervention not in INTERVENTIONS
            or re.search(rf"\b{re.escape(point)}\b", problem)):
        raise ValueError("Expected a fresh predeclared constructor and the frozen proof goal")
    return f"{setup.strip()}; {intervention} ? {goals.strip()}"


def control_inputs(plan_path=PLAN):
    plan = load(plan_path)
    cases, native_reference = inputs(include_solver_sources=False)
    name = plan["name"]
    native_plan_path = NATIVE / "inputs.json"
    native_plan = load(native_plan_path)
    source = record_path(NATIVE, name)
    prior = load(source)["result"]
    if (plan["native_plan_sha256"] != sha256(native_plan_path)
            or not matches_archive_inputs(native_plan, native_reference)
            or plan["native_source_record_sha256"] != sha256(source) or prior["solved"]
            or prior["failure_reason"] != "DDAR saturated and no proposer tools are enabled"):
        raise ValueError("The plan must point to a validated stock-Yuclid saturation")
    source_path = ROOT / plan["source_statement"]
    intervention = plan["intervention"]
    condition = INTERVENTIONS.get(intervention)
    if (plan["source_statement_sha256"] != sha256(source_path)
            or condition is None or plan["budget"] != asdict(BUDGET)
            or plan["order"] != ["unaugmented", condition]
            or plan["seed"] != 0 or plan["python_hash_seed"] != 0):
        raise ValueError("The statement or prospective protocol changed")
    if "proof_reference" in plan and plan["proof_reference_sha256"] != sha256(ROOT / plan["proof_reference"]):
        raise ValueError("The prospectively cited proof reference changed")
    problem = cases[name]
    problems = {"unaugmented": problem, condition: add_construction(problem, intervention)}
    digests = {key: hashlib.sha256(value.encode()).hexdigest() for key, value in problems.items()}
    if digests != plan["problem_sha256"] or digests["unaugmented"] != native_plan["cases"][name]:
        raise ValueError("The matched problem inputs differ from their predeclared hashes")
    return plan, problems, {"plan_sha256": sha256(plan_path), "runtime": native_plan["runtime"]}


def collect(output, metadata, problems):
    results = {}
    for label, problem in problems.items():
        path = output / f"{label}.json"
        if not path.exists():
            continue
        row = load(path)
        result = row["result"]
        if (row["condition"] != label or row["problem"] != problem or row["execution"] != metadata
                or result["solved"] != bool(result["proof"]) or result["solved"] == bool(result["failure_reason"])
                or result["depth"] or result["aux"]
                or (result["solved"] and (result["tools_used"] != ["ddar"] or result["ddar_calls"] != 1))):
            raise ValueError(f"Invalid stored matched result for {label}")
        results[label] = {"outcome": result["failure_reason"] or "proved", "wall_time": result["wall_time"],
                          "load_time": result["load_time"], "source_sha256": sha256(path)}
    return results


def run(output, plan_path):
    plan, problems, metadata = control_inputs(plan_path)
    require_solver_sources(load(NATIVE / "inputs.json"))
    if runtime() != metadata["runtime"]:
        raise ValueError("Use the same stock Yuclid executable, software and CPU allocation")
    if "jgex_definition_module" in plan:
        if plan["jgex_definition_module"] != JGEX_DEFINITION:
            raise ValueError("Unexpected JGEX construction definition module")
        spec = find_spec(JGEX_DEFINITION)
        if spec is None or not spec.origin or plan["jgex_definition_sha256"] != sha256(Path(spec.origin)):
            raise ValueError("The JGEX construction definition differs from the preregistered source")
    output.mkdir(parents=True, exist_ok=True)
    fd = os.open(output, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        completed = collect(output, metadata, problems)
        for label, problem in problems.items():
            if label in completed:
                continue
            result = asdict(solve(problem, CONFIG, BUDGET))
            write_json(output / f"{label}.json",
                       {"condition": label, "problem": problem, "execution": metadata, "result": result})
            print(label, result["failure_reason"] or "proved", f"wall={result['wall_time']:.3f}s", flush=True)
        results = collect(output, metadata, problems)
        write_json(output / "summary.json", results)
        return results
    finally:
        os.close(fd)


def check(output, plan_path=PLAN):
    _, problems, metadata = control_inputs(plan_path)
    results = collect(output, metadata, problems)
    if set(results) != set(problems) or results != load(output / "summary.json"):
        raise ValueError("The matched archive is incomplete or differs from its summary")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=DEFAULT)
    parser.add_argument("--plan", type=Path, default=PLAN)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        results = check(args.output, args.plan)
        print(f"Verified {len(results)} matched Yuclid conditions")
    else:
        run(args.output.resolve(), args.plan)


if __name__ == "__main__":
    main()
