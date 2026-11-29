"""Replay winning constructions on a drawing satisfying the contest's position conditions."""
import argparse
import fcntl
import re
from dataclasses import asdict
from math import atan2, dist, hypot, pi
from pathlib import Path
from unicodedata import normalize

from bench.latvia.scan import write_json
from bench.latvia.yuclid_followup import load
from bench.latvia.yuclid_proposers import OUTPUT, BUDGET, augmented, plan, record, summarize
from bench.latvia.scan_plan import sha256
from pipeline.solve import solve

NATIONAL = "latvia/national/2021-22_72/grade11/p2"
DIAMETER = "latvia/tst/2021_bw/p10"
CYCLIC = "latvia/tst/2022_bw/p9"
ORDERED_TRIANGLE = "latvia/national/1992-93_43/extra/grade11/p1"
PERPENDICULAR_DIAGONALS = "latvia/national/1988-89_39/grade08/p3"
TRAPEZOID = "latvia/national/2022-23_73/grade11/p3"
BISECTOR_TANGENCY = "latvia/tst/2023_bw/p12"
TANGENT_TRIANGLE = "latvia/tst/2025_bw/day2/p11"
SELECTED = {NATIONAL: "mid", DIAMETER: "heuristics", CYCLIC: "mid"}


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def difference(a, b):
    return (a[0] - b[0], a[1] - b[1])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def orient(a, b, c):
    return cross(difference(b, a), difference(c, a))


def angle(a, b):
    return abs(atan2(cross(a, b), dot(a, b)))


def inside_segment(a, x, b, tolerance):
    return (min(dist(a, x), dist(x, b)) > tolerance
            and abs(dist(a, x) + dist(x, b) - dist(a, b)) < tolerance)


def checks(name, pts):
    if name in (NATIONAL, CYCLIC, PERPENDICULAR_DIAGONALS, TRAPEZOID):
        vertices = [pts[c] for c in "abcd"]
        turns = [orient(vertices[i-2], vertices[i-1], vertices[i]) for i in range(4)]
        scale = max(dist(a, b) for a in vertices for b in vertices)
        margin = 1e-8 * scale**2
        result = {"ABCD_strictly_convex_in_order": min(turns) > margin or max(turns) < -margin}
        if name == TRAPEZOID:
            a, b, c, d = vertices
            result.update(parallel_bases=abs(cross(difference(b, a), difference(d, c))) < margin,
                          equal_legs=abs(dist(a, d) - dist(b, c)) < 1e-8 * scale)
            for label, left, point, right in (("Y_inside_AD", a, pts["y"], d),
                                              ("X_inside_AC", a, pts["x"], c),
                                              ("X_inside_BD", b, pts["x"], d)):
                result[label] = inside_segment(left, point, right, 1e-8 * scale)
        return result
    if name == TANGENT_TRIANGLE:
        a, b, c, d, h, i, m, o, p, q = (pts[k] for k in "abcdhimopq")
        ab, ac = difference(b, a), difference(c, a)
        oa, ob, oc, om = (difference(x, o) for x in (a, b, c, m))
        tol = 1e-8 * dist(b, o)
        turns = [orient(x, y, i) for x, y in ((o, p), (p, q), (q, o))]
        area_tol = tol * dist(b, o)
        return dict(angle_BAC_is_120=abs(angle(ab, ac) - 2 * pi / 3) < 1e-8,
                    A_on_open_minor_BC=min(angle(ob, oa), angle(oa, oc)) > 1e-8 and
                    abs(angle(ob, oa) + angle(oa, oc) - angle(ob, oc)) < 1e-8,
                    M_bisects_minor_arc=abs(2 * angle(ob, om) - angle(ob, oc)) < 1e-8 and
                    abs(angle(ob, om) - angle(om, oc)) < 1e-8,
                    I_inside_OPQ=min(turns) > area_tol or max(turns) < -area_tol,
                    second_intersection_D=dist(d, m) > tol and abs(dist(d, o) - dist(b, o)) < tol,
                    AD_and_HI_defined=min(dist(a, d), dist(h, i)) > tol)
    if name == BISECTOR_TANGENCY:
        a, b, c, k, l, m, t, u, w = (pts[k] for k in "abcklmtuw")
        scale = max(dist(a, b), dist(a, c), dist(b, c))
        tol = 1e-8 * scale
        ab, ak, ac = (difference(p, a) for p in (b, k, c))
        return dict(nondegenerate_ABC=abs(orient(a, b, c)) > tol * scale,
                    K_inside_BC=inside_segment(b, k, c, tol),
                    A_inside_CW=inside_segment(c, a, w, tol),
                    AK_internal_bisector=abs(angle(ab, ak) - angle(ak, ac)) < 1e-8,
                    L_beyond_K_on_ray_AK=inside_segment(a, k, l, tol),
                    T_on_diameter_circle=abs(dist(t, m) - dist(b, m)) < tol,
                    TU_tangent=abs(dot(difference(u, t), difference(m, t))) < tol * scale,
                    distinct_circle_centers=dist(pts["o1"], m) > tol)
    if name == ORDERED_TRIANGLE:
        a, b, c = (pts[k] for k in "abc")
        ac, ab, bc = dist(a, c), dist(a, b), dist(b, c)
        scale = max(ac, ab, bc)
        tol = 1e-8 * scale
        result = {"AC_gt_AB_gt_BC": ac > ab + tol and ab > bc + tol,
                  "acute_triangle": 2 * scale**2 < ac**2 + ab**2 + bc**2 - tol * scale}
        for letter, endpoint in (("d", b), ("e", c)):
            x = pts[letter]
            result[letter + "_within_side"] = (
                dist(a, x) > tol and dist(x, endpoint) > tol
                and abs(dist(a, x) + dist(x, endpoint) - dist(a, endpoint)) < tol
            )
        return result
    if name != DIAMETER:
        raise ValueError(name)
    m = pts["m"]
    vec = {c: difference(pts[c], m) for c in "xaybcpq"}
    radius = hypot(*vec["x"])
    tests = {"AX_less_than_AY": dist(pts["a"], pts["x"]) + 1e-8 * radius < dist(pts["a"], pts["y"])}
    for point, end in (("b", "x"), ("c", "y")):
        parameter = dot(vec[point], vec[end]) / radius**2
        tests[f"{point}_on_open_segment_m{end}"] = (1e-8 < parameter < 1-1e-8
                                                     and abs(cross(vec[point], vec[end])) < 1e-8 * radius**2)
    for point, start, end in (("p", "a", "y"), ("q", "x", "a")):
        left = angle(vec[start], vec[point])
        right = angle(vec[point], vec[end])
        total = angle(vec[start], vec[end])
        tests[f"{point}_on_open_minor_arc_{start}{end}"] = min(left, right) > 1e-8 and abs(left + right - total) < 1e-8
    return tests


def inspect(name, problem, seed):
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    setup = JGEXProblemBuilder(rng=seed).with_problem_from_txt(problem).build()
    pts = {str(p.name): [float(p.num.x), float(p.num.y)] for p in setup.points}
    return dict(points=pts, checks=checks(name, pts))


def check_printed_points(name, proof, drawing):
    points = {normalize("NFKC", k).lower(): [float(x), float(y)] for k, x, y in
              re.findall(r"^- (\w+)\(([-.\d]+), ([-.\d]+)\)", proof, re.M)}
    if set(points) != set(drawing["points"]) or any(
            dist(points[k], p) > 0.00008 for k, p in drawing["points"].items()):
        raise ValueError(f"Printed and screened points differ for {name}")


def run(out, source=OUTPUT):
    manifest = load(source / "inputs.json")
    if plan() != manifest:
        raise ValueError("Use the same inputs, solver, checkpoint, software and CPU as the primary study")
    primary = summarize(source, manifest)
    if primary != load(source / "summary.json"):
        raise ValueError("The primary summary does not match its records")
    wins = {r["case"]: r["policy"] for r in primary["rows"] if r["outcome"] == "proved at depth 1"}
    if wins != SELECTED or sum(r["outcome"] == "proved at depth 1" for r in primary["rows"]) != len(SELECTED):
        raise ValueError("The selected winning cases changed")
    configs = manifest["configurations"]
    out.mkdir(parents=True, exist_ok=True)
    for name, policy in SELECTED.items():
        dest = out / (name + ".json")
        if dest.exists():
            check_case(dest, name, policy, source)
            continue
        winning = record(source, name, policy)
        row = load(winning)
        problems = dict(root=row["problem"], supplied=augmented(row["problem"], row["result"]))
        attempts = []
        for seed in range(65):
            draws = {k: inspect(name, problem, seed) for k, problem in problems.items()}
            passes = all(all(d["checks"].values()) for d in draws.values())
            attempts.append(dict(seed=seed, checks={k: d["checks"] for k, d in draws.items()}))
            if seed > 0 and passes:
                break
        else:
            raise ValueError(f"No eligible drawing for {name}")
        cells = {}
        for label, config, problem in (("root", "deduction", problems["root"]),
                                       ("automatic", policy, problems["root"]),
                                       ("supplied", "deduction", problems["supplied"])):
            cfg = configs[config]
            cfg["tools"]["ddar"]["options"]["seed"] = seed
            result = asdict(solve(problem, cfg, BUDGET))
            cells[label] = dict(config=config, problem=problem, result=result)
            if label == "automatic" and result["aux"]:
                cells[label]["winning_drawing"] = inspect(name, augmented(problem, result), seed)
            print(name, seed, label, result["failure_reason"] or "proved", flush=True)
        write_json(dest, dict(case=name, policy=policy, original_record_sha256=sha256(winning),
                              seed=seed, screened=attempts, drawings=draws, cells=cells))


def check_case(path, name, policy, source=OUTPUT):
    row = load(path)
    winning = record(source, name, policy)
    original = load(winning)
    root = original["problem"]
    supplied = augmented(root, original["result"])
    seed = row["seed"]
    if ((row["case"], row["policy"], row["original_record_sha256"]) != (name, policy, sha256(winning))
            or not 1 <= seed <= 64 or set(row["cells"]) != {"root", "automatic", "supplied"}):
        raise ValueError(f"Incorrect inputs or cells for {name}")
    attempts = []
    for candidate in range(seed + 1):
        drawings = {k: inspect(name, problem, candidate) for k, problem in (("root", root), ("supplied", supplied))}
        valid = all(all(d["checks"].values()) for d in drawings.values())
        if candidate > 0 and valid != (candidate == seed):
            raise ValueError(f"Incorrect first eligible seed for {name}")
        attempts.append(dict(seed=candidate, checks={k: d["checks"] for k, d in drawings.items()}))
    if attempts != row["screened"] or drawings != row["drawings"]:
        raise ValueError(f"Source-position screen differs from the archived drawings for {name}")
    cells = row["cells"]
    auto = cells["automatic"]["result"]
    replay = cells["supplied"]["result"]
    if (auto["aux"] == original["result"]["aux"] and replay["solved"] and auto["solved"]
            and auto["proof"] != replay["proof"]):
        raise ValueError(f"The replay of the same automatic construction has a different transcript for {name}")
    for label, problem, config in (("root", root, "deduction"), ("automatic", root, policy),
                                   ("supplied", supplied, "deduction")):
        cell = cells[label]
        result = cell["result"]
        if ((cell["problem"], cell["config"]) != (problem, config)
                or result["solved"] != bool(result["proof"])
                or result["solved"] == bool(result["failure_reason"])):
            raise ValueError(f"Inconsistent {label} cell for {name}")
        if result["solved"]:
            drawing = drawings[label] if label != "automatic" else inspect(name, augmented(root, result), seed)
            if label == "automatic" and cell.get("winning_drawing") != drawing:
                raise ValueError(f"Stored winning drawing differs for {name}")
            check_printed_points(name, result["proof"], drawing)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source", type=Path, default=OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        if set(args.output.rglob("*.json")) != {args.output / (name + ".json") for name in SELECTED}:
            raise ValueError("Unexpected or missing source-drawing records")
        for name, policy in SELECTED.items():
            check_case(args.output / (name + ".json"), name, policy, args.source)
        print("Verified all nine runs and reproduced the source-position seed screens")
    else:
        args.output.mkdir(parents=True, exist_ok=True)
        with (args.output / "study.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            run(args.output, args.source)
