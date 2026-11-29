"""Isolate a longer search budget or historical merge repair after a matched failure."""

import argparse
import os
from collections import Counter
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
import tempfile

from native_rule_replay import OUTPUT as BASE, TRANSFER, selected_cases
from python_midpoint_control import DOMAIN, digest, frozen_solver, read, write

OUTPUT = DOMAIN / "native-rule-followup"


def eligible(case):
    folder = BASE / "records" / case
    for arm in ("full", "restricted"):
        path = folder / (arm + ".json")
        if not path.exists():
            raise ValueError(f"Missing primary measurement {path}")
        base = read(path)
        reason = base["result"]["failure_reason"] or ""
        if arm == "full" and reason == "time limit (60s)":
            yield "budget180", arm, path, base
        if "TypeError: unhashable type: 'LineMerge'" in reason:
            yield "repair60", arm, path, base


def run(lane, mode, checkout, until):
    role = "original" if mode == "budget180" else "revised"
    plan = dict(read(TRANSFER), cpu_affinity=[1 + 2 * lane])
    if os.nice(0) < plan["nice"]:
        os.setpriority(os.PRIO_PROCESS, 0, plan["nice"])
    config, solve = frozen_solver(checkout, role, plan)
    ref_rules = read(checkout / config["tools"]["ddar"]["options"]["config"])
    for index, (name, case) in enumerate(selected_cases().items()):
        if index % 2 != lane:
            continue
        for change, arm, old, record in eligible(name):
            if change != mode:
                continue
            dest = OUTPUT / "records" / name / (change + "-" + arm + ".json")
            settings = dict(
                base_sha256=digest(old),
                protocol_sha256=digest(OUTPUT / "protocol.md"),
                source_manifest_sha256=plan["source_manifests_sha256"][role],
                case=name,
                arm=arm,
                change=change,
                case_sha256=record["inputs"]["problem_sha256"],
                cpu=1 + 2 * lane,
                role=role,
                time_s=180 if change == "budget180" else 60,
            )
            if dest.exists():
                if read(dest)["inputs"] != settings:
                    raise ValueError(dest)
                continue
            if datetime.now(timezone.utc) >= until:
                return
            cfg = deepcopy(config)
            cfg["budget"]["time_s"] = settings["time_s"]
            with tempfile.TemporaryDirectory() as tmp:
                if arm == "restricted":
                    rules = Path(tmp) / "restricted.json"
                    write(
                        rules,
                        dict(
                            ref_rules, enabled_rules=record["inputs"]["enabled_rules"]
                        ),
                    )
                    cfg["tools"]["ddar"]["options"]["config"] = str(rules)
                result = asdict(solve(case["text"], cfg))
            if result["solved"] != bool(result["proof"]) or result["solved"] == bool(
                result["failure_reason"]
            ):
                raise ValueError(name)
            write(dest, dict(inputs=settings, result=result))
            print(change, name, arm, result["failure_reason"] or "proved", flush=True)


def summary():
    rows = []
    for name in selected_cases():
        for change, arm, old, base in eligible(name):
            path = OUTPUT / "records" / name / (change + "-" + arm + ".json")
            if not path.exists():
                rows.append(dict(name=name, arm=arm, change=change, completed=False))
                continue
            measured = read(path)
            if (
                measured["inputs"]["base_sha256"] != digest(old)
                or measured["inputs"]["case"] != name
            ):
                raise ValueError(path)
            result = measured["result"]
            if result["solved"] != bool(result["proof"]):
                raise ValueError(path)
            rows.append(
                dict(
                    name=name,
                    arm=arm,
                    change=change,
                    completed=True,
                    sha256=digest(path),
                    outcome=result["failure_reason"] or "proved",
                )
            )
    expected = sum(row["completed"] for row in rows)
    if len(list((OUTPUT / "records").rglob("*.json"))) != expected:
        raise ValueError("Unexpected measured cells")
    counts = {
        m: dict(
            Counter(r.get("outcome", "unmeasured") for r in rows if r["change"] == m)
        )
        for m in ("budget180", "repair60")
    }
    write(OUTPUT / "summary.json", dict(rows=rows, counts=counts))
    print(counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lane", type=int, choices=(0, 1))
    parser.add_argument("--mode", choices=("budget180", "repair60"))
    parser.add_argument("--checkout", type=Path)
    parser.add_argument("--until", type=datetime.fromisoformat)
    args = parser.parse_args()
    if args.lane is None:
        summary()
    elif (
        not args.until
        or args.until.utcoffset() is None
        or not args.checkout
        or not args.mode
    ):
        parser.error(
            "A measured run requires a mode, checkout and timezone-aware cutoff"
        )
    else:
        run(args.lane, args.mode, args.checkout.resolve(), args.until)
