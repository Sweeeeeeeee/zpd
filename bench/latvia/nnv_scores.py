"""Extract aggregate NNV marks and prepare the planned Round 5 proof runs."""

import argparse
import fcntl
import hashlib
import itertools
import json
import math
import os
import platform
import subprocess
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path

from bench.latvia.scan import write_json
from bench.latvia.scan_plan import ROOT, sha256

OUTPUT = ROOT / "results/latvia-audit/official-scores/nnv-2025-round5"
PROTOCOL = OUTPUT / "protocol.json"
DOMAIN_PLAN = ROOT / "results/latvia-domain-plan.json"
BASE = ROOT / "pipeline/configs/domains/full.json"
SCORE_TITLE = "2024./2025. mācību gada 5. kārtas rezultāti"
SCORE_HEADER = [f"{item}.uzd." for item in range(1, 9)] + ["Kopā"]
PUBLISHED_ROWS, MAX_PER_ITEM = 15, 7
MAX_SEED, TOLERANCE = 255, 1e-6

# The statements refer to second intersections, except the arbitrary pair K, L
# and the arbitrary pair P, Q in item 4. Numeric source checks choose their order.
FORMALIZATIONS = {
    1: ("a b c = triangle a b c; d = angle_bisector d b a c, on_line d b c; "
        "o = circle o a d b; e = intersection_lc e c o a; "
        "w = circle w a d c; f = intersection_lc f b w a ? cong c e b f"),
    2: ("a b c = triangle a b c; i = incenter i a b c; "
        "m = on_tline m i a i, on_line m b c; d = foot d i a m ? cyclic a b c d"),
    3: ("a b c = triangle a b c; m = midpoint m b c; "
        "o = on_tline o m b c, on_bline o a m; "
        "d = intersection_lc d b o a; e = intersection_lc e c o a; "
        "x = midpoint x b e; y = midpoint y c d; w = circle w m x y ? coll m o w"),
    4: ("a b c = triangle a b c; m = midpoint m b c; o = circle o a b c; "
        "k = on_bline k b c, on_circle k o a; l = intersection_lc l m o k; "
        "w = on_bline w l m; p = on_line p a k, on_circle p w l; "
        "q = intersection_lc q a w p; v = circle v k m q; "
        "r = intersection_lc r l v q ? cyclic b p c r"),
}


def parse_score_layout(layout):
    """Validate printed row totals while retaining only aggregate item marks."""
    lines = [line.strip() for line in layout.splitlines() if line.strip()]
    headers = [i for i, line in enumerate(lines) if line.split() == SCORE_HEADER]
    if SCORE_TITLE not in lines or len(headers) != 1:
        raise ValueError("Unexpected NNV 2024–25 round 5 score table heading")
    raw = lines[headers[0] + 1:]
    if len(raw) != PUBLISHED_ROWS:
        raise ValueError(f"Expected {PUBLISHED_ROWS} published score rows, found {len(raw)}")
    items = [[] for _ in range(8)]
    for position, line in enumerate(raw, start=1):
        fields = line.rsplit(maxsplit=9)
        if len(fields) != 10 or not all(text.isdecimal() for text in fields[1:]):
            raise ValueError(f"Cannot read the numeric columns on score row {position}")
        marks = [int(text) for text in fields[1:]]
        if max(marks[:-1]) > MAX_PER_ITEM or sum(marks[:-1]) != marks[-1]:
            raise ValueError(f"Invalid item mark or total on score row {position}")
        for item, mark in zip(items, marks[:-1], strict=True):
            item.append(mark)

    return {
        "participants": len(raw),
        "maximum_points_per_item_per_participant": MAX_PER_ITEM,
        "items": [
            {"item": i, "homework": (i - 1) // 4 + 1, "homework_item": (i - 1) % 4 + 1,
             "total_points": sum(marks), "maximum_total_points": len(raw) * MAX_PER_ITEM,
             "score_histogram_0_to_7": [marks.count(mark) for mark in range(MAX_PER_ITEM + 1)]}
            for i, marks in enumerate(items, start=1)
        ],
    }


def scores(pdf):
    fetched = subprocess.run(["pdftotext", "-layout", str(pdf), "-"],
                             capture_output=True, encoding="utf-8", check=True)
    source = json.loads(PROTOCOL.read_text())["score_source"]
    return {"source": source + "#page=1", "source_sha256": sha256(pdf), **parse_score_layout(fetched.stdout)}


def inside_segment(point, first, last):
    projected = (point - first) / (last - first)
    return abs(projected.imag) < TOLERANCE and TOLERANCE < projected.real < 1 - TOLERANCE


def on_line(point, first, last):
    return abs(((point - first) / (last - first)).imag) < TOLERANCE


def perpendicular(u, v):
    return abs((u.conjugate() * v).real) < TOLERANCE * abs(u) * abs(v)


def equal_length(a, b):
    return math.isclose(a, b, rel_tol=TOLERANCE, abs_tol=TOLERANCE)


def on_circle(center, reference, *points):
    return all(equal_length(abs(p - center), abs(reference - center)) for p in points)


def midpoint(point, a, b):
    return abs(point - (a + b) / 2) < TOLERANCE * abs(b - a)


def source_conditions(item, p):
    a, b, c = (p[name] for name in "abc")
    if item == 1:
        d, e, f, o, w = (p[name] for name in "defow")
        bisector = (b - a) / abs(b - a) + (c - a) / abs(c - a)
        return (inside_segment(d, b, c) and on_line(d, a, a + bisector)
                and inside_segment(e, a, c) and on_circle(o, a, b, d, e)
                and on_line(f, a, b) and on_circle(w, a, c, d, f))
    if item == 2:
        i, m, d = (p[name] for name in "imd")
        sides = [(b - a, i - a), (c - b, i - b), (a - c, i - c)]
        distances = [(u.conjugate() * v).imag / abs(u) for u, v in sides]
        inside = all(t > TOLERANCE for t in distances) or all(t < -TOLERANCE for t in distances)
        return (inside and all(equal_length(abs(t), abs(distances[0])) for t in distances[1:])
                and on_line(m, b, c) and perpendicular(m - i, i - a)
                and on_line(d, a, m) and perpendicular(i - d, m - a))
    if item == 3:
        m, o, d, e, x, y, w = (p[name] for name in "modexyw")
        return (midpoint(m, b, c) and perpendicular(o - m, c - b)
                and on_circle(o, m, a, d, e) and inside_segment(d, a, b) and inside_segment(e, a, c)
                and midpoint(x, b, e) and midpoint(y, c, d) and on_circle(w, m, x, y)
                and abs(o - w) > TOLERANCE)
    if item == 4:
        m, o, k, l, w, p1, q, v, r = (p[name] for name in "moklwpqvr")
        side_a = ((a - b) / (c - b)).imag
        side_k = ((k - b) / (c - b)).imag
        return (midpoint(m, b, c) and equal_length(abs(k - b), abs(k - c))
                and equal_length(abs(l - b), abs(l - c)) and on_circle(o, a, b, c, k, l)
                and side_a * side_k < -TOLERANCE and on_line(q, a, k) and inside_segment(p1, a, q)
                and on_circle(w, l, m, p1, q) and on_line(r, l, q) and on_circle(v, k, m, q, r))
    raise ValueError(f"Unexpected first-homework item {item}")


def coordinates(setup):
    return {p.name: complex(p.num.x, p.num.y) for p in setup.points}


def geometry_digest(coords):
    sequence = [(name, z.real, z.imag) for name, z in sorted(coords.items())]
    return hashlib.sha256(json.dumps(sequence).encode()).hexdigest()


def first_solver_geometry(text, seed):
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    from pipeline.tools import ProofState

    # DDARTool uses this same normalized text, builder, and seed. A successful
    # first attempt establishes that its usual retry limit cannot select a
    # later figure in this environment.
    normalized = ProofState.from_text(text).text()
    setup = JGEXProblemBuilder(rng=seed).with_problem_from_txt(normalized).build(
        max_attempts_to_satisfy_goals_numerically=1
    )
    return geometry_digest(coordinates(setup))


def choose_seed(text, valid_source):
    """Select on hypotheses alone, then inspect one goal-aware build at that seed."""
    from newclid.jgex.formulation import JGEXFormulation
    from newclid.jgex.problem_builder import JGEXProblemBuilder

    formulation = JGEXFormulation.from_text(text)
    if not formulation.goals:
        raise ValueError("The formalization must specify at least one goal")
    bare = JGEXFormulation(name="problem", setup_clauses=formulation.setup_clauses, goals=())
    rejected = {"unbuilt": [], "degenerate": [], "source_condition": []}
    for seed in range(MAX_SEED + 1):
        try:
            initial = JGEXProblemBuilder(rng=seed).with_problem(bare).build(
                max_attempts_to_satisfy_goals_numerically=1
            )
        except ValueError:
            rejected["unbuilt"].append(seed)
            continue
        coords = coordinates(initial)
        if (not all(math.isfinite(z.real) and math.isfinite(z.imag) for z in coords.values())
                or min(abs(a - b) for a, b in itertools.combinations(coords.values(), 2)) <= TOLERANCE):
            rejected["degenerate"].append(seed)
            continue
        if not valid_source(coords):
            rejected["source_condition"].append(seed)
            continue
        break
    else:
        return {"status": "unrun", "reason": "No source-valid figure among the declared seeds",
                "seed": None, "rejected": rejected}

    digest = geometry_digest(coords)
    selected = {"seed": seed, "geometry_sha256": digest, "rejected": rejected}
    try:
        restored = first_solver_geometry(text, seed)
    except ValueError:
        return {**selected, "status": "unrun", "reason": "Restored goals failed on the selected first drawing"}
    if restored != digest:
        return {**selected, "status": "unrun", "reason": "Restoring goals changed the selected first drawing"}
    return {**selected, "status": "ready"}


def deduction_config(domain, seed):
    """Reconstruct a published deduction configuration and vary the seed."""
    if domain not in ("full", "circles"):
        raise ValueError(f"Unexpected NNV rule domain {domain}")
    config = json.loads(BASE.with_name(domain + ".json").read_text())
    config.pop("_comment", None)
    config["strict_tools"] = True
    config["tools"]["heuristics"]["enabled"] = False
    config["proposer_order"] = []
    config["search"]["max_depth"] = 0
    frozen = json.loads(DOMAIN_PLAN.read_text())
    expected = frozen["configs"][domain + "-deduction.json"]
    if hashlib.sha256((json.dumps(config, indent=2) + "\n").encode()).hexdigest() != expected:
        raise ValueError(f"The baseline {domain}-deduction configuration has changed")
    rule_config = config["tools"]["ddar"]["options"]["config"]
    if sha256(ROOT / rule_config) != frozen["sources"][rule_config]:
        raise ValueError(f"The {domain} rules have changed")
    config["tools"]["ddar"]["options"]["seed"] = seed
    return config


def full_config(seed):
    return deduction_config("full", seed)


def solver_environment():
    if os.getenv("PYTHONHASHSEED") != "0":
        raise ValueError("Run with PYTHONHASHSEED=0")
    packages = {package: version(package) for package in ("newclid", "numpy", "sympy", "pydantic")}
    if packages["newclid"] != json.loads(DOMAIN_PLAN.read_text())["newclid"]:
        raise ValueError("Use the Newclid release in the full-domain plan")
    files = sorted(p for tree in ("pipeline", "ddar") for p in (ROOT / tree).rglob("*.py"))
    return {"python": platform.python_version(), "python_hash_seed": 0,
            "packages": packages,
            "solver_sources": {str(p.relative_to(ROOT)): sha256(p) for p in files},
            "domain_plan_sha256": sha256(DOMAIN_PLAN)}


def prepare_booklet(booklet, formulations, conditions, pdf, output, exclusions=None):
    environment = solver_environment()
    protocol = json.loads(PROTOCOL.read_text())
    specification = next(b for b in protocol["booklets"] if b["homework"] == booklet)
    if formulations.keys() != set(specification["items"]):
        raise ValueError("Every printed item must be represented or explicitly unrun")
    full_config(0)
    excluded = exclusions or {}
    records = []
    for item in specification["items"]:
        text = formulations[item]
        if text:
            selection = choose_seed(text, lambda coords: conditions(item, coords))
        elif item in excluded:
            selection = {"status": "unrun", "reason": excluded[item], "seed": None}
        else:
            raise ValueError(f"Missing formalization or exclusion reason for item {item}")
        records.append({"item": item, "formalization": text,
                        "formalization_sha256": hashlib.sha256(text.encode()).hexdigest() if text else None,
                        **selection})
    payload = {"homework": booklet, "protocol_sha256": sha256(PROTOCOL), "source": specification["source"],
               "statement_sha256": sha256(pdf), "environment": environment, "cases": records}
    if output.exists() and json.loads(output.read_text()) != payload:
        raise ValueError("Prepared inputs changed. Choose a separate output path for the revision.")
    write_json(output, payload)
    return payload


def run_booklet(input_path, output, secondary_plan=None):
    from pipeline.solve import solve

    active_cpu = sorted(os.sched_getaffinity(0))
    if len(active_cpu) != 1:
        raise ValueError("Pin the proof run to one CPU using taskset")
    prepared = json.loads(input_path.read_text())
    if prepared["protocol_sha256"] != sha256(PROTOCOL) or prepared["environment"] != solver_environment():
        raise ValueError("The prepared protocol or solver environment differs from the current inputs")
    protocol = json.loads(PROTOCOL.read_text())
    specification = next(b for b in protocol["booklets"] if b["homework"] == prepared["homework"])
    if [case["item"] for case in prepared["cases"]] != specification["items"]:
        raise ValueError("The prepared inputs omit or reorder booklet items")
    signature = {"homework": prepared["homework"], "input_sha256": sha256(input_path), "cpu_affinity": active_cpu}
    domain = "full"
    if secondary_plan is not None:
        secondary = json.loads(secondary_plan.read_text())
        base = secondary_plan.parent
        primary = {base / relative: digest for relative, digest in secondary["primary_evidence_sha256"].items()}
        if (secondary["configuration"] != "circles-deduction"
                or any(sha256(path) != digest for path, digest in primary.items())
                or primary.get(input_path.resolve()) != signature["input_sha256"]):
            raise ValueError("Primary inputs differ from the fixed circle follow-up design")
        if output.resolve() in primary or output.resolve() == secondary_plan.resolve():
            raise ValueError("Use a separate result file for the circle follow-up")
        primary_result = json.loads(input_path.with_name("results.json").read_text())
        if primary_result["cpu_affinity"] != active_cpu:
            raise ValueError("Use the same CPU as the primary proof runs")
        domain = "circles"
        signature.update(configuration=secondary["configuration"], secondary_plan_sha256=sha256(secondary_plan))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        report = json.loads(output.read_text()) if output.exists() else {**signature, "cases": []}
        if any(report.get(k) != v for k, v in signature.items()):
            raise ValueError("Existing results refer to a different input or CPU")
        seen = [row["item"] for row in report["cases"]]
        if seen != specification["items"][:len(seen)]:
            raise ValueError("Existing results are not a prefix of the planned items")
        for case in prepared["cases"][len(seen):]:
            item = case["item"]
            if case["status"] == "unrun":
                row = {"item": item, "status": "unrun", "reason": case["reason"]}
            elif case["status"] == "ready":
                text = case["formalization"]
                if hashlib.sha256(text.encode()).hexdigest() != case["formalization_sha256"]:
                    raise ValueError(f"Changed formalization for item {item}")
                root_sha256 = first_solver_geometry(text, case["seed"])
                if root_sha256 != case["geometry_sha256"]:
                    raise ValueError(f"Solver root differs from the frozen source drawing for item {item}")
                config = deduction_config(domain, case["seed"])
                result = solve(text, config)
                if result.solved and not result.proof:
                    raise ValueError(f"Item {item} has no proof text")
                reason = result.failure_reason or ""
                if result.solved:
                    status = "proved"
                elif reason.startswith("problem could not be built"):
                    status = "builder-error"
                elif reason.startswith(("deduction engine failed", "crashed")):
                    status = "engine-error"
                elif reason.startswith(("time limit", "memory limit", "CPU limit", "load limit")):
                    status = "resource-limit"
                else:
                    status = "unproved"
                row = {"item": item, "status": status,
                       "seed": case["seed"], "root_geometry_sha256": root_sha256,
                       "formalization_sha256": case["formalization_sha256"],
                       **asdict(result)}
            else:
                raise ValueError(f"Unexpected preparation status for item {item}")
            report["cases"].append(row)
            write_json(output, report)
            print(f"Item {item}  {row['status']}", flush=True)


def compare_study(folder, *, secondary=False):
    protocol_path = folder / "protocol.json"
    score_path = folder / "scores.json"
    protocol = json.loads(protocol_path.read_text())
    score = json.loads(score_path.read_text())
    booklet_items = [(b["homework"], b["items"]) for b in protocol["booklets"]]
    if booklet_items != [(1, [1, 2, 3, 4]), (2, [5, 6, 7, 8])]:
        raise ValueError("The protocol does not list both complete booklets in score-column order")
    participants = score["participants"]
    maximum = score["maximum_points_per_item_per_participant"]
    if (score["source"] != protocol["score_source"] + "#page=1"
            or (participants, maximum) != (PUBLISHED_ROWS, MAX_PER_ITEM)):
        raise ValueError("The official scores do not match the planned cohort and mark range")
    if [row["item"] for row in score["items"]] != list(range(1, 9)):
        raise ValueError("The score table does not contain all eight ordered items")
    marks = {r["item"]: r for r in score["items"]}
    for item, row in marks.items():
        hist = row["score_histogram_0_to_7"]
        if (len(hist) != maximum + 1 or any(type(n) is not int or n < 0 for n in hist)
                or sum(hist) != participants or sum(points * n for points, n in enumerate(hist)) != row["total_points"]
                or row["maximum_total_points"] != participants * maximum):
            raise ValueError(f"Inconsistent aggregate marks for item {item}")

    statuses = {"proved", "unproved", "resource-limit", "builder-error", "engine-error", "unrun"}
    evidence = {"protocol.json": sha256(protocol_path), "scores.json": sha256(score_path)}
    if secondary:
        secondary_path = folder / "secondary-protocol.json"
        evidence["secondary-protocol.json"] = sha256(secondary_path)
    records, environments = [], []
    for specification in protocol["booklets"]:
        homework = specification["homework"]
        paths = folder / f"homework{homework}"
        inputs_path = paths / "inputs.json"
        results_path = paths / ("results-circles.json" if secondary else "results.json")
        prepared, result = (json.loads(path.read_text()) for path in (inputs_path, results_path))
        ids = specification["items"]
        if (prepared["protocol_sha256"] != evidence["protocol.json"] or prepared["source"] != specification["source"]
                or prepared["homework"] != homework or result["homework"] != homework
                or result["input_sha256"] != sha256(inputs_path) or len(result["cpu_affinity"]) != 1
                or [r["item"] for r in prepared["cases"]] != ids or [r["item"] for r in result["cases"]] != ids):
            raise ValueError(f"Inputs or outcomes differ from the registered items for homework {homework}")
        if secondary:
            primary_result = json.loads((paths / "results.json").read_text())
            if (result.get("configuration") != "circles-deduction"
                    or result.get("secondary_plan_sha256") != evidence["secondary-protocol.json"]
                    or result["cpu_affinity"] != primary_result["cpu_affinity"]):
                raise ValueError(f"The circle-domain provenance differs for homework {homework}")
        environments.append(prepared["environment"])
        for path in (inputs_path, results_path):
            evidence[str(path.relative_to(folder))] = sha256(path)
        for case, run in zip(prepared["cases"], result["cases"], strict=True):
            item, status = run["item"], run["status"]
            if status not in statuses or (status == "unrun") != (case["status"] == "unrun"):
                raise ValueError(f"Incompatible preparation and run status for item {item}")
            if status != "unrun":
                if (run["seed"] != case["seed"] or run["root_geometry_sha256"] != case["geometry_sha256"]
                        or run["formalization_sha256"] != case["formalization_sha256"]
                        or (status == "proved") != run["solved"] or (status == "proved") != bool(run["proof"])):
                    raise ValueError(f"Unverified input or proof for item {item}")
            mark = marks[item]
            if mark["homework"] != homework or mark["homework_item"] != ids.index(item) + 1:
                raise ValueError(f"The score column does not match item {item} in its booklet")
            records.append({**mark, "mean_points": mark["total_points"] / participants,
                            "geometry_seed": case["seed"], "solver_status": status,
                            "solver_reason": run.get("reason", run.get("failure_reason")),
                            "geometric_scope": ("distinct circles sharing M" if item == 3 else None)})
    if environments[0] != environments[1]:
        raise ValueError("The booklets used different solver environments")

    comparisons = []
    for specification in protocol["booklets"]:
        rows = [r for r in records if r["homework"] == specification["homework"]]
        proved = [r for r in rows if r["solver_status"] == "proved"]
        others = [r for r in rows if r["solver_status"] in ("unproved", "resource-limit")]
        differences = [a["total_points"] - b["total_points"] for a in proved for b in others]
        comparisons.append({"homework": specification["homework"],
                            "pairs_with_exactly_one_proof_within_budget": len(differences),
                            "proved_item_scored_higher": sum(d > 0 for d in differences),
                            "same_total": sum(d == 0 for d in differences),
                            "proved_item_scored_lower": sum(d < 0 for d in differences)})
    return {"participants": participants, "maximum_points_per_item_per_participant": maximum,
            "evidence_sha256": evidence, "items": records, "within_homework": comparisons}


def freeze_secondary(folder, output):
    primary = compare_study(folder)
    if any(r["solver_status"] != "resource-limit" or r["solver_reason"] != "time limit (60s)"
           for r in primary["items"]):
        raise ValueError("This follow-up was specified after all eight full-rule timeouts")
    if output.parent.resolve() != folder.resolve():
        raise ValueError("Keep the secondary protocol beside the primary study protocol")
    config = deduction_config("circles", 0)
    frozen = json.loads(DOMAIN_PLAN.read_text())
    rules = json.loads((ROOT / config["tools"]["ddar"]["options"]["config"]).read_text())
    payload = {
        "study": "Supplementary circle-deduction replay on every NNV round 5 problem",
        "selection": "All eight source-admissible primary geometries. No new seeds or candidate changes.",
        "timing": "Specified after the eight full-domain timeouts and before any circle-domain result",
        "configuration": "circles-deduction",
        "configuration_seed_zero_sha256": frozen["configs"]["circles-deduction.json"],
        "proof_rules": len(rules["enabled_rules"]), "algebraic_reasoning": rules["ar"],
        "wall_seconds": 60, "memory_mib": 2048, "logical_cpu": "Same core as the primary run in each booklet",
        "primary_evidence_sha256": primary["evidence_sha256"],
    }
    if output.exists():
        if json.loads(output.read_text()) != payload:
            raise ValueError("The established circle follow-up design has changed")
    else:
        write_json(output, payload)


def compare_secondary(folder):
    primary = compare_study(folder)
    circles = compare_study(folder, secondary=True)
    plan = json.loads((folder / "secondary-protocol.json").read_text())
    if plan["primary_evidence_sha256"] != primary["evidence_sha256"]:
        raise ValueError("The supplementary comparison refers to different primary evidence")

    items = []
    coverage = {"both": 0, "full_only": 0, "circles_only": 0, "neither": 0}
    category = {(True, True): "both", (True, False): "full_only",
                (False, True): "circles_only", (False, False): "neither"}
    for full_item, circle_item in zip(primary["items"], circles["items"], strict=True):
        full, circle = full_item["solver_status"], circle_item["solver_status"]
        coverage[category[full == "proved", circle == "proved"]] += 1
        items.append({**full_item, "circle_solver_status": circle,
                      "circle_solver_reason": circle_item["solver_reason"]})
    return {"participants": primary["participants"],
            "maximum_points_per_item_per_participant": primary["maximum_points_per_item_per_participant"],
            "evidence_sha256": {**primary["evidence_sha256"], **circles["evidence_sha256"]},
            "items": items, "proof_coverage": coverage,
            "within_homework": {"full": primary["within_homework"], "circles": circles["within_homework"]}}


def scan_booklets(folder, output):
    """Izmēģina pārlūka viena palīgpunkta režīmu ar visiem astoņiem NNV uzdevumiem."""
    from bench.latvia.live_levels import scan
    from bench.measurement_cache import measurements, require_single_thread

    require_single_thread()
    protocol = json.loads((folder / "protocol.json").read_text())
    records = []
    inputs = {"protocol.json": sha256(folder / "protocol.json")}
    for book in protocol["booklets"]:
        number = book["homework"]
        path = folder / f"homework{number}/inputs.json"
        inputs[str(path.relative_to(folder))] = sha256(path)
        cases = json.loads(path.read_text())["cases"]
        if [case["item"] for case in cases] != book["items"]:
            raise ValueError(f"{number}. mājasdarba ievades atšķiras no sākotnējā saraksta")
        for case in cases:
            problem = case["formalization"]
            if hashlib.sha256(problem.encode()).hexdigest() != case["formalization_sha256"]:
                raise ValueError(f"Mainīts {case['item']}. uzdevuma pieraksts")
            records.append({"item": case["item"], "homework": number, "input": problem,
                            "source_admissible_seed": case["seed"]})
    sources = ("bench/latvia/nnv_scores.py", "bench/latvia/live_levels.py", "bench/latvia/scanner_records.py",
               "bench/scanner_solver.py", "bench/scanner_certificate.py", "bench/scanner_replay.py",
               "ddar/configs/domains/circles.json", "pipeline/configs/domains/circles.json",
               "pipeline/solve.py", "pipeline/search.py", "pipeline/tools.py", "ddar/engine.py", "ddar/runner.py")
    settings = {"policy": "one_point", "domain": "circles", "ar": True, "seed": 0,
                "software": {"python": platform.python_version(), "newclid": version("newclid")},
                "platform": platform.platform(), "logical_cpus": sorted(os.sched_getaffinity(0)),
                "source_sha256": {file: sha256(ROOT / file) for file in sources}, "inputs_sha256": inputs}
    with measurements(output, settings) as get:
        for row in records:
            problem = row["input"]
            result = get(row["item"], problem, lambda: scan(problem))
            row["result"] = result
            print(row["item"], result["status"], result["trace_level"], flush=True)
        write_json(output, {**settings, "records": records})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    for command in ("scores", "prepare", "solve", "compare", "freeze-secondary", "compare-secondary", "scan"):
        cli = modes.add_parser(command)
        cli.add_argument("input", type=Path)
        cli.add_argument("output", type=Path)
        if command == "prepare":
            cli.add_argument("--homework", type=int, choices=(1, 2), default=1)
        if command == "solve":
            cli.add_argument("--secondary-plan", type=Path)
    args = parser.parse_args()
    if args.command == "scores":
        write_json(args.output, scores(args.input))
    elif args.command == "prepare":
        if args.homework == 1:
            prepare_booklet(1, FORMALIZATIONS, source_conditions, args.input, args.output)
        else:
            from bench.latvia import nnv_second

            if sha256(args.input) != nnv_second.SOURCE_SHA256:
                raise ValueError("The second-homework PDF differs from the reviewed source")
            prepare_booklet(2, nnv_second.FORMALIZATIONS, nnv_second.source_conditions, args.input, args.output)
    elif args.command == "solve":
        secondary_plan = args.secondary_plan.resolve() if args.secondary_plan else None
        run_booklet(args.input, args.output, secondary_plan)
    elif args.command == "compare":
        write_json(args.output, compare_study(args.input))
    elif args.command == "freeze-secondary":
        freeze_secondary(args.input, args.output)
    elif args.command == "scan":
        scan_booklets(args.input, args.output)
    else:
        write_json(args.output, compare_secondary(args.input))


if __name__ == "__main__":
    main()
