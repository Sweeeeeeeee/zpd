"""Rebuild historical goal derivations using acyclic rule steps and checked algebra."""

import argparse
from collections import Counter
from pathlib import Path

from bench.latvia.context_geometry import angle_equations
from bench.latvia.printed_ar_audit import entail, equation
from bench.latvia.printed_ar_context import add_if_known, expand
from bench.latvia.python_midpoint_control import DOMAIN, digest, read, write

BASE = DOMAIN / "historical-trace-cycles"
OUTPUT = DOMAIN / "historical-trace-restoration"


def initial_pool(assumptions):
    pool = {}
    source = [(f"source {i}", fact) for i, fact in enumerate(assumptions)]
    for label, fact in source:
        expand(pool, fact, label)
    for term in angle_equations(source):
        add_if_known(pool, term["equation"], f"{term['reference']} ({term['rule']})")
    return pool


def restore(graph):
    known = set(graph["assumptions"])
    pool = initial_pool(graph["assumptions"])
    nodes = graph["nodes"]
    pending = {fact: node for fact, node in nodes.items() if fact not in known}
    chain = []
    while pending:
        beginning = len(pending)
        for fact, node in list(pending.items()):
            if not node["numerical"]:
                continue
            origin = node["why"]
            step = dict(fact=fact, expression=node["expression"], original_kind=origin)
            if origin == "AR Deduction":
                try:
                    kind, _ = equation(fact)
                except ValueError:
                    continue
                candidates = pool.get(kind, {})
                status, weights = entail(fact, list(candidates))
                if not status.startswith("certified") or weights is None:
                    continue
                terms = list(candidates)
                step["algebra"] = [
                    dict(
                        equation=terms[int(k)],
                        origin=candidates[terms[int(k)]],
                        coefficient=value,
                    )
                    for k, value in weights.items()
                    if k != "whole_pi"
                ]
                step["whole_pi"] = weights.get("whole_pi")
            elif origin in {"Numerical Check", "Reflexivity"} and not node["parents"]:
                step["drawing_or_reflexivity"] = origin
            elif origin in {
                "Rule Application",
                "Direct Consequence",
                "Line Merge",
                "Circle Merge",
            }:
                if not node["parents"] or not set(node["parents"]).issubset(known):
                    continue
                step.update(rule=node["rule"], parents=node["parents"])
            else:
                continue
            chain.append(step)
            known.add(fact)
            del pending[fact]
            expand(pool, fact, f"step {len(chain) - 1}")
        if len(pending) == beginning:
            break
    return dict(
        assumptions=graph["assumptions"],
        goals={g: g in known for g in graph["goals"]},
        chain=chain,
        unresolved={
            fact: dict(
                why=n["why"],
                missing_parents=[p for p in n["parents"] if p not in known],
            )
            for fact, n in pending.items()
        },
        cycles=graph["cycles"],
    )


def verify_equations(data):
    """Check every serialized algebra identity by coefficient addition."""
    from collections import defaultdict
    from fractions import Fraction

    checked = set(data["assumptions"])
    pool = initial_pool(data["assumptions"])
    for index, row in enumerate(data["chain"]):
        if row["fact"] in checked:
            raise ValueError("Repeated claimed conclusion")
        if "parents" in row and not set(row["parents"]) <= checked:
            raise ValueError("Forward reference in reconstructed proof")
        if "algebra" in row:
            k, target = equation(row["fact"])
            total = defaultdict(Fraction)
            for term in row["algebra"]:
                kind, vector = equation(term["equation"])
                if pool.get(kind, {}).get(term["equation"]) != term["origin"]:
                    raise ValueError(
                        "A serialized equation does not have its claimed earlier origin"
                    )
                weight = Fraction(term["coefficient"])
                if kind != k or (k == "angle" and weight.denominator != 1):
                    raise ValueError("Invalid witness type")
                for name, coefficient in vector.items():
                    total[name] += weight * coefficient
            if row["whole_pi"] is not None:
                weight = Fraction(row["whole_pi"])
                if k != "angle" or weight.denominator != 1:
                    raise ValueError("Invalid multiple of the angle period")
                total["!", "pi"] += weight
            if target != {v: x for v, x in total.items() if x}:
                raise ValueError(
                    "Serialized reconstruction witness does not give its target"
                )
        checked.add(row["fact"])
        expand(pool, row["fact"], f"step {index}")
    if data["goals"] != {g: g in checked for g in data["goals"]}:
        raise ValueError("Goal membership changed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    counts = Counter()
    cases = {}
    for path in sorted((BASE / "records").rglob("*.json")):
        raw = read(path)
        if raw["result"].get("extraction") != "complete":
            continue
        data = restore(raw["result"])
        verify_equations(data)
        dest = args.output / "records" / path.relative_to(BASE / "records")
        name = raw["inputs"]["name"]
        write(dest, dict(source_sha256=digest(path), **data))
        cases[name] = dict(
            all_goals=all(data["goals"].values()),
            known_goals=sum(data["goals"].values()),
            cycles=len(data["cycles"]),
            unresolved=len(data["unresolved"]),
            record_sha256=digest(dest),
        )
        counts["cases"] += 1
        counts["all_goals"] += cases[name]["all_goals"]
        print(name, cases[name]["all_goals"], len(data["unresolved"]), flush=True)
    write(args.output / "summary.json", dict(counts=dict(counts), cases=cases))


if __name__ == "__main__":
    main()
