"""Enumerate, test and replay every fresh literal midpoint offered on the 13 saturated roots."""
import argparse
from collections import Counter
from dataclasses import asdict
import fcntl
from math import comb
from pathlib import Path

from bench.latvia.scan import write_json
from bench.latvia.scan_plan import sha256
from bench.latvia.yuclid_followup import BUDGET, load
from bench.latvia.yuclid_proposers import OUTPUT as PRIMARY, check_record, plan, summarize
from pipeline.solve import solve
from pipeline.tools import HeuristicsTool, ProofState

DEFAULT = PRIMARY.parent / "yuclid-midpoint-sweep"


def enumerate_offers(problem, family="midpoint"):
    from newclid.jgex.problem_builder import JGEXProblemBuilder

    root = ProofState.from_text(problem)
    root.builder = JGEXProblemBuilder(rng=0).with_problem_from_txt(root.text())
    root.problem_setup = root.builder.build()
    names = sorted(root.point_names())
    possible = {"midpoint": comb(len(names), 2), "circumcenter": comb(len(names), 3),
                "foot": 3 * comb(len(names), 3)}[family]
    offers = HeuristicsTool(kinds=[family], max_candidates=possible).run(root) or []
    clauses = [offer.clauses[0] for offer in offers]
    if len(set(clauses)) != len(clauses) or any(len(offer.clauses) != 1 for offer in offers):
        raise ValueError("Expected distinct single-clause heuristic offers")
    return dict(names=names, pairs=possible, offers=clauses)


def manifest(source, draw):
    primary = load(source / "inputs.json")
    if summarize(source, primary) != load(source / "summary.json"):
        raise ValueError("The source evidence differs from its saved summary")
    if draw and plan() != primary:
        raise ValueError("The primary experiment's solver, hardware or policy changed")
    return dict(protocol_sha256=sha256(DEFAULT / "protocol.md"), primary_inputs_sha256=sha256(source / "inputs.json"),
                primary_summary_sha256=sha256(source / "summary.json"), budget=asdict(BUDGET),
                config=primary["configurations"]["deduction"], problems=primary["cases"])


def experiment(out, source, run):
    expected = manifest(source, run)
    inputs_path = out / "inputs.json"
    if inputs_path.exists():
        inputs = load(inputs_path)
        if any(inputs[k] != v for k, v in expected.items()):
            raise ValueError("Experiment inputs changed")
    else:
        if not run or any((out / "records").rglob("*.json")):
            raise ValueError("Missing manifest for existing records")
        inputs = dict(expected, candidates={name: enumerate_offers(text) for name, text in expected["problems"].items()})
        write_json(inputs_path, inputs)
    if set(inputs["candidates"]) != set(expected["problems"]):
        raise ValueError("Candidate lists differ from the primary cohort")
    manifest_hash = sha256(inputs_path)
    files = set()

    def cell(name, label, text):
        path = out / "records" / name / (label + ".json")
        if run and not path.exists():
            result = asdict(solve(text, inputs["config"], BUDGET))
            write_json(path, dict(case=name, policy="deduction", problem=text, result=result,
                                  inputs_sha256=manifest_hash, cell=label))
        row = load(path)
        if row["cell"] != label or row["inputs_sha256"] != manifest_hash:
            raise ValueError(f"Unexpected measurement identity in {path}")
        files.add(path)
        return check_record(path, name, "deduction", text, max_depth=0), sha256(path)

    summaries = {}
    for name, text in expected["problems"].items():
        selection = inputs["candidates"][name]
        if enumerate_offers(text) != selection:
            raise ValueError(f"Candidate generation changed for {name}")
        root, root_hash = cell(name, "root", text)
        setup, goal = text.split("?")
        outcomes = Counter()
        wins, hashes = [], []
        for rank, clause in enumerate(selection["offers"], 1):
            extended = f"{setup.strip()}; {clause} ? {goal.strip()}"
            result, digest = cell(name, f"rank-{rank:03d}", extended)
            hashes.append(digest)
            outcomes[result["failure_reason"] or "proved"] += 1
            if result["solved"]:
                replay, replay_hash = cell(name, f"rank-{rank:03d}-replay", extended)
                wins.append(dict(rank=rank, clause=clause, replay_solved=replay["solved"],
                                 same_transcript=result["proof"] == replay["proof"], replay_sha256=replay_hash))
        summaries[name] = dict(raw_pairs=selection["pairs"], tested=len(hashes), outcomes=outcomes,
                               root=root["failure_reason"] or "proved", root_sha256=root_hash,
                               wins=wins, candidate_record_sha256=hashes)
        if run:
            print(name, len(hashes), dict(outcomes), flush=True)
    if files != set((out / "records").rglob("*.json")):
        raise ValueError("Unexpected measurement files")
    return dict(inputs_sha256=manifest_hash, cases=summaries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=DEFAULT)
    parser.add_argument("--source", type=Path, default=PRIMARY)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    out = args.output
    path = out / "summary.json"
    if args.check:
        if experiment(out, args.source, False) != load(path):
            raise ValueError("Summary differs from measurements")
        print("Verified the midpoint sweep and all winning-input replays")
    else:
        out.mkdir(parents=True, exist_ok=True)
        with (out / "study.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            write_json(path, experiment(out, args.source, True))
