"""Find checkable proofs as linear combinations of bilinear geometric identities."""

import argparse
from fractions import Fraction as F
from itertools import combinations
import logging
from pathlib import Path
import sympy as sp
from newclid.jgex.formulation import JGEXFormulation
from newclid.jgex.problem_builder import JGEXProblemBuilder
from bench.latvia.python_midpoint_control import ARCHIVE, DOMAIN, REPO, digest, read, sha, write
from bench.latvia.translation_status import problem_line

OUTPUT = DOMAIN / "bilinear-certificates"
PENTAGON = "latvia/national/1984-85_35/extra/grade08-09/p4"


def plus(left, right, multiplier=F(1)):
    out = left.copy()
    for key, value in right.items():
        total = out.get(key, F(0)) + multiplier * value
        if total:
            out[key] = total
        else:
            out.pop(key, None)
    return out


def scaled(vector, coefficient):
    return {i: coefficient * v for i, v in vector.items() if coefficient * v}


def product(u, v, kind):
    result = {}
    for i, ci in u.items():
        for j, cj in v.items():
            if kind == "area" and i == j:
                continue
            key = (kind, min(i, j), max(i, j))
            sign = -1 if kind == "area" and j < i else 1
            result = plus(result, {key: ci * cj * sign})
    return result


class Span:
    def __init__(self, constraints):
        self.basis = {}
        for name, vec in constraints.items():
            residual, weights = self.reduce(vec, {name: F(1)})
            if residual:
                key = min(residual)
                factor = 1 / residual[key]
                self.basis[key] = scaled(residual, factor), scaled(weights, factor)

    def reduce(self, vec, weights):
        residual = vec.copy()
        for key in sorted(self.basis):
            coefficient = residual.get(key)
            if coefficient:
                row, reasons = self.basis[key]
                residual = plus(residual, row, -coefficient)
                weights = plus(weights, reasons, -coefficient)
        return residual, weights

    def certificate(self, target):
        residual, negative = self.reduce(target, {})
        return None if residual else scaled(negative, -1)


def build(form):
    plain = JGEXFormulation(name="setup", setup_clauses=form.setup_clauses, goals=())
    samples = []
    for seed in range(64):
        try:
            setup = (
                JGEXProblemBuilder(rng=seed)
                .with_problem(plain)
                .build(max_attempts_to_satisfy_goals_numerically=1)
            )
        except ValueError:
            continue
        coords = {p.name: complex(p.num.x, p.num.y) for p in setup.points}
        if min(abs(x - y) for x, y in combinations(coords.values(), 2)) <= 1.0e-6:
            continue
        samples.append((seed, coords, sorted(p.string for p in setup.assumptions)))
        if len(samples) == 2:
            break
    if len(samples) != 2 or samples[0][2] != samples[1][2]:
        raise ValueError("A second nondegenerate setup must reproduce the primitive hypotheses")
    return samples


def affine(form, samples):
    positions = {}
    used = []
    for clause in form.setup_clauses:
        for p in clause.points:
            positions[str(p)] = {str(p): F(1)}
        for construction in clause.constructions:
            op, *points = construction.string.split()
            if op not in {"midpoint", "mirror", "shift", "parallelogram", "trisegment"}:
                continue
            if op == "trisegment":
                x, y, a, b = points
                assignments = [(x, [(a, F(2, 3)), (b, F(1, 3))]), (y, [(a, F(1, 3)), (b, F(2, 3))])]
            else:
                x, *inputs = points
                coefficients = {
                    "midpoint": (F(1, 2), F(1, 2)),
                    "mirror": (-1, 2),
                    "shift": (1, 1, -1),
                    "parallelogram": (1, -1, 1),
                }[op]
                assignments = [(x, list(zip(inputs, coefficients, strict=True)))]
            for x, terms in assignments:
                v = {}
                for point, weight in terms:
                    v = plus(v, positions[point], F(weight))
                if sum(v.values()) != 1:
                    raise ValueError(construction.string)
                for _, coords, _ in samples:
                    if abs(coords[x] - sum(float(w) * coords[i] for i, w in v.items())) > 1.0e-6:
                        raise ValueError(f"Affine definition disagrees with setup: {construction}")
                positions[x] = v
            used.append(construction.string)
    return positions, used


def equations(line, positions):
    op, *args = line.split()

    def diff(a, b):
        return plus(positions[a], positions[b], -1)

    def area(a, b, c, d):
        return product(diff(a, b), diff(c, d), "area")

    def square(a, b):
        return product(diff(a, b), diff(a, b), "dot")

    if op == "coll":
        return [area(args[0], args[1], args[0], p) for p in args[2:]]
    if op == "para":
        return [area(*args)]
    if op == "perp":
        a, b, c, d = args
        return [product(diff(a, b), diff(c, d), "dot")]
    if op in {"cong", "rconst"}:
        a, b, c, d = args[:4]
        k = F(args[4]) if op == "rconst" else F(1)
        if k <= 0:
            raise ValueError(line)
        return [plus(square(a, b), square(c, d), -k * k)]
    if op == "midp":
        m, a, b = args
        return [area(m, a, m, b), plus(square(m, a), square(m, b), -1)]
    return None


def cartesian(line, xy):
    op, *args = line.split()

    def diff(a, b):
        return xy[a] - xy[b]

    def det(x, y):
        return x[0] * y[1] - x[1] * y[0]

    def square(a, b):
        w = diff(a, b)
        return w.dot(w)

    if op == "coll":
        return [det(diff(args[1], args[0]), diff(p, args[0])) for p in args[2:]]
    if op == "midp":
        m, a, b = args
        return [det(diff(a, m), diff(b, m)), square(m, a) - square(m, b)]
    a, b, c, d = args[:4]
    if op == "para":
        return [det(diff(b, a), diff(d, c))]
    if op == "perp":
        return [diff(a, b).dot(diff(c, d))]
    return [square(a, b) - (sp.Rational(args[4]) ** 2 if op == "rconst" else 1) * square(c, d)]


def measure(name, text):
    form = JGEXFormulation.from_text(text)
    samples = build(form)
    pos, affine_used = affine(form, samples)
    # Independent affine generators receive separate exact Cartesian indeterminates.
    base = sorted({n for p in pos.values() for n in p})
    symbols = {p: sp.Matrix(sp.symbols(f"x{i} y{i}")) for i, p in enumerate(base)}
    xy = {p: sum((F(w) * symbols[i] for i, w in values.items()), sp.zeros(2, 1)) for p, values in pos.items()}
    constraints = {}
    sources = {}
    for line in samples[0][2]:
        components = equations(line, pos)
        if components is None:
            continue
        for i, value in enumerate(components):
            key = f"{line} [{i}]"
            constraints[key] = value
            sources[key] = (line, i)
    area = {k: v for k, v in constraints.items() if all(kind == "area" for kind, _, _ in v)}
    spans = {"area": Span(area), "area_and_metric": Span(constraints)}
    goals = {}
    for g in form.goals:
        target = g.string
        components = equations(target, pos)
        result = {}
        if components is not None:
            for method, span in spans.items():
                certificates = []
                for i, component in enumerate(components):
                    weights = span.certificate(component)
                    if weights is None:
                        certificates.append(None)
                        continue
                    residual = cartesian(target, xy)[i]
                    for key, w in weights.items():
                        premise, j = sources[key]
                        residual -= sp.Rational(w) * cartesian(premise, xy)[j]
                    if sp.expand(residual) != 0:
                        raise ValueError(f"Independent Cartesian verifier rejected {name} {target} {weights}")
                    certificates.append({k: str(v) for k, v in sorted(weights.items())})
                result[method] = certificates
        goals[target] = result
    first, second = sorted(pos)[:2]
    delta = plus(pos[first], pos[second], -1)
    negative = spans["area_and_metric"].certificate(product(delta, delta, "dot"))
    if negative is not None:
        raise ValueError("Premises would force distinct points to coincide")
    complete = {
        method: all(method in row and all(w is not None for w in row[method]) for row in goals.values())
        for method in spans
    }
    ablations = {}
    if name == PENTAGON:
        (target,) = goals
        (polynomial,) = equations(target, pos)
        weights = spans["area"].certificate(polynomial)
        if weights is None:
            raise ValueError("Expected pentagon area diagnostic")
        for k in weights:
            ablations[k] = Span({n: v for n, v in area.items() if n != k}).certificate(polynomial) is not None
    return dict(
        name=name,
        text_sha256=sha(text.encode()),
        check_seeds=[s[0] for s in samples],
        affine_definitions=affine_used,
        primitive_assumptions=samples[0][2],
        goals=goals,
        complete=complete,
        negative_control=dict(points=[first, second], derived=False),
        single_row_ablation=ablations,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    logging.disable(logging.WARNING)
    manifest = read(ARCHIVE / "original-inputs.json")
    rows = []
    for name, expected in sorted(manifest["problems"].items()):
        path = REPO / "problems/latvia/geometry_translated" / (name.removeprefix("latvia/") + ".txt")
        text = problem_line(path)
        if not text or sha(text.encode()) != expected:
            raise ValueError(name)
        row = measure(name, text)
        write(args.output / "records" / (name + ".json"), row)
        print(name, row["complete"], flush=True)
        rows.append(row)
    if len(rows) != 65:
        raise ValueError("Unexpected cohort")
    summary = {k: [r["name"] for r in rows if r["complete"][k]] for k in ("area", "area_and_metric")}
    summary.update(
        frozen_manifest_sha256=digest(ARCHIVE / "original-inputs.json"),
        code_sha256=digest(Path(__file__)),
        protocol_sha256=digest(OUTPUT / "protocol.md"),
        records={r["name"]: digest(args.output / "records" / (r["name"] + ".json")) for r in rows},
    )
    write(args.output / "summary.json", summary)


if __name__ == "__main__":
    main()
