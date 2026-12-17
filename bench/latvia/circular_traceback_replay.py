"""Check recovered proof text and replay it with the independent scanner."""

import argparse
import hashlib
import json
import re
from fractions import Fraction
from itertools import combinations
from pathlib import Path

import bench.latvia.exact_coordinates  # Load symbolic dependencies before forking the bounded checker.
from bench.latvia.ar_audit import angle_implication, equation, parse_appendix
from bench.scanner_certificate import HOSTED_WALL_LIMIT, TIME_LIMIT, goal_certificate
from bench.scanner_replay import REFERENCE, STEP, noncollinear_requests, replay


def directions(text):
    if text.endswith(" are collinear"):
        names = text.removesuffix(" are collinear").split(", ")
        sides = ["".join(pair) for pair in combinations(sorted(names), 2)]
        return [({sides[0]: -1, side: 1}, Fraction(0)) for side in sides[1:]]
    return [equation("Angle", text)]


def check_recovered_angles(case, rules, counts):
    given, body = case["proof"].split("## Assumptions:", 1)[1].split("# Proof:", 1)
    given, goals = given.split("# Goals", 1)
    known = dict(re.findall(r"\[([CN][0-9]+)\] : (.+)", given))
    body, appendix = body.split("# Appendix: AR deductions:", 1)
    algebra = {entry["step"]: entry for entry in parse_appendix(appendix, case["id"])}
    lines = body.strip().splitlines()
    for index, line in enumerate(lines):
        number, cites, label, result = STEP.fullmatch(line).groups()
        assert int(number) == index
        target, ref = REFERENCE.fullmatch(result).groups()
        assert ref == str(index)
        premises = []
        for cite in re.split(r"(?<=\]), ", cites):
            fact, key = REFERENCE.fullmatch(cite).groups()
            assert known[key] == fact
            premises.append(fact)
        if label == "AR Deduction":
            entry = algebra.pop(index)
            assert entry["kind"] == "Angle" and entry["goal"] == target
            assert sorted(entry["premises"]) == sorted(premises)
            goal, = directions(target)
            assert angle_implication([*(eq for fact in premises for eq in directions(fact)), goal]) == "follows"
            counts["verified_angle_steps"] += 1
            for missing in premises:
                if missing.endswith(" are collinear"):
                    counts["tested_missing_collinear_premises"] += 1
                    remaining = [eq for fact in premises if fact != missing for eq in directions(fact)]
                    if angle_implication([*remaining, goal]) != "follows":
                        counts["rejected_missing_collinear_premises"] += 1
        else:
            assert label.partition(" ")[0] in rules
            counts["named_steps"] += 1
        known[ref] = target
    assert not algebra and len(lines) == case["steps"]
    goal, ref = goals.strip().split(" : Proved ")
    assert known[ref[1:-1]] == goal and [goal] == case["goals"]
    assert sum(key.startswith("N") for key in known) == case["numerical_checks"]


def audit(original, recovered):
    source = json.loads(original.read_text(encoding="utf-8"))
    records = json.loads(recovered.read_text(encoding="utf-8"))
    if isinstance(records, dict):
        records = records["cases"]
    keys = [(row["id"], row["input"]) for row in records]
    if keys != [(row["id"], row["input"]) for row in source["inputs"]]:
        raise ValueError("The recovered transcripts do not match the archived inputs.")
    rules = set(source["configs"]["circles"]["all"]["enabled_rules"])
    counts = dict.fromkeys(("named_steps", "verified_angle_steps", "tested_missing_collinear_premises",
                            "rejected_missing_collinear_premises"), 0)
    results = []
    for case in records:
        if not case["success"]:
            continue
        check_recovered_angles(case, rules, counts)
        text, proof = case["input"], case["proof"]
        requested = noncollinear_requests(text, proof)
        goal = goal_certificate(text, reuse_imports=True, noncollinear=requested)
        transcript = replay(text, proof, rules, angle_algebra=True, ratio_algebra=True,
                            noncollinear=goal.get("noncollinear", ()))
        results.append({"id": case["id"], "goal_certificate": goal, "transcript_check": transcript})
    return {"extraction_review_sha256": hashlib.sha256(original.read_bytes()).hexdigest(),
            "recovered_transcripts_sha256": hashlib.sha256(recovered.read_bytes()).hexdigest(),
            "source_sha256": {name: hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in (
                "bench/latvia/circular_traceback_replay.py", "bench/scanner_certificate.py", "bench/scanner_replay.py",
                "bench/latvia/ar_audit.py", "bench/latvia/exact_coordinates.py")},
            "coordinate_cpu_limit_seconds": TIME_LIMIT, "coordinate_wall_limit_seconds": HOSTED_WALL_LIMIT,
            "validation": counts, "cases": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("extraction_review", type=Path)
    parser.add_argument("recovery", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(audit(args.extraction_review, args.recovery), file, ensure_ascii=False, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main()
