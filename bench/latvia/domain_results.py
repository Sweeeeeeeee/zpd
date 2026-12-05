"""Summarize the published Latvian full-domain runs against their frozen input IDs."""
import json
from collections import Counter
from pathlib import Path

POLICIES = {"deduction": "Deduction alone", "heuristics": "Deduction + heuristics",
            "combined": "Deduction + model and heuristics"}


def full_domain_results(folder: Path):
    inputs = json.loads((folder / "inputs.json").read_text())
    names = set(inputs["problems"])
    policies = {}
    solved_sets = []
    for policy in POLICIES:
        config = "full-" + policy
        path = folder / (config + ".jsonl")
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        if len(rows) != len(names) or {r["name"] for r in rows} != names:
            raise ValueError(f"Missing or duplicate input IDs in {path}")
        counts = Counter()
        proved = set()
        for row in rows:
            if row["config"] != config:
                raise ValueError(f"Wrong configuration in {path}")
            reason = row["failure_reason"] or ""
            if row["solved"]:
                if not row["proof"] or reason:
                    raise ValueError(f"Inconsistent proof for {row['name']}")
                proved.add(row["name"])
                counts["with_aux"] += bool(row["aux"])
            elif reason.startswith("time limit"):
                counts["timeouts"] += 1
            elif reason.startswith(("deduction engine failed:", "crashed:")):
                counts["errors"] += 1
            elif reason == "DDAR saturated and no proposer tools are enabled":
                counts["saturated"] += 1
            else:
                counts["other"] += 1
        policies[policy] = {key: counts[key] for key in ("with_aux", "timeouts", "errors", "saturated", "other")}
        policies[policy]["proved"] = len(proved)
        solved_sets.append(proved)
    return {"cases": len(names), "policies": policies, "proved_by_all": len(set.intersection(*solved_sets)),
            "proved_by_any": len(set.union(*solved_sets))}
