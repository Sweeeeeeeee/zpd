"""Summarize an interrupted or completed one-point JGEX proposer comparison."""
import argparse
import json
import sys
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bench.dataset import read_problems


def rows(path):
    records = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    index = {r["name"]: r for r in records}
    if len(index) != len(records):
        raise ValueError(f"Duplicate problem ID in {path}")
    return index


def result_line(domain, label, measured, eligible):
    if not measured:
        return f"| {domain} | {label} | 0 / {eligible} | — | — | — | — | — | — | — |"
    reasons = [row["reason"] or "" for row in measured]
    timeouts = sum(reason.startswith("time limit") for reason in reasons)
    errors = sum(reason.startswith(("problem could not be built", "deduction engine failed",
                                    "crashed", "load limit")) for reason in reasons)
    proved = sum(row["solved"] for row in measured)
    other = len(measured) - proved - timeouts - errors
    wall = median(row["wall"] for row in measured)
    loaded = [row["load"] for row in measured if row.get("load") is not None]
    load = f"{median(loaded):.1f}" if len(loaded) == len(measured) else "—"
    return (f"| {domain} | {label} | {len(measured)} / {eligible} | "
            f"{proved} | {timeouts} | {errors} | {other} | "
            f"{wall:.1f} | {load} | {max(row['mem'] for row in measured):.0f} |")


def render(folder, problem_ids):
    lines = ["# Single-level proposer comparison on JGEX", "",
             "Deduction was scheduled on the fixed sample in each domain. Each proposer was then "
             "scheduled on that domain’s measured deduction failures. Each outcome column counts recorded cases. "
             "Other unproved outcomes include deduction exhaustion and depth limits. Median wall time includes loading.", "",
             "| Domain | Policy | Measured / eligible | Proofs | Search timeouts | Engine or load errors | Other unproved | "
             "Median wall s | Median load s | Peak MiB |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for domain in sorted(p for p in folder.iterdir() if p.is_dir()):
        baseline_file = domain / "ddar.jsonl"
        if not baseline_file.exists():
            if any(domain.glob("*.jsonl")):
                raise ValueError(f"Missing deduction baseline in {domain}")
            continue
        baseline = rows(baseline_file)
        if baseline.keys() - problem_ids:
            raise ValueError(f"Unexpected baseline IDs in {domain}")
        lines.append(result_line(domain.name, "Deduction", baseline.values(), len(problem_ids)))
        failures = {name for name, row in baseline.items() if not row["solved"]}
        for path in sorted(domain.glob("*.jsonl")):
            if path.stem in ("ddar", "ag1_trial"):
                continue
            measured = rows(path)
            if measured.keys() - failures:
                raise ValueError(f"Proposer rows outside the measured deduction failures in {path}")
            lines.append(result_line(domain.name, path.stem, measured.values(), len(failures)))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=ROOT / "results/compare")
    parser.add_argument("--dataset", type=Path, default=ROOT / "bench/compare_problems.txt")
    args = parser.parse_args()
    table = render(args.folder, set(read_problems(args.dataset)))
    (args.folder / "table.md").write_text(table)
    print(table, end="")
