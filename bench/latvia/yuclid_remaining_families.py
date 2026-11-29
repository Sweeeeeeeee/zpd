"""Run the two remaining production single-point families on the four residual roots."""
import argparse
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
import fcntl
from pathlib import Path

from bench.latvia.scan import write_json
from bench.latvia.scan_plan import sha256
from bench.latvia.yuclid_followup import BUDGET, load
from bench.latvia.yuclid_midpoint_sweep import DEFAULT as MIDPOINTS, enumerate_offers
from bench.latvia.yuclid_proposers import OUTPUT, check_record, plan
from pipeline.solve import solve

DEFAULT = MIDPOINTS.parent / "yuclid-remaining-families"
OPEN2009 = "latvia/open/2008-09_36/grade11/p4"
FAMILIES = ("circumcenter", "foot")


def inputs(measuring):
    primary = load(OUTPUT / "inputs.json")
    if measuring and plan() != primary:
        raise ValueError("Use the matched hardware, solver, configuration and sources")
    midpoint_summary = MIDPOINTS / "summary.json"
    family_summary = OUTPUT / "families/summary.json"
    supplied_summary = MIDPOINTS.parent / "yuclid-saturation-control/open2009/summary.json"
    mids = load(midpoint_summary)["cases"]
    covered = {name for name, case in mids.items() if case["wins"]}
    covered.update(r["case"] for r in load(family_summary)["rows"] if r["outcome"].startswith("proved"))
    if load(supplied_summary)["rows"]["111"]["outcome"] == "proved":
        covered.add(OPEN2009)
    remaining = sorted(set(mids) - covered)
    if len(remaining) != 4:
        raise ValueError("The four-case residual cohort changed")
    candidates = {n: {kind: enumerate_offers(primary["cases"][n], kind)["offers"] for kind in FAMILIES}
                  for n in remaining}
    return dict(source_sha256={p.name if p.name != "summary.json" else p.parent.name: sha256(p)
                               for p in (midpoint_summary, family_summary, supplied_summary,
                                         OUTPUT / "inputs.json", DEFAULT / "protocol.md")},
                problems={n: primary["cases"][n] for n in remaining}, candidates=candidates,
                config=primary["configurations"]["deduction"], budget=asdict(BUDGET))


class Deadline(Exception):
    pass


def study(out, check, until):
    expected = inputs(not check)
    dest = out / "inputs.json"
    if not dest.exists():
        if check or any((out / "records").rglob("*.json")):
            raise ValueError("Missing experiment manifest")
        write_json(dest, expected)
    if expected != load(dest):
        raise ValueError("A source, candidate list or configuration differs from the manifest")
    manifest_sha = sha256(dest)
    seen = set()

    def cell(name, kind, label, problem):
        path = out / "records" / name / kind / (label + ".json")
        if not check and not path.exists():
            if until and datetime.now(timezone.utc) >= until:
                raise Deadline
            res = asdict(solve(problem, expected["config"], BUDGET))
            write_json(path, dict(case=name, policy="deduction", problem=problem, result=res,
                                  family=kind, label=label, inputs_sha256=manifest_sha))
        row = load(path)
        if (row["family"], row["label"], row["inputs_sha256"]) != (kind, label, manifest_sha):
            raise ValueError(f"Incorrect record identity in {path}")
        seen.add(path)
        return check_record(path, name, "deduction", problem, max_depth=0), sha256(path)

    rows = {}
    order = sorted(expected["problems"], key=lambda n: (sum(map(len, expected["candidates"][n].values())), n))
    for name in order:
        text = expected["problems"][name]
        root, digest = cell(name, "deduction", "root", text)
        rows[name] = dict(root=root["failure_reason"] or "proved", root_sha256=digest, families={})
        setup, goal = text.split("?")
        for family, offers in expected["candidates"][name].items():
            outcomes, wins, hashes = Counter(), [], []
            for rank, clause in enumerate(offers, 1):
                label = f"rank-{rank:03d}"
                problem = f"{setup.strip()}; {clause} ? {goal.strip()}"
                result, digest = cell(name, family, label, problem)
                outcomes[result["failure_reason"] or "proved"] += 1
                hashes.append(digest)
                if result["solved"]:
                    replay, replay_hash = cell(name, family, label + "-replay", problem)
                    wins.append(dict(rank=rank, clause=clause, same_transcript=result["proof"] == replay["proof"],
                                     replay_solved=replay["solved"], replay_sha256=replay_hash))
            rows[name]["families"][family] = dict(tested=len(hashes), outcomes=outcomes, wins=wins, sha256=hashes)
            if not check:
                print(name, family, len(offers), dict(outcomes), flush=True)
    if seen != set((out / "records").rglob("*.json")):
        raise ValueError("Unrecognized raw measurement files")
    return dict(inputs_sha256=manifest_sha, cases=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=DEFAULT)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--until", type=datetime.fromisoformat, help="UTC deadline with explicit offset")
    args = parser.parse_args()
    if args.until and args.until.utcoffset() is None:
        parser.error("--until requires a UTC offset")
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            rows = study(args.output, args.check, args.until)
        except Deadline:
            print("Launch cutoff reached; all completed measurements are on disk")
        else:
            dest = args.output / "summary.json"
            if args.check:
                if rows != load(dest):
                    raise ValueError("Archive summary differs from the measurements")
                print("Verified both complete family enumerations on every residual root")
            else:
                write_json(dest, rows)
