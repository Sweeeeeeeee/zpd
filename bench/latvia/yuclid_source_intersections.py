"""Test the additional intersections named in three official solutions on the residual cohort."""
import argparse
from copy import deepcopy
from dataclasses import asdict
import fcntl
from math import dist, pi
from pathlib import Path

from bench.latvia.scan import write_json
from bench.latvia.scan_plan import sha256
from bench.latvia.yuclid_followup import BUDGET, load
from bench.latvia.yuclid_midpoint_sweep import DEFAULT as MIDPOINTS
from bench.latvia.yuclid_proposers import OUTPUT, check_native_goals
from bench.latvia.yuclid_source_drawings import angle, check_printed_points, difference, inside_segment, orient
from pipeline.solve import solve

SCHOOL = "latvia/school/2007-08_58/grade11/p3"
IMO23 = "latvia/tst/2023_imo/day3/p3"
IMO24 = "latvia/tst/2024_imo/day2/p1"
DEFAULT = MIDPOINTS.parent / "yuclid-source-intersections"


def variants(name):
    if name == SCHOOL:
        return {"root": "", "m": "m = on_line m c e, on_line m a d"}
    if name == IMO24:
        return {"root": "", "kf_bc": "x = on_line x k f, on_line x b c",
                "le_bc": "x = on_line x l e, on_line x b c"}
    z = "z = intersection_cc z u v a"
    options = {"bx_af": "t = on_line t b x, on_line t a f", "cy_af": "t = on_line t c y, on_line t a f",
               "reflection": "t = mirror t a f"}
    return {"root": "", "z": z, **options, **{"z_" + key: z + "; " + val for key, val in options.items()}}


def ordinary(pts, a, vertex, b):
    return angle(difference(pts[a], pts[vertex]), difference(pts[b], pts[vertex]))


def positions(name, pts):
    a, b, c = (pts[k] for k in "abc")
    scale = max(dist(a, b), dist(a, c), dist(b, c))
    tol = 1e-8 * scale
    if name == SCHOOL:
        a, b, c, d, e, h = (pts[k] for k in "abcdeh")
        vertices = [a, b, c, d]
        turns = [orient(vertices[i-2], vertices[i-1], vertices[i]) for i in range(4)]
        return dict(convex=min(turns) > scale * tol or max(turns) < -scale * tol,
                    E_inside_AB=inside_segment(a, e, b, tol), H_inside_CE=inside_segment(c, h, e, tol),
                    ratio=abs(dist(a, e) * dist(b, c) - dist(b, e) * dist(a, d)) < scale * tol)
    if name == IMO23:
        return dict(acute=max(ordinary(pts, *v) for v in ("abc", "bca", "cab")) < pi / 2 - 1e-8,
                    P_inside_AF=inside_segment(a, pts["p"], pts["f"], tol),
                    D_inside_BC=inside_segment(b, pts["d"], c, tol),
                    E_inside_BC=inside_segment(b, pts["e"], c, tol),
                    X_and_Y_second=min(dist(pts["x"], a), dist(pts["y"], a)) > tol)
    d, e, f, k, l = (pts[ch] for ch in "defkl")

    def side(x, y, v, w):
        return orient(x, y, v) * orient(x, y, w)

    angle_pairs = (("kfe", "bde"), ("lef", "fdc"), ("akf", "abc"), ("ale", "acb"))
    return dict(D_inside_BC=inside_segment(b, d, c, tol), E_inside_AC=inside_segment(a, e, c, tol),
                F_inside_AB=inside_segment(a, f, b, tol), K_A_same_FE=side(f, e, k, a) > 0,
                L_A_same_FE=side(f, e, l, a) > 0, K_C_opposite_AB=side(a, b, k, c) < 0,
                B_L_opposite_AC=side(a, c, b, l) < 0,
                four_ordinary_angles=all(abs(ordinary(pts, *lhs) - ordinary(pts, *rhs)) < 1e-7
                                         for lhs, rhs in angle_pairs))


def draw(name, text, seed):
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    try:
        setup = JGEXProblemBuilder(rng=seed).with_problem_from_txt(text).build()
    except (ValueError, RuntimeError) as exc:
        return dict(checks={"build": False}, error=type(exc).__name__)
    points = {str(p.name): [float(p.num.x), float(p.num.y)] for p in setup.points}
    return dict(checks=positions(name, points), points=points)


def select_drawings(name, texts):
    screened, selected = [], []
    for seed in range(65):
        root = draw(name, texts["root"], seed)
        row = dict(seed=seed, root=root["checks"])
        if seed == 0 or all(root["checks"].values()):
            drawings = {key: draw(name, text, seed) if key != "root" else root for key, text in texts.items()}
            row["variants"] = {key: d["checks"] for key, d in drawings.items()}
            if seed == 0 or all(all(d["checks"].values()) for d in drawings.values()):
                selected.append((seed, drawings))
        screened.append(row)
        if len(selected) == 2:
            break
    return screened, selected


def validate(path, expected):
    data = load(path)
    cells = data["cells"]
    texts = expected["texts"]
    if expected != data["inputs"] or set(cells) != set(texts):
        raise ValueError(f"Selection or input changed in {path}")
    winners = {key for key, result in cells.items() if result["solved"]}
    if winners != set(data["replays"]):
        raise ValueError(f"Replay identity differs in {path}")
    for group in (cells, data["replays"]):
        for key, result in group.items():
            if (result["solved"] != bool(result["proof"]) or result["solved"] == bool(result["failure_reason"])
                    or result["aux"] or (result["solved"] and result["depth"] != 0)):
                raise ValueError(f"Inconsistent outcome in {path}/{key}")
            if result["solved"]:
                check_native_goals(texts[key], result["proof"])
                check_printed_points(str(path), result["proof"], expected["drawings"][key])
    return dict(sha256=sha256(path), source_compatible=all(all(d["checks"].values()) for d in expected["drawings"].values()),
                outcomes={key: result["failure_reason"] or "proved" for key, result in cells.items()},
                same_transcript={key: cells[key]["proof"] == data["replays"][key]["proof"] for key in sorted(winners)})


def study(out, check):
    sweep = load(MIDPOINTS / "inputs.json")
    if not check:
        from bench.latvia.yuclid_followup import runtime
        expected_runtime = dict(load(OUTPUT / "inputs.json")["runtime"], cpu_affinity=[10])
        if runtime() != expected_runtime:
            raise ValueError("Use the matched solver binary and packages on CPU 10")
    results = {}
    for name in (SCHOOL, IMO23, IMO24):
        original = sweep["problems"][name]
        setup, goal = original.split("?")
        texts = {label: f"{setup.strip()}; {clause} ? {goal.strip()}" if clause else original
                 for label, clause in variants(name).items()}
        screened, selected = select_drawings(name, texts)
        shared = dict(protocol_sha256=sha256(DEFAULT / "protocol.md"), source_sha256=sha256(MIDPOINTS / "inputs.json"),
                      texts=texts, budget=asdict(BUDGET), screened=screened)
        results[name] = {}
        for seed, drawings in selected:
            config = deepcopy(sweep["config"])
            config["tools"]["ddar"]["options"]["seed"] = seed
            path = out / name / (str(seed) + ".json")
            expected = dict(shared, seed=seed, config=config, drawings=drawings)
            if not check and not path.exists():
                cells = {key: asdict(solve(text, config, BUDGET)) for key, text in texts.items()}
                replays = {key: asdict(solve(texts[key], config, BUDGET)) for key, result in cells.items() if result["solved"]}
                write_json(path, dict(inputs=expected, cells=cells, replays=replays))
            row = validate(path, expected)
            results[name][str(seed)] = row
            if not check:
                print(name, seed, sorted(row["same_transcript"]), flush=True)
    expected_paths = {out / name / (seed + ".json") for name, seeds in results.items() for seed in seeds}
    if expected_paths != set((out / "latvia").rglob("*.json")):
        raise ValueError("Unexpected case record")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path, default=DEFAULT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rows = study(args.output, args.check)
        path = args.output / "summary.json"
        if args.check:
            if load(path) != rows:
                raise ValueError("Summary differs from raw records")
            print("Verified the source-intersection trials and position screens")
        else:
            write_json(path, rows)
