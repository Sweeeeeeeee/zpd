"""Check the equations actually cited in each printed algebraic-reasoning step."""

import argparse
from collections import Counter
from fractions import Fraction as F
from math import lcm
import re
import unicodedata
from pathlib import Path
import sympy as sp
from sympy.matrices.normalforms import hermite_normal_form

from bench.latvia.context_followup import angle_weights
from bench.latvia.python_midpoint_control import DOMAIN, REPO, digest, read, write, ARCHIVE

OUTPUT = DOMAIN / "printed-ar-audit"
SEG = r"(?:[A-Z][0-9]*){2}"
LABEL = re.compile(r"^([0-9]+)\. \| (.*?) =\(AR Deduction\)> (.+) \[(\d+)\]$")
PREMISE = re.compile(r"(?:^|, )(.+?) \[([CN]?\d+)\](?=, |$)")


def segment(s):
    names = re.findall(r"[A-Z][0-9]*", s)
    if len(names) != 2 or names[0] == names[1]:
        raise ValueError(s)
    return tuple(sorted(names))


def equation(spelling):
    s = unicodedata.normalize("NFKC", spelling)
    coeff = Counter()

    def add(names, weights):
        for name, weight in zip(names, weights, strict=True):
            coeff[segment(name)] += F(weight)

    def finish(kind):
        return kind, {k: v for k, v in coeff.items() if v}

    if m := re.fullmatch(rf"({SEG}) ([∥⟂]) ({SEG})", s):
        a, op, b = m.groups()
        add([a, b], [-1, 1])
        if op == "⟂":
            coeff[("!", "pi")] = -F(1, 2)
        return finish("angle")
    if m := re.fullmatch(rf"∠\(({SEG}),({SEG})\) = ∠\(({SEG}),({SEG})\)", s):
        add(m.groups(), [-1, 1, 1, -1])
        return finish("angle")
    if m := re.fullmatch(rf"∠\(({SEG}),({SEG})\) = (-?\d*)pi(?:/(\d+))?", s):
        a, b, num, den = m.groups()
        add([a, b], [-1, 1])
        coeff[("!", "pi")] = -F(int(num or 1), int(den or 1))
        return finish("angle")
    if m := re.fullmatch(rf"({SEG}) = ({SEG})", s):
        add(m.groups(), [1, -1])
        return finish("ratio")
    if m := re.fullmatch(rf"({SEG}):({SEG}) = ({SEG}):({SEG})", s):
        add(m.groups(), [1, -1, -1, 1])
        return finish("ratio")
    if m := re.fullmatch(rf"({SEG}):({SEG}) = (\d+)/(\d+)", s):
        a, b, num, den = m.groups()
        add([a, b], [1, -1])
        for sign, n in ((-1, num), (1, den)):
            for prime, power in sp.factorint(int(n)).items():
                coeff[("!", str(prime))] += sign * power
        return finish("ratio")
    raise ValueError(f"Unsupported printed equation {spelling}")


def entail(goal, premises):
    kind, target = equation(goal)
    relevant = []
    for i, p in enumerate(premises):
        decoded, row = equation(p)
        if decoded == kind:
            relevant.append((str(i), row))
    if kind == "angle":
        relevant.append(("whole_pi", {("!", "pi"): F(1)}))
    keys = sorted(set(target).union(*(set(r) for _, r in relevant)))
    if not keys:
        return "certified", {}
    denom = lcm(
        *(v.denominator for _, r in relevant for v in r.values()), *(v.denominator for v in target.values())
    )
    mat = sp.Matrix(len(keys), len(relevant), lambda i, j: denom * relevant[j][1].get(keys[i], 0))
    right = sp.Matrix([denom * target.get(k, 0) for k in keys])
    if not mat.cols:
        return "outside_span", None
    try:
        solution, params = mat.gauss_jordan_solve(right)
    except ValueError:
        return "outside_span", None
    solution = solution.subs({p: 0 for p in params})
    if mat * solution != right:
        raise ValueError("Invalid arithmetic witness")
    status = "certified"
    if kind == "angle" and any(x.q != 1 for x in solution):
        # Line directions live modulo pi. Dividing a congruence can introduce a branch.
        before = hermite_normal_form(mat.applyfunc(int))
        after = hermite_normal_form(mat.row_join(right).applyfunc(int))
        if before != after:
            return "requires_angle_branch", None
        solution = sp.Matrix(angle_weights(mat.applyfunc(int), right.applyfunc(int)))
        if mat * solution != right or any(x.q != 1 for x in solution):
            raise ValueError("Invalid integer line-angle witness")
        status = "certified_by_integer_lattice"
    return status, {name: str(w) for (name, _), w in zip(relevant, solution, strict=True) if w}


def audit(proof):
    if "# Proof:" not in proof:
        if "AR Deduction" in proof:
            raise ValueError("Unknown AR transcript format")
        return []
    body = proof.split("# Proof:", 1)[1].split("# Appendix", 1)[0]
    rows = []
    for line in body.splitlines():
        if "=(AR Deduction)>" not in line:
            continue
        m = LABEL.fullmatch(line.strip())
        if not m:
            raise ValueError(line)
        step, lhs, target, number = m.groups()
        matches = list(PREMISE.finditer(lhs))
        if lhs and (
            not matches
            or matches[-1].end() != len(lhs)
            or matches[0].start() != 0
            or any(a.end() != b.start() for a, b in zip(matches, matches[1:]))
        ):
            raise ValueError(f"Incomplete premise parse: {lhs}")
        printed = [v.group(1) for v in matches]
        try:
            status, weights = entail(target, printed)
        except ValueError as e:
            if not str(e).startswith("Unsupported printed equation "):
                raise
            status, weights = "unsupported_notation", None
        rows.append(
            dict(
                step=int(step),
                label=number,
                goal=target,
                premises=printed,
                premise_labels=[v.group(2) for v in matches],
                status=status,
                weights=weights,
            )
        )
    return rows


def native_records():
    transfer = read(DOMAIN / "python-construction-transfer/plan.json")["cases"]
    for row in read(DOMAIN / "yuclid-followup/summary.json")["rows"]:
        name = row["name"]
        if name in transfer:
            path = DOMAIN / transfer[name]["native_record"]
            record = read(path)
            result = (
                next(x for x in record["cells"].values() if x["solved"])
                if "cells" in record
                else record["result"]
            )
        elif row["outcome"] == "proved":
            path = DOMAIN / "yuclid-followup/records" / (name + ".json")
            result = read(path)["result"]
        else:
            continue
        yield name, path, result["proof"]


def run_name(path, row):
    group = "retries-" + row["config"] if path.stem == "retries" else path.stem
    return group + "/" + row["name"]


def measures(out, group, entries):
    cases = []
    for name, path, proof in entries:
        rows = audit(proof)
        cases.append(dict(name=name, source=str(path.relative_to(REPO)), steps=rows))
    counts = Counter(r["status"] for c in cases for r in c["steps"])
    status = dict(
        records=len(cases),
        records_with_ar=sum(bool(c["steps"]) for c in cases),
        records_with_unverified_steps=sum(
            any(not r["status"].startswith("certified") for r in c["steps"]) for c in cases
        ),
        steps=dict(sorted(counts.items())),
    )
    write(
        out / (group + ".json"),
        dict(
            summary=status,
            cases=cases,
            source_files={str(x.relative_to(REPO)): digest(x) for x in {REPO / c["source"] for c in cases}},
        ),
    )
    print(group, status, flush=True)
    return status


def main():
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if (
        entail("AM = AD", ["AD:AK = BC:CK"])[0] != "outside_span"
        or entail("AB ∥ CD", ["AB ⟂ EF", "CD ⟂ EF"])[0] != "certified"
        or entail("AB ∥ CD", ["∠(AB,CD) = ∠(CD,AB)"])[0] != "requires_angle_branch"
    ):
        raise ValueError("Failed known positive or negative controls")
    historical = []
    for p in sorted(ARCHIVE.glob("*.jsonl")):
        for line in p.read_text().splitlines():
            r = json.loads(line)
            if r.get("solved") and r.get("proof"):
                historical.append((run_name(p, r), p, r["proof"]))
    native = measures(args.output, "native", native_records())
    old = measures(args.output, "historical", historical)
    sas = DOMAIN / "sas-ratio-matching/reconstructed-trace-0.json"
    trapezoid = DOMAIN / "trapezoid-trace/reconstructed-0.json"
    targeted = measures(
        args.output,
        "reconstructed",
        [("SAS", sas, read(sas)["reconstructed_proof"]), ("trapezoid", trapezoid, read(trapezoid)["proof"])],
    )
    write(args.output / "summary.json", dict(native=native, historical=old, reconstructed=targeted))


if __name__ == "__main__":
    main()
