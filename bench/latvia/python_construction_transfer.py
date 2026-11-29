"""Replay all twelve selected native constructions on both historical Python engines."""
import argparse
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path

# Direct script execution leaves the solver import until the archived checkout is selected.
if __package__:
    from .python_midpoint_control import ARCHIVE, DOMAIN, PROFILE, digest, frozen_solver, read, sha, write
else:
    from python_midpoint_control import ARCHIVE, DOMAIN, PROFILE, digest, frozen_solver, read, sha, write

DEFAULT = DOMAIN / "python-construction-transfer"
ROLES = ("original", "revised")


def select():
    base = DOMAIN / "yuclid-midpoint-sweep"
    roots = read(DOMAIN / "yuclid-proposers/inputs.json")["cases"]
    chosen = {}

    def add(name, path, text, result):
        setup, goal = roots[name].split("?")
        prefix, suffix = text.split("?")
        if not (result["solved"] and result["proof"] and name not in chosen
                and prefix.strip().startswith(setup.strip() + ";") and suffix.strip() == goal.strip()):
            raise ValueError(f"Invalid positive control or mismatched input: {name}")
        chosen[name] = dict(root=roots[name], augmented=text, native_record=str(path.relative_to(DOMAIN)),
                            native_record_sha256=digest(path))

    for name, case in read(base / "summary.json")["cases"].items():
        if case["wins"]:
            rank = min(win["rank"] for win in case["wins"])
            path = base / "records" / name / f"rank-{rank:03d}.json"
            row = read(path)
            add(name, path, row["problem"], row["result"])

    name = "latvia/national/1992-93_43/extra/grade11/p1"
    path = DOMAIN / "yuclid-proposers/families/circle/records" / name / "heuristics-replay.json"
    row = read(path)
    add(name, path, row["problem"], row["result"])
    path = DOMAIN / "yuclid-saturation-control/open2009/111.json"
    row = read(path)
    add("latvia/open/2008-09_36/grade11/p4", path, row["problem"], row["result"])

    base = DOMAIN / "yuclid-source-intersections"
    for name in read(base / "summary.json"):
        path = base / name / "0.json"
        row = read(path)
        arm = next(key for key, result in row["cells"].items() if result["solved"])
        add(name, path, row["inputs"]["texts"][arm], row["cells"][arm])
    frozen = read(ARCHIVE / "original-inputs.json")
    if len(chosen) != 12 or any(sha(case["root"].encode()) != frozen["problems"][name]
                               for name, case in chosen.items()):
        raise ValueError("Unexpected cohort or changed frozen root")
    profile = read(PROFILE)
    return dict(cases=dict(sorted(chosen.items())), protocol_sha256=digest(DEFAULT / "protocol.md"),
                source_manifests_sha256={tag: digest(ARCHIVE / f"{tag}-inputs.json") for tag in ROLES},
                historical_configuration_manifest_sha256=digest(PROFILE),
                configuration_sha256=profile["configs"]["full-deduction.json"],
                rule_source_sha256=profile["sources"]["ddar/configs/domains/full.json"],
                budget=dict(time_s=60, memory_mb=2048, cpu_s=0), seed=0, python_hash_seed=0,
                cpu_affinity=[10], nice=10, threads=1)


def measure(out, plan, role, run_solver, deadline):
    config, solve = run_solver
    records = {}
    pairs = [(name, arm) for name in plan["cases"] for arm in ("root", "augmented")]
    signature = dict(plan_sha256=digest(out / "plan.json"), role=role)
    for name, arm in pairs:
        record = out / role / name / f"{arm}.json"
        text = plan["cases"][name]["augmented" if arm == "replay" else arm]
        expected = dict(**signature, case=name, condition=arm, problem_sha256=sha(text.encode()))
        if not record.exists() and solve:
            if deadline and datetime.now(timezone.utc) >= deadline:
                raise TimeoutError("Launch cutoff reached")
            write(record, dict(**expected, result=asdict(solve(text, config))))
        row = read(record)
        result = row["result"]
        if (any(row[k] != v for k, v in expected.items()) or result["solved"] != bool(result["proof"])
                or result["solved"] == bool(result["failure_reason"]) or result["depth"] or result["aux"]):
            raise ValueError(f"Invalid record for {role}/{name}/{arm}")
        records.setdefault(name, {})[arm] = dict(outcome=result["failure_reason"] or "proved",
                                               record_sha256=digest(record))
        if result["solved"] and arm == "augmented":
            pairs.append((name, "replay"))
        if arm == "replay":
            records[name][arm]["same_transcript"] = result["proof"] == read(record.with_name("augmented.json"))["result"]["proof"]
        if solve:
            print(role, name, arm, records[name][arm]["outcome"], flush=True)
    if len(list((out / role).rglob("*.json"))) != len(pairs):
        raise ValueError("Extra records outside the plan")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=(*ROLES, "verify"))
    parser.add_argument("checkout", type=Path, nargs="?")
    parser.add_argument("--output", type=Path, default=DEFAULT)
    parser.add_argument("--until", type=datetime.fromisoformat)
    args = parser.parse_args()
    if args.until and args.until.utcoffset() is None:
        parser.error("--until requires a UTC offset")
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with (out / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        plan = select()
        dest = out / "plan.json"
        if not dest.exists() and args.role != "verify":
            if any((out / role).exists() for role in ROLES):
                raise ValueError("Missing plan for previously measured cells")
            write(dest, plan)
        if read(dest) != plan:
            raise ValueError("Cohort or source inputs changed")
        if args.role != "verify":
            if not args.checkout:
                parser.error("A measurement requires the archived solver checkout")
            engine = frozen_solver(args.checkout.resolve(), args.role, plan)
            measure(out, plan, args.role, engine, args.until)
            return
        archive = {r["name"]: r for r in map(json.loads, (ARCHIVE / "full-deduction.jsonl").read_text().splitlines())}
        results = {role: measure(out, plan, role, (None, None), None) for role in ROLES}
        counts = {}
        for role, cases in results.items():
            counts[role] = {arm: dict(Counter(case[arm]["outcome"] for case in cases.values()))
                            for arm in ("root", "augmented")}
        matched = {}
        for name in plan["cases"]:
            new = read(out / "original" / name / "root.json")["result"]
            old = archive[name]
            matched[name] = {key: old[key] == new[key] for key in ("solved", "failure_reason", "rules_fired")}
        summary = dict(plan_sha256=digest(dest), original_archive_sha256=digest(ARCHIVE / "full-deduction.jsonl"),
                       historical_matches=matched, outcomes=counts, results=results)
        target = out / "summary.json"
        if target.exists() and read(target) != summary:
            raise ValueError("Existing summary does not reproduce")
        write(target, summary)
        print(counts)


if __name__ == "__main__":
    main()
