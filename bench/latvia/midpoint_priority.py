"""Test whether construction ordering hid a known useful midpoint."""
from argparse import ArgumentParser
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path

from bench.latvia.scan import write_json
from bench.latvia.yuclid_followup import load
from bench.latvia.yuclid_proposers import OUTPUT, BUDGET, augmented, plan
from pipeline.search import load_tool
from pipeline.solve import solve
from pipeline.tools import ProofState

CASE = "latvia/national/1988-89_39/grade08/p3"


def run(path, source):
    primary = load(source / "inputs.json")
    if plan() != primary:
        raise ValueError("Use the primary experiment runtime and sources")
    text = primary["cases"][CASE]
    base = primary["configurations"]["heuristics"]
    state = ProofState.from_text(text)
    load_tool("ddar", base["tools"]["ddar"]).run(state)
    if state.error or state.solved:
        raise ValueError("Expected a constructed, saturated root")
    rows = {}
    for label in ("all_kinds", "midpoints_only"):
        cfg = deepcopy(base)
        spec = cfg["tools"]["heuristics"]
        if label == "midpoints_only":
            spec["options"]["kinds"] = ["midpoint"]
        # Enumerate every location possible under these constructors to locate AC's midpoint.
        # For n points there are under 2*n**3 midpoint, circle, and foot constructions in total.
        all_spec = deepcopy(spec)
        all_spec["options"]["max_candidates"] = 2 * len(state.problem_setup.points)**3
        proposals = [p.clauses[0] for p in load_tool("heuristics", all_spec).run(state)]
        top = [p.clauses[0] for p in load_tool("heuristics", spec).run(state)]
        if top != proposals[:len(top)]:
            raise ValueError("The expanded list disagrees with the production proposer ordering")
        result = asdict(solve(text, cfg, BUDGET))
        expanded = None
        if result["solved"] and result["depth"]:
            expanded = asdict(solve(augmented(text, result), primary["configurations"]["deduction"], BUDGET))
        rows[label] = dict(config=cfg, proposals=proposals, returned=top, result=result, replay=expanded)
    write_json(path, dict(case=CASE, problem=text, seed=0, budget=asdict(BUDGET), conditions=rows))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    run(args.output, args.source)
