"""Validate the source pentagon's signed-area identity and test its omitted midpoint names."""
import argparse
from copy import deepcopy
from dataclasses import asdict
import fcntl
from math import dist
from pathlib import Path

import sympy as sp

from bench.latvia.scan import write_json
from bench.latvia.scan_plan import sha256
from bench.latvia.yuclid_followup import BUDGET, load
from bench.latvia.yuclid_proposers import OUTPUT, plan
from bench.latvia.yuclid_source_drawings import orient
from bench.latvia.yuclid_source_intersections import DEFAULT as INTERSECTIONS, validate
from pipeline.solve import solve

DEFAULT = INTERSECTIONS / "pentagon"
NAME = "latvia/national/1984-85_35/extra/grade08-09/p4"


def certificate():
    vertices = [sp.Matrix(sp.symbols(f"{p}x {p}y")) for p in "abcde"]
    a, b, c, d, e = vertices
    b1, c1, e1 = (a + c) / 2, (b + d) / 2, (d + a) / 2
    p, q, r, s = 2*a-b, -b, 2*d-c, -c

    def det(u, v):
        return u[0]*v[1] - u[1]*v[0]

    residuals = dict(e_pq=det(e-p, q-p), o_b_b1=det(b, b1), o_c_c1=det(c, c1), e_rs=det(e-r, s-r))
    goal = det(e, e1)
    total = sp.expand(goal + residuals["e_pq"]/4 + residuals["o_b_b1"] + residuals["o_c_c1"] + residuals["e_rs"]/4)
    if total != 0 or not all(sp.expand(x) != 0 for x in (*residuals.values(), goal)):
        raise ValueError("Invalid or trivial affine certificate")
    return dict(residuals={key: str(sp.expand(value)) for key, value in residuals.items()},
                goal=str(sp.expand(goal)), weights_including_goal=["1/4", "1", "1", "1/4", "1"], expanded_sum=str(total))


def drawing(text, seed):
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    root = JGEXProblemBuilder(rng=seed).with_problem_from_txt(text).build()
    pts = {str(p.name): [float(p.num.x), float(p.num.y)] for p in root.points}
    vertices = [pts[ch] for ch in "abcde"]
    scale = max(dist(a, b) for a in vertices for b in vertices)
    margin = 1e-8 * scale**2
    turns, interior = [], []
    for index, a in enumerate(vertices):
        b = vertices[(index + 1) % 5]
        turns.extend(orient(a, b, x) for x in vertices if x != a and x != b)
        interior.append(orient(a, b, pts["o"]))
    convex = min(turns) > margin or max(turns) < -margin
    inside = min(turns + interior) > margin or max(turns + interior) < -margin
    return dict(points=pts, checks={"strictly_convex": convex, "O_strictly_inside": inside})


def study(out, check):
    source = load(OUTPUT / "inputs.json")
    if not check:
        environment = plan()
        expected = deepcopy(source)
        expected["runtime"]["cpu_affinity"] = [10]
        if environment != expected:
            raise ValueError("Use the native study's solver, data and packages on CPU 10")
    text = source["cases"][NAME]
    setup, goal = text.split("?")
    # These are the four incidences used in the displayed polynomial certificate.
    required = ("b1 = midpoint b1 a c", "c1 = midpoint c1 b d", "o = on_line o b b1, on_line o c c1",
                "p = mirror p b a", "q = mirror q b o", "r = mirror r c d", "s = mirror s c o",
                "e = on_line e p q, on_line e r s", "e1 = midpoint e1 d a")
    if tuple(part.strip() for part in setup.split(";"))[1:] != required or goal.strip() != "coll e e1 o":
        raise ValueError("The frozen clauses differ from the signed-area derivation")
    left, right = "a1 = midpoint a1 b e", "d1 = midpoint d1 c e"
    texts = {"root": text, **{k: f"{setup.strip()}; {clause} ? {goal.strip()}"
                             for k, clause in (("a1", left), ("d1", right), ("both", left + "; " + right))}}
    rows = {}
    for seed in range(65):
        drawings = {k: drawing(t, seed) for k, t in texts.items()}
        compatible = all(all(d["checks"].values()) for d in drawings.values())
        if seed and not compatible:
            continue
        cfg = deepcopy(source["configurations"]["deduction"])
        cfg["tools"]["ddar"]["options"]["seed"] = seed
        expected = dict(inputs_sha256=sha256(OUTPUT/"inputs.json"), protocol_sha256=sha256(DEFAULT/"protocol.md"),
                        texts=texts, seed=seed, config=cfg, drawings=drawings, budget=asdict(BUDGET))
        path = out / (str(seed) + ".json")
        if not check and not path.exists():
            cells = {k: asdict(solve(t, cfg, BUDGET)) for k, t in texts.items()}
            replays = {k: asdict(solve(texts[k], cfg, BUDGET)) for k, r in cells.items() if r["solved"]}
            write_json(path, dict(inputs=expected, cells=cells, replays=replays))
        rows[str(seed)] = validate(path, expected)
        if seed:
            break
    if len(rows) != 2:
        raise ValueError("No jointly source-compatible positive seed within the screen")
    return dict(certificate=certificate(), records=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=DEFAULT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        summary = study(args.output, args.check)
        target = args.output / "summary.json"
        if args.check:
            if summary != load(target):
                raise ValueError("Unexpected pentagon measurements or certificate")
            print("Verified both drawings, all midpoint subsets and the signed-area certificate")
        else:
            write_json(target, summary)
