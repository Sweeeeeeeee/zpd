"""Search original construction facts and preceding transcript facts for missing AR premises."""

import argparse
from collections import Counter
from functools import lru_cache
from itertools import combinations
import json
import re

from bench.latvia.context_followup import geometry_equations
from bench.latvia.context_geometry import (
    CIRCUMCENTER,
    MIDPOINT,
    angle_equations,
    construction_facts,
    names_of_segment,
)
from bench.latvia.printed_ar_audit import OUTPUT, entail, equation, run_name
from bench.latvia.python_midpoint_control import ARCHIVE, REPO, digest, read, sha, write
from bench.latvia.translation_status import problem_line

STEP = re.compile(r"^\d+\. \| .*? =\((.*?)\)> (.+) \[(\d+)\]$")
TRI = re.compile(r"▲([^ ]+) ([≅≡]) ▲([^ ]+)")
POINT = re.compile(r"[A-Z][₀₁₂₃₄₅₆₇₈₉]*")


def add_if_known(pool, spelling, origin):
    try:
        kind, _ = equation(spelling)
    except ValueError:
        return
    pool.setdefault(kind, {}).setdefault(spelling, origin)


def expand(pool, spelling, origin):
    add_if_known(pool, spelling, origin)
    for eq, rule in geometry_equations("Angle", spelling):
        add_if_known(pool, eq, f"{origin} ({rule})")
    if m := MIDPOINT.fullmatch(spelling):
        center, a, b = m.groups()
        ac, bc, ab = (names_of_segment(*pair) for pair in ((a, center), (b, center), (a, b)))
        for eq in (f"{ac} = {bc}", f"{ac}:{ab} = 1/2", f"{bc}:{ab} = 1/2", f"{ac} ∥ {ab}", f"{bc} ∥ {ab}"):
            add_if_known(pool, eq, origin + " (midpoint)")
    if m := CIRCUMCENTER.fullmatch(spelling):
        o, *points = m.groups()
        for a, b in combinations(points, 2):
            add_if_known(pool, f"{o}{a} = {o}{b}", origin + " (radii)")
    if m := TRI.fullmatch(spelling):
        left, right = (POINT.findall(m[i]) for i in (1, 3))
        if len(left) != 3 or len(right) != 3:
            raise ValueError(spelling)
        pairs = [
            (names_of_segment(left[i], left[j]), names_of_segment(right[i], right[j]))
            for i, j in combinations(range(3), 2)
        ]
        for (a, b), (c, d) in combinations(pairs, 2):
            add_if_known(pool, f"{a}:{c} = {b}:{d}", origin + " (corresponding sides)")
        if m[2] == "≡":
            for a, b in pairs:
                add_if_known(pool, f"{a} = {b}", origin + " (congruent sides)")


@lru_cache(maxsize=64)
def initial(text):
    raw = construction_facts(text)
    pool = {}
    for label, r in raw.items():
        expand(pool, r["predicate"], f"{label} {r['primitive']}")
    # These existing rules expand midpoint, shared-circle and isosceles facts
    # into exact geometric consequences. Their cited inputs stay in the record.
    for term in angle_equations([(k, v["predicate"]) for k, v in raw.items()]):
        add_if_known(pool, term["equation"], f"{term['reference']} ({term['rule']})")
    return pool, raw


def result_for(text, proof, checks):
    cached, source = initial(text)
    pool = {k: dict(v) for k, v in cached.items()}
    decisions = []
    by_step = {r["step"]: r for r in checks}
    body = proof.split("# Proof:", 1)[1].split("# Appendix", 1)[0]
    for line in body.splitlines():
        match = STEP.fullmatch(line.strip())
        if not match:
            continue
        rule, spelling, step = match.groups()
        step = int(step)
        if step in by_step:
            r = by_step[step]
            if r["goal"] != spelling or rule != "AR Deduction":
                raise ValueError("Algebra labels differ")
            if not r["status"].startswith("certified"):
                kind, _ = equation(spelling)
                candidates = dict.fromkeys(r["premises"], "cited")
                candidates.update({s: o for s, o in pool.get(kind, {}).items() if s not in candidates})
                status, weights = entail(spelling, list(candidates))
                support = None
                if weights is not None:
                    names = list(candidates)
                    support = [
                        dict(equation=names[int(i)], origin=candidates[names[int(i)]], weight=w)
                        for i, w in weights.items()
                        if i != "whole_pi"
                    ]
                decisions.append(
                    dict(
                        step=step,
                        goal=spelling,
                        status=status,
                        support=support,
                        period=weights.get("whole_pi") if weights else None,
                        prior=r["status"],
                    )
                )
        expand(pool, spelling, f"step {step}")
    return dict(steps=decisions, source=source)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    historical = read(OUTPUT / "historical.json")
    lookup = {c["name"]: c["steps"] for c in historical["cases"]}
    cache = {}
    rows = []
    for path in sorted(ARCHIVE.glob("*.jsonl")):
        for r in map(json.loads, path.read_text().splitlines()):
            if not r["solved"]:
                continue
            name = r["name"]
            text = problem_line(
                REPO / "problems/latvia/geometry_translated" / (name.removeprefix("latvia/") + ".txt")
            )
            additions = [c for offer in r["aux"] for c in offer["clauses"]]
            if additions:
                a, b = text.split("?")
                text = a.strip() + "; " + "; ".join(additions) + " ? " + b.strip()
            key = (sha(text.encode()), sha(r["proof"].encode()))
            tag = run_name(path, r)
            if key not in cache:
                data = result_for(text, r["proof"], lookup[tag])
                cache[key] = data
                print(name, len(data["steps"]), flush=True)
            rows.append(dict(name=tag, formalization_sha256=key[0], proof_sha256=key[1]))
    counter = Counter(
        step["status"]
        for r in rows
        for step in cache[(r["formalization_sha256"], r["proof_sha256"])]["steps"]
    )
    write(
        OUTPUT / "context.json",
        dict(
            check_sha256=digest(OUTPUT / "historical.json"),
            rows=rows,
            distinct_inputs=[
                dict(formalization_sha256=k[0], proof_sha256=k[1], **v) for k, v in sorted(cache.items())
            ],
            counts=dict(counter),
        ),
    )
    print(counter)


if __name__ == "__main__":
    main()
