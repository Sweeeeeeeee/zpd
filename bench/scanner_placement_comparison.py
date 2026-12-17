"""Compare reviewed drawing retry caps without rerunning numerical or symbolic search."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from bench.latvia.scan import write_json


CAPS = (1, 8, 16, 32, 64, 128)


def at_cap(row, cap):
    if row.get("selected_attempt", cap + 1) <= cap:
        return row["status"]
    if any("placement_failures" in attempt for attempt in row["rejected_attempts"][:cap]):
        return "source_placement_failed"
    return "drawing_failed"


def compare(original_bytes, followup_bytes, primary_bytes):
    original, followup, primary = map(json.loads, (original_bytes, followup_bytes, primary_bytes))
    cases = {case["id"]: case for case in original["cases"]}
    included = {row["id"] for row in primary["results"]}
    first = set(original["seeds"])
    if original["register_sha256"] != followup["register_sha256"] or original["software"] != followup["software"]:
        raise ValueError("The source review or numerical runtime changed between drawing studies.")
    if original["try_limit_per_seed"] != 32 or followup["try_limit_per_seed"] != 128:
        raise ValueError("Expected the frozen 32-attempt run and its 128-attempt repeat.")
    data = {}
    for case in followup["cases"]:
        name = case["id"]
        old = cases[name]
        if old["input_sha256"] != case["input_sha256"]:
            raise ValueError(f"Input changed for {name}.")
        rows = {row["seed"]: row for row in case["drawings"]}
        for before in old["drawings"]:
            after = rows[before["seed"]]
            same_figure = "figure_sha256" not in before or (
                before["figure_sha256"] == after.get("figure_sha256") and
                before["selected_attempt"] == after.get("selected_attempt"))
            if before["status"] != at_cap(after, 32) or not same_figure:
                raise ValueError(f"The first 32 attempts changed for {name}, seed {before['seed']}.")
        if name in included:
            data[name] = {"input_sha256": case["input_sha256"], "drawings": [
                {key: value for key, value in row.items() if key != "rejected_attempts"} for row in rows.values()]}
    if set(data) != included or set(cases) != {case["id"] for case in followup["cases"]}:
        raise ValueError("The reviewed cases differ between drawing runs.")
    qualified = [row for case in followup["cases"] if case["id"] in included for row in case["drawings"]]
    by_seed_group = {group: {cap: dict(Counter(at_cap(row, cap) for row in qualified if (row["seed"] in first) == old))
                             for cap in CAPS} for group, old in (("original_seeds", True), ("additional_seeds", False))}
    return {"cohort": original["cohort"], "reviewed_goals": len(included), "drawings": len(qualified),
            "original_seeds": sorted(first), "additional_seeds": sorted(set(followup["seeds"]) - first),
            "prefix_agrees_with_original_report": True, "by_seed_group": by_seed_group, "cases": data,
            "original_sha256": sha256(original_bytes).hexdigest(), "followup_sha256": sha256(followup_bytes).hexdigest(),
            "primary_sha256": sha256(primary_bytes).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("original", "followup", "primary", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    write_json(args.output, compare(args.original.read_bytes(), args.followup.read_bytes(), args.primary.read_bytes()))


if __name__ == "__main__":
    main()
