"""Compare archived Python deduction with and without an oracle native-rule restriction."""

import argparse
from collections import Counter
from copy import deepcopy
from dataclasses import asdict
import json
from pathlib import Path
import tempfile

from python_midpoint_control import (
    DOMAIN,
    REPO,
    digest,
    frozen_solver,
    read,
    sha,
    write,
)

OUTPUT = DOMAIN / "native-rule-replay"
TRANSFER = DOMAIN / "python-construction-transfer/plan.json"


def selected_cases():
    cases = {}
    augmented = read(TRANSFER)["cases"]
    entries = read(DOMAIN / "yuclid-followup/summary.json")["rows"]
    for item in entries:
        name = item["name"]
        if name in augmented:
            saved = augmented[name]
            path = DOMAIN / saved["native_record"]
            if digest(path) != saved["native_record_sha256"]:
                raise ValueError(name)
            record = read(path)
            text = saved["augmented"]
            if "cells" in record:
                result = next(
                    v
                    for arm, v in record["cells"].items()
                    if record["inputs"]["texts"][arm] == text and v["solved"]
                )
            else:
                result = record["result"]
                if record["problem"] != text:
                    raise ValueError(name)
        elif item["outcome"] == "proved":
            path = DOMAIN / "yuclid-followup/records" / (name + ".json")
            record = read(path)
            result = record["result"]
            source = (
                REPO
                / "problems/latvia/geometry_translated"
                / (name.removeprefix("latvia/") + ".txt")
            )
            (text,) = [
                s.strip()
                for s in source.read_text().splitlines()
                if s.strip() and not s.startswith("#")
            ]
            if record["formalization_sha256"] != sha(text.encode()):
                raise ValueError(name)
        else:
            continue
        if not result["proof"] or not result["solved"]:
            raise ValueError(name)
        cases[name] = dict(
            text=text,
            augmented=name in augmented,
            native_record_sha256=digest(path),
            native_labels=sorted(
                k for k in result["rules_in_proof"] if k.startswith("r")
            ),
        )
    if len(cases) != 42 or len(augmented) != 12:
        raise ValueError("Changed native proof cohort")
    return dict(sorted(cases.items()))


def run(lane, checkout):
    plan = read(TRANSFER)
    config, solve = frozen_solver(
        checkout, "original", dict(plan, cpu_affinity=[1 + 2 * lane])
    )
    rules = read(checkout / config["tools"]["ddar"]["options"]["config"])
    cases = selected_cases()
    for index, (name, case) in enumerate(cases.items()):
        if index % 2 != lane:
            continue
        keep = [
            rule for rule in rules["enabled_rules"] if rule in case["native_labels"]
        ]
        with tempfile.TemporaryDirectory() as temporary:
            restricted = Path(temporary) / "restricted.json"
            write(restricted, dict(rules, enabled_rules=keep))
            cfg = deepcopy(config)
            cfg["tools"]["ddar"]["options"]["config"] = str(restricted)
            arms = (
                ["full", "restricted"]
                if (index // 2) % 2 == 0
                else ["restricted", "full"]
            )
            for arm in arms:
                output = OUTPUT / "records" / name / (arm + ".json")
                identity = dict(
                    name=name,
                    arm=arm,
                    cpu=1 + 2 * lane,
                    protocol_sha256=digest(OUTPUT / "protocol.md"),
                    original_manifest_sha256=plan["source_manifests_sha256"][
                        "original"
                    ],
                    problem_sha256=sha(case["text"].encode()),
                    augmented=case["augmented"],
                    native_record_sha256=case["native_record_sha256"],
                    native_labels=case["native_labels"],
                    unavailable_labels=sorted(set(case["native_labels"]) - set(keep)),
                    enabled_rules=rules["enabled_rules"] if arm == "full" else keep,
                )
                if output.exists():
                    record = read(output)
                    if record["inputs"] != identity:
                        raise ValueError(output)
                else:
                    record = dict(
                        inputs=identity,
                        result=asdict(
                            solve(case["text"], config if arm == "full" else cfg)
                        ),
                    )
                    write(output, record)
                result = record["result"]
                if result["solved"] != bool(result["proof"]) or result[
                    "solved"
                ] == bool(result["failure_reason"]):
                    raise ValueError(output)
                if arm == "restricted" and result["solved"]:
                    arms.append("restricted-repeat")
                print(name, arm, result["failure_reason"] or "proved", flush=True)


def summary():
    rows = []
    for name, case in selected_cases().items():
        folder = OUTPUT / "records" / name
        arms = {p.stem: read(p) for p in folder.glob("*.json")}
        expected = {"full", "restricted"}
        if arms["restricted"]["result"]["solved"]:
            expected.add("restricted-repeat")
        if arms.keys() != expected:
            raise ValueError(name)
        for label, r in arms.items():
            if (
                r["inputs"]["name"] != name
                or r["inputs"]["arm"] != label
                or r["inputs"]["native_record_sha256"] != case["native_record_sha256"]
                or r["inputs"]["problem_sha256"] != sha(case["text"].encode())
                or r["result"]["solved"] != bool(r["result"]["proof"])
            ):
                raise ValueError(name)
        rows.append(
            dict(
                name=name,
                augmented=case["augmented"],
                outcomes={
                    k: r["result"]["failure_reason"] or "proved"
                    for k, r in arms.items()
                },
                hashes={k: digest(folder / (k + ".json")) for k in arms},
                identical_repeat=(
                    arms["restricted-repeat"]["result"]["proof"]
                    == arms["restricted"]["result"]["proof"]
                )
                if "restricted-repeat" in arms
                else None,
            )
        )
    result = dict(
        counts={
            k: dict(Counter(r["outcomes"][k] for r in rows))
            for k in ("full", "restricted")
        },
        rows=rows,
    )
    write(OUTPUT / "summary.json", result)
    print(json.dumps(result["counts"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lane", type=int, choices=(0, 1))
    parser.add_argument("--checkout", type=Path)
    args = parser.parse_args()
    if args.lane is None:
        summary()
    else:
        run(args.lane, args.checkout.resolve())
