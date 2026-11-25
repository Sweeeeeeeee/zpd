"""Give exact certificates for recoverable AR implications in earlier proof context."""

import argparse
import json
import re
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations
from math import lcm
from pathlib import Path

from sympy import Matrix, ZZ
from sympy.matrices.normalforms import smith_normal_decomp

from bench.latvia.ar_audit import POINT, audit_proof, equation, implication
from bench.latvia.ar_context import supplement
from bench.latvia.paired_ar import records
from bench.latvia.proof_catalog import parse_proof
from bench.latvia.scan import write_json
from bench.latvia.scan_plan import ROOT, sha256

COLLINEAR = re.compile(rf"{POINT}(?:, {POINT}){{2,}} are collinear")
CYCLIC = re.compile(rf"(?:{POINT}){{4}} are cyclic")
STUDY = ROOT / "results/latvia-domains/paired-ar"


def geometry_equations(kind, text):
    """Expand two incidences that imply equations of line directions modulo pi."""
    if kind != "Angle":
        return
    points = re.findall(POINT, text)
    if len(points) != len(set(points)):
        return
    if COLLINEAR.fullmatch(text):
        lines = ["".join(pair) for pair in combinations(points, 2)]
        for first, second in combinations(lines, 2):
            yield f"{first} ∥ {second}", "collinearity"
    elif CYCLIC.fullmatch(text):
        for a, b in combinations(points, 2):
            u, v = [p for p in points if p not in (a, b)]
            yield f"∠({u}{a},{u}{b}) = ∠({v}{a},{v}{b})", "inscribed_angle"


def term(reference, predicate, spelling, rule="printed_equation"):
    return {"reference": reference, "predicate": predicate, "equation": spelling, "rule": rule}


def direct_term(kind, reference, text):
    try:
        equation(kind, text)
    except ValueError:
        return None
    return term(reference, text, text)


def distinct(terms):
    by_text = {}
    for item in terms:
        by_text.setdefault(item["equation"], item)
    return list(by_text.values())


def check_implication(kind, terms, goal):
    return implication(kind, [item["equation"] for item in terms], goal)


def minimal_support(kind, terms, goal):
    """Keep an inclusion-minimal subset, preferring cited and directly printed equations."""
    for item in reversed(terms):
        trial = [other for other in terms if other != item]
        if check_implication(kind, trial, goal) == "follows":
            terms = trial
    return terms


def angle_weights(columns, target):
    # Smith decomposition gives invertible integer S,T satisfying D = S*A*T.
    # Solve D*y = S*b over the integers, then take x = T*y.
    diagonal, left, right = smith_normal_decomp(columns, domain=ZZ)
    transformed = left * target
    coordinates = [0] * columns.cols
    for i, value in enumerate(transformed):
        pivot = diagonal[i, i] if i < columns.cols else 0
        if pivot:
            coordinates[i], remainder = divmod(value, pivot)
            if remainder:
                raise ValueError("The implication requires dividing a line-angle congruence")
        elif value:
            raise ValueError("The support cannot generate the line-angle conclusion")
    return list(right * Matrix(coordinates))


def check_witness(kind, goal, witnesses, period):
    """Verify the serialized witness by exact coefficient addition."""
    result = defaultdict(Fraction)
    constant = Fraction()
    for witness in witnesses:
        weight = Fraction(witness["coefficient"])
        if not weight or (kind == "Angle" and weight.denominator != 1):
            raise ValueError("Invalid implication coefficient")
        coeff, rhs = equation(kind, witness["equation"])
        for name, value in coeff.items():
            result[name] += weight * value
        constant += weight * rhs
    expected, rhs = equation(kind, goal)
    valid_period = (isinstance(period, int) and constant - rhs == period if kind == "Angle"
                    else period is None and constant == rhs)
    if not valid_period or any(result[name] != expected[name] for name in result.keys() | expected.keys()):
        raise ValueError("The certificate does not give the required equation")


def witness(kind, terms, goal):
    equations = [equation(kind, text) for text in [*(t["equation"] for t in terms), goal]]
    variables = sorted({name for coeff, _ in equations for name in coeff})
    rows = [[coeff[name] for name in variables] for coeff, _ in equations]
    period = None
    if kind == "Angle":
        denominator = lcm(*(rhs.denominator for _, rhs in equations))
        for row, (_, rhs) in zip(rows, equations, strict=True):
            row.append(int(-rhs * denominator))
        full_turn = [0] * len(variables) + [denominator]
        *weights, period = angle_weights(Matrix([*rows[:-1], full_turn]).T, Matrix(rows[-1]))
        period = int(period)
    else:
        columns = Matrix(len(variables), len(terms), lambda i, j: rows[j][i])
        weights, free = columns.gauss_jordan_solve(Matrix(rows[-1]))
        weights = list(weights.subs(dict.fromkeys(free, 0)))
    support = [{**item, "coefficient": str(weight)} for item, weight in zip(terms, weights, strict=True)
               if weight]
    check_witness(kind, goal, support, period)
    return {"terms": support, "period_coefficient": period}


def dependencies(steps, numbers, certificates):
    """Collect earlier AR claims without a local derivation and numerical premises."""
    pending = list(numbers)
    seen, unresolved, numerical = set(), set(), set()
    while pending:
        ref = pending.pop()
        if ref in seen:
            continue
        seen.add(ref)
        if ref.startswith("N"):
            numerical.add(ref)
        if ref not in steps:
            continue
        step = steps[ref]
        if ref in certificates:
            pending.extend(t["reference"] for t in certificates[ref]["terms"])
        else:
            if step["audit"] and needs_context(step["audit"]):
                unresolved.add(int(ref))
            pending.extend(step["refs"])
    return {"earlier_unreconstructed_ar_steps": sorted(unresolved),
            "earlier_numerical_premise_ids": sorted(numerical, key=lambda k: int(k[1:]))}


def needs_context(audit):
    return audit["outcome"] == "needs_context" and not audit.get("additional_construction_equations")


def analyze_proof(row, audited, construction):
    expected = audit_proof(row)
    for step in expected:
        additions = supplement(step, construction)
        if additions:
            step["additional_construction_equations"] = additions
    if audited != expected:
        raise ValueError(f"Historical AR audit differs from the transcript for {row['name']}")
    proof = parse_proof(row, audited)
    printed = dict(proof["initial"])
    available = [(key, text) for key, text in proof["initial"] if key.startswith("C")]
    certificates = {}
    cases = []
    for number, step in proof["steps"].items():
        audit = step["audit"]
        if audit and audit["premises"] != [printed[ref] for ref in step["refs"]]:
            raise ValueError(f"AR appendix and main citations disagree at {row['name']} step {number}")
        if audit and needs_context(audit):
            kind, goal = audit["kind"], audit["goal"]
            cited = [term(ref, printed[ref], printed[ref]) for ref in step["refs"]]
            explicit = [item for ref, text in available if (item := direct_term(kind, ref, text))]
            direct_construction = [term("construction", item["construction_fact"], item["equation"],
                                        "construction_equation")
                                   for item in construction if item["kind"] == kind]
            geometric = [term(ref, text, spelling, rule) for ref, text in available
                         for spelling, rule in geometry_equations(kind, text)]
            direct = distinct(cited + explicit + direct_construction)
            with_geometry = distinct(direct + geometric)
            status = "needs_context"
            certificate = None
            if check_implication(kind, direct, goal) == "follows":
                status, candidates = "earlier_equations", direct
            elif check_implication(kind, with_geometry, goal) == "follows":
                status, candidates = "elementary_geometry", with_geometry
            if status != "needs_context":
                certificate = witness(kind, minimal_support(kind, candidates, goal), goal)
                certificate.update(dependencies(proof["steps"], [t["reference"] for t in certificate["terms"]],
                                                certificates))
                certificates[number] = certificate
            cases.append({"step": int(number), "kind": kind, "goal": goal, "cited_ids": step["refs"],
                          "outcome": status, "certificate": certificate})
        printed[number] = step["conclusion"]
        available.append((number, step["conclusion"]))
    return cases


def analyze(folder=STUDY):
    baseline = folder.parent / "full-deduction.jsonl"
    audit_path = folder / "ar-steps.jsonl"
    construction_path = folder / "construction-equations.json"
    selection = json.loads((folder / "selection.json").read_text())
    if sha256(baseline) != selection["baseline_sha256"]:
        raise ValueError("The original scan differs from the AR audit selection")
    wins = {name: row for name, row in records(baseline, "full-deduction").items() if row["solved"]}
    audit_rows = [json.loads(line) for line in audit_path.read_text().splitlines()]
    audit = {row["name"]: row["steps"] for row in audit_rows}
    construction = json.loads(construction_path.read_text())
    if sorted(wins) != selection["names"] or wins.keys() != audit.keys() or wins.keys() != construction.keys():
        raise ValueError("The proof and AR audit cohorts differ")
    if len(audit) != len(audit_rows):
        raise ValueError("Duplicate problem in the AR audit")
    cases = [{"name": name, **case} for name in sorted(wins)
             for case in analyze_proof(wins[name], audit[name], construction[name])]
    counts = {kind: dict(sorted(Counter(r["outcome"] for r in cases if r["kind"] == kind).items()))
              for kind in ("Angle", "Ratio")}
    return {"inputs_sha256": {path.name: sha256(path) for path in (baseline, audit_path, construction_path)},
            "steps": len(cases), "outcomes": counts, "cases": cases}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--check", action="store_true", help="compare with the saved report")
    args = parser.parse_args()
    report = analyze()
    if args.check:
        if json.loads(args.output.read_text()) != report:
            raise SystemExit("Saved contextual AR report differs from the reproduced report")
    else:
        write_json(args.output, report)
    print(f"{report['steps']} contextual AR steps: {report['outcomes']}")


if __name__ == "__main__":
    main()
