"""Run the two live scanner policies on a single user-supplied JGEX problem."""

from __future__ import annotations

import json
import re
from dataclasses import asdict

from bench.latvia.scanner_records import trace_level, trace_footprint
from bench.scanner_auxiliary import certify_construction
from bench.scanner_certificate import goal_certificate
from bench.scanner_replay import distinct_requests, noncollinear_requests, orientation_requests, replay
from ddar.domains import DOMAIN_IDS, algebra_mode, domain_config
from pipeline.solve import ROOT, Budget, SolveResult, solve
from pipeline.tools import HeuristicsTool


_POINT = re.compile(r"[a-z][a-z0-9_]{0,11}")
_NUMBER = re.compile(r"-?[0-9]{1,6}(?:o|(?:pi)?/[1-9][0-9]{0,5})?")
_GOAL_ARITY = {
    "coll": 3, "midp": 3, "para": 4, "perp": 4, "cong": 4,
    "circle": 4, "cyclic": 4, "simtri": 6, "simtrir": 6,
    "contri": 6, "contrir": 6, "eqangle": 8, "eqratio": 8,
}
_POLICIES = ("deduction", "one_point")
DOMAINS = DOMAIN_IDS


def _validate_operation(expression: str, new_points: list[str], existing: set[str]) -> str:
    # Use Newclid's installed construction signatures, including the output order
    # for operations that introduce several points in one clause.
    from newclid.jgex.constructions import ALL_JGEX_CONSTRUCTIONS_BY_NAME

    tokens = expression.split()
    if not tokens:
        raise ValueError("Aiz vienādības zīmes vai komata jānorāda konstrukcija.")
    op, *args = tokens
    definition = ALL_JGEX_CONSTRUCTIONS_BY_NAME.get(op)
    if definition is None:
        raise ValueError(f"Newclid neatpazīst konstrukciju «{op}».")
    if len(args) != len(definition.args):
        raise ValueError(f"Konstrukcijai «{op}» paredzēti {len(definition.args)} argumenti.")
    mapping = dict(zip(definition.args, args))
    if [mapping[p] for p in definition.output_points] != new_points:
        raise ValueError(f"Punktiem pa kreisi no vienādības zīmes jāsakrīt ar «{op}» jaunajiem punktiem tādā pašā secībā.")
    for p in definition.input_points:
        if mapping[p] not in existing:
            raise ValueError(f"Konstrukcijā «{op}» norādīts nedefinēts punkts «{mapping[p]}».")
    for var in set(mapping).difference(definition.input_points, definition.output_points):
        if not _NUMBER.fullmatch(mapping[var]):
            raise ValueError(f"Konstrukcijā «{op}» argumenta «{mapping[var]}» vietā jābūt skaitlim.")
    return " ".join(tokens)


def validate_problem(construction: str) -> str:
    """Validate and normalize a one-goal construction without running proof search."""
    if not isinstance(construction, str) or not construction.strip() or len(construction) > 5000:
        raise ValueError("Ievadi konstrukciju JGEX pierakstā (1 līdz 5000 rakstzīmju).")
    if not re.fullmatch(r"[a-zA-Z0-9_ /?,;=\t\r\n-]+", construction):
        raise ValueError("JGEX pierakstā izmanto punktu nosaukumus, konstrukcijas, skaitļus un vienu mērķi.")
    if construction.count("?") != 1:
        raise ValueError("Starp konstrukciju un mērķi liec jautājuma zīmi.")
    setup, goal = construction.lower().split("?")
    clauses = setup.strip().removesuffix(";").split(";")
    if len(clauses) > 32:
        raise ValueError("Vienā uzdevumā var norādīt ne vairāk kā 32 konstrukcijas.")
    normalized = []
    existing: set[str] = set()
    for clause in clauses:
        if clause.count("=") != 1:
            raise ValueError("Katrā konstrukcijā jauno punktu nosaukumus raksti pirms vienādības zīmes.")
        lhs, rhs = clause.split("=")
        declared = lhs.split()
        if not declared or any(not _POINT.fullmatch(p) for p in declared):
            raise ValueError("Punkta nosaukumu sāc ar burtu. Izmanto līdz 12 burtiem, cipariem vai pasvītrojumiem.")
        if len(set(declared)) != len(declared) or existing.intersection(declared):
            raise ValueError("Katru punktu drīkst definēt tikai vienreiz.")
        if len(existing) + len(declared) > 32:
            raise ValueError("Sākotnējā figūrā var būt ne vairāk kā 32 punkti.")
        operations = [_validate_operation(expr, declared, existing) for expr in rhs.split(",")]
        normalized.append(" ".join(declared) + " = " + ", ".join(operations))
        existing.update(declared)

    tokens = goal.split()
    if not tokens or tokens[0] not in _GOAL_ARITY:
        raise ValueError("Norādi vienu no atbalstītajiem mērķiem: " + ", ".join(_GOAL_ARITY) + ".")
    op, *args = tokens
    if len(args) != _GOAL_ARITY[op]:
        raise ValueError(f"Mērķim «{op}» jānorāda {_GOAL_ARITY[op]} punktu nosaukumi.")
    for p in args:
        if p not in existing:
            raise ValueError(f"Mērķī norādīts nedefinēts punkts «{p}».")
    if op in ("para", "perp", "cong", "eqangle", "eqratio"):
        if any(a == b for a, b in zip(args[::2], args[1::2])):
            raise ValueError("Katra taisne vai nogrieznis mērķī jānorāda ar diviem atšķirīgiem punktiem.")
    if op in ("simtri", "simtrir", "contri", "contrir"):
        if len(set(args[:3])) != 3 or len(set(args[3:])) != 3:
            raise ValueError("Katram mērķī norādītajam trijstūrim vajadzīgas trīs atšķirīgas virsotnes.")
    goal = " ".join(tokens)
    from newclid.problem import PredicateConstruction

    try:
        PredicateConstruction.from_str(goal)
    except ValueError as exc:
        raise ValueError("Mērķa argumenti ir nederīgi vai nosaka deģenerētu figūru.") from exc
    return "; ".join(normalized) + " ? " + goal


def _outcome(result: SolveResult) -> tuple[str, str]:
    if result.solved:
        if result.proof and result.proof.strip():
            return "transcript", "DD-AR returned a proof transcript. Its steps have not been independently checked."
        return "goal_without_transcript", "DD-AR reported reaching the goal without returning a transcript."
    reason = result.failure_reason or ""
    if reason.startswith("goal reached before extraction stopped: "):
        stop = reason.split(": ", 1)[1]
        if stop.startswith("crashed:"):
            stop = "proof extraction failed"
        return "goal_without_transcript", f"DD-AR reached the goal. Extraction stopped ({stop})."
    if reason.startswith(("time limit", "CPU limit", "memory limit", "load limit", "budget:")):
        return "resource_limit", reason
    if reason.startswith("DDAR saturated"):
        return "saturated", "Deduction saturated on the original construction."
    if reason in ("no usable proposals", "not solved within depth 1"):
        return "search_exhausted", reason
    if reason.startswith("problem could not be built"):
        return "construction_failed", "Newclid could not build a drawing satisfying the construction and goal."
    return "engine_error", "The deduction or proof extraction process failed before returning a transcript."


def scan_problem(construction: str, policy: str = "deduction", domain: str = "full", ar: bool | str = True,
                 *, budget: Budget | None = None, reuse_imports: bool = False, candidate_order: str = "goal",
                 source_review: dict | None = None, initial_deduction_slice_s: float | None = None,
                 candidate_deduction_slice_s: float | None = None, traceback_recovery_s: float | None = None) -> dict:
    """Return one bounded live pipeline result. Invalid requests raise ValueError."""
    if policy not in _POLICIES:
        raise ValueError("Izvēlies meklēšanu ar dotajiem punktiem (deduction) vai ar iespēju pievienot vienu punktu (one_point).")
    if candidate_order not in HeuristicsTool.CANDIDATE_ORDERS:
        raise ValueError("Neatpazīta palīgpunktu kandidātu secība.")
    ar_mode = algebra_mode(ar)
    rules = domain_config(domain, ar_mode)
    problem = validate_problem(construction)
    # All interactive domains share proposer order, breadth and resource limits.
    # The complete allowed theorem list and AR mode travel with the worker.
    config = json.loads((ROOT / "pipeline/configs/domains/full.json").read_text())
    config["tools"]["ddar"]["options"]["config"] = rules
    if source_review is not None:
        config["tools"]["ddar"]["options"]["source_review"] = source_review
    if traceback_recovery_s is not None:
        if not 0 < traceback_recovery_s < (budget.time_s if budget else 15):
            raise ValueError("Proof recovery must have a positive allowance below the search budget.")
        config["tools"]["ddar"]["options"]["traceback_recovery_s"] = traceback_recovery_s
    one_point = policy == "one_point"
    for option, slice_s in (("initial_slice_s", initial_deduction_slice_s),
                            ("candidate_slice_s", candidate_deduction_slice_s)):
        if slice_s is not None:
            if not one_point or not 0 < slice_s < (budget.time_s if budget else 15):
                raise ValueError("A deduction slice must be shorter than the one-point search budget.")
            config["tools"]["ddar"]["options"][option] = slice_s
    depth, candidates = (1, 4) if one_point else (0, 0)
    config["tools"]["heuristics"]["enabled"] = one_point
    config["tools"]["heuristics"]["options"].update(max_candidates=candidates, candidate_order=candidate_order)
    config["search"].update(max_depth=depth, branching=candidates, max_ddar_calls=1 + candidates)
    if budget is None:
        budget = Budget(time_s=15, load_s=15, cpu_s=25, memory_mb=1024)
    observed = {}
    result = solve(problem, config, budget, observations=observed, reuse_imports=reuse_imports)
    status, reason = _outcome(result)
    queries = noncollinear_requests(problem, result.proof) if status == "transcript" else ()
    orientations = orientation_requests(problem, result.proof) if status == "transcript" else ()
    distinct = distinct_requests(problem, result.proof) if status == "transcript" else ()
    certificate = goal_certificate(problem, reuse_imports=reuse_imports, noncollinear=queries,
                                   orientations=orientations, distinct=distinct)
    step_check = {"status": "unchecked", "reason": "No transcript was returned."}
    auxiliary = None
    if status == "transcript":
        replay_options = {"ratio_algebra": ar_mode in ("all", "ratios"),
                          "angle_algebra": ar_mode in ("all", "angles"),
                          "noncollinear": certificate.get("noncollinear", ()),
                          "orientations": certificate.get("orientations", ()),
                          "distinct": certificate.get("distinct", ())}
        if certificate["status"] == "verified":
            step_check = replay(problem, result.proof, rules["enabled_rules"], **replay_options)
        else:
            step_check["reason"] = "A coordinate certificate for the original figure is required for this replay."
        # A branch may reach the goal with a point that never appears in the proof.
        if result.aux and step_check["status"] != "verified":
            if one_point and result.depth == 1:
                auxiliary = certify_construction(problem, result.aux)
            if auxiliary is None:
                step_check["reason"] = "The auxiliary construction's existence was not established for the original figure."
            elif certificate["status"] == "verified":
                step_check = replay(problem, result.proof, rules["enabled_rules"], auxiliary=auxiliary, **replay_options)
    verified = step_check["status"] == "verified"
    proof_uses_auxiliary = auxiliary is not None if verified else None
    proof_constructions = [] if proof_uses_auxiliary is False else result.aux
    if verified:
        reason = "The numbered deductions, their cited premises and the submitted goal passed independent replay."
    # Use observed path length and resources even when the solver returns just after
    # a limit between watchdog polls. The coordinate checker has its own wall limit.
    easy = (verified and result.depth <= depth and len(result.aux) <= depth and
            result.ddar_calls <= 1 + candidates and result.load_time <= budget.load_s and
            result.wall_time - result.load_time <= budget.time_s and result.cpu_time <= budget.cpu_s and
            result.peak_memory_mb <= budget.memory_mb)
    # A terminated child never supplies its measurement record. The defaults
    # in SolveResult then represent unknown counters, not observed zeroes.
    has_record = not (result.failure_reason or "").startswith(
        ("time limit", "CPU limit", "memory limit", "load limit", "crashed:")
    )
    return {
        "input": problem, "goal": problem.split(" ? ")[1], "policy": policy,
        "status": status, "reason": reason, "proof": result.proof,
        "trace_level": trace_level(result.proof, proof_constructions),
        "footprint": trace_footprint({"name": "live", "proof": result.proof, "aux": proof_constructions,
                                      "rules_in_proof": result.rules_in_proof}),
        "original_figure": observed.get("original_figure"),
        "deduction_starts_s": observed.get("deduction_starts_s", []),
        "initial_deduction_slice_s": initial_deduction_slice_s,
        "candidate_deduction_slice_s": candidate_deduction_slice_s,
        "traceback_recovered": result.traceback_recovered,
        "independently_verified": verified, "within_easy_limits": easy, "aux": result.aux,
        "proof_uses_auxiliary": proof_uses_auxiliary,
        "goal_certificate": certificate, "transcript_check": step_check,
        "auxiliary_certificate": auxiliary.certificate() if auxiliary is not None else None,
        "source_reviewed": source_review is not None,
        "rules_in_proof": result.rules_in_proof if result.proof else None,
        "rules_fired": result.rules_fired if has_record and status != "goal_without_transcript" else None,
        "depth": result.depth if has_record else None, "ddar_calls": result.ddar_calls if has_record else None,
        "wall_time": result.wall_time, "load_time": result.load_time, "cpu_time": result.cpu_time,
        "peak_memory_mb": result.peak_memory_mb, "rule_set": domain, "ar": bool(rules["ar"]),
        "ar_mode": ar_mode,
        "seed": config["tools"]["ddar"]["options"]["seed"],
        "limits": {**asdict(budget), "max_depth": depth, "branching": candidates, "max_ddar_calls": 1 + candidates},
    }


def scan_collection(dataset, output, domains, modes, policies, *, plan_only=False, reviewed_plan=None,
                    budget=None):
    """Compare the same named JGEX inputs under each requested model-free policy."""
    import hashlib
    import os
    import platform
    from collections import Counter
    from time import perf_counter
    from functools import partial
    from importlib.metadata import version
    from itertools import product
    from pathlib import Path

    from bench.dataset import read_problems, without_reference_auxiliaries
    from bench.latvia.scan import write_json
    from bench.latvia.scan_plan import sha256
    from bench.measurement_cache import measurements, require_single_thread

    sources = read_problems(dataset)
    if not sources:
        raise ValueError("Krājumā nav neviena uzdevuma.")
    if not domains or not modes or not policies or any(policy not in _POLICIES for policy in policies):
        raise ValueError("Izvēlies vismaz vienu teorēmu kopu, algebras režīmu un atbalstītu palīgpunktu politiku.")
    grid = list(dict.fromkeys(product(domains, map(algebra_mode, modes), policies)))
    configs = {domain: {mode: domain_config(domain, mode) for d, mode, _ in grid if d == domain}
               for domain in domains}
    inputs = []
    for name, source in sources.items():
        try:
            text = validate_problem(without_reference_auxiliaries(source))
            problem = {"id": name, "input": text}
        except ValueError as exc:
            problem = {"id": name, "input": None, "input_error": str(exc)}
        inputs.append({**problem, "source_input": source,
                       "omitted_reference_points": "|" in source.partition("?")[0]})
    placements = {}
    if reviewed_plan is not None:
        from bench.scanner_reviewed import reviewed_placements

        placements = reviewed_placements(dataset, reviewed_plan, inputs)
    n_valid = sum(row["input"] is not None for row in inputs)
    print("Uzdevumi | Pieņemta ievade | Režīmi | Paredzētie meklējumi")
    print(len(inputs), n_valid, len(grid), n_valid * len(grid), sep=" | ", flush=True)
    for row in inputs:
        if row["input"] is None:
            print(f"{row['id']}: {row['input_error']}")
    if plan_only:
        return
    if output is None or output.suffix != ".json" or output.resolve() == dataset.resolve():
        raise ValueError("Rezultātiem norādi atsevišķu .json datni.")
    require_single_thread()
    relevant = [ROOT / part for part in (
        "pipeline/configs/domains/full.json", "bench/scanner_solver.py", "bench/scanner_certificate.py",
        "bench/scanner_replay.py", "bench/scanner_auxiliary.py", "bench/latvia/exact_coordinates.py",
        "bench/latvia/scanner_records.py", "bench/latvia/construction.py",
        "bench/latvia/proof_catalog.py", "bench/latvia/ar_audit.py", "bench/dataset.py",
    )]
    if reviewed_plan is not None:
        relevant.extend(ROOT / part for part in ("bench/scanner_reviewed.py", "bench/scanner_placements.py",
                                                "bench/scanner_source_drawing.py"))
    for folder in ("ddar", "pipeline"):
        relevant.extend(sorted((ROOT / folder).glob("*.py")))
    cpu_info = Path("/proc/cpuinfo")
    processor = platform.processor()
    if not processor and cpu_info.is_file():
        match = re.search(r"^model name\s*:\s*(.+)$", cpu_info.read_text(), re.MULTILINE)
        if match:
            processor = match.group(1)
    settings = {
        "dataset": dataset.name, "dataset_sha256": sha256(dataset),
        "inputs_sha256": hashlib.sha256(json.dumps(inputs, ensure_ascii=False).encode()).hexdigest(),
        "configs": configs, "conditions": [list(item) for item in grid], "seed": 0,
        "software": {"python": platform.python_version(), "newclid": version("newclid"),
                     "sympy": version("sympy"), "platform": platform.platform(),
                     "packages": {name: version(name) for name in ("numpy", "scipy", "symengine", "pydantic")}},
        "hardware": {"architecture": platform.machine(), "processor": processor or None,
                     "logical_cpus": os.cpu_count(), "affinity": sorted(os.sched_getaffinity(0))
                     if hasattr(os, "sched_getaffinity") else None},
        "source_sha256": {str(path.relative_to(ROOT)): sha256(path) for path in relevant},
    }
    if reviewed_plan is not None:
        settings["reviewed_plan_sha256"] = sha256(reviewed_plan)
    if budget is not None:
        settings["budget"] = asdict(budget)

    def measure_problem(problem, policy, domain, mode, placement):
        started = perf_counter()
        options = {}
        if budget is not None:
            options["budget"] = budget
        if placement is not None:
            options["source_review"] = placement
        result = scan_problem(problem, policy, domain, mode, **options)
        result["local_elapsed_s"] = perf_counter() - started
        return result

    records = []
    counts = {key: Counter() for key in grid}
    with measurements(output, settings) as get:
        for index, row in enumerate(inputs):
            # Keep each problem's comparisons together and rotate the first condition.
            start = index % len(grid)
            for key in grid[start:] + grid[:start]:
                domain, mode, policy = key
                condition = {"domain": domain, "ar_mode": mode, "policy": policy}
                if row["input"] is None:
                    result = {"status": "invalid_input", "trace_level": None, "reason": row["input_error"]}
                else:
                    measure = partial(measure_problem, row["input"], policy, domain, mode, placements.get(row["id"]))
                    result = get(row["id"], condition, measure)
                records.append({"id": row["id"], **condition, "result": result})
                counts[key][result["trace_level"]] += 1
                counts[key]["verified"] += bool(result.get("independently_verified"))
                print(row["id"], domain, mode, policy, result["status"], flush=True)
        summaries = [
            {"domain": domain, "ar_mode": mode, "policy": policy, "entries": len(inputs),
             "level_I": levels[1], "level_II": levels[2], "unrated": levels[None],
             "verified_traces": levels["verified"]}
            for (domain, mode, policy), levels in counts.items()
        ]
        write_json(output, {**settings, "inputs": inputs, "results": records, "summary": summaries})


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    from ddar.domains import ALGEBRA_IDS

    parser = argparse.ArgumentParser(description="Skenē savu uzdevumu krājumu ar izvēlētajām teorēmām.")
    parser.add_argument("dataset", type=Path, help="JGEX datne: pārmaiņus uzdevuma nosaukums un tā pieraksts")
    parser.add_argument("--domain", nargs="+", choices=DOMAINS, default=["full"])
    parser.add_argument("--ar", nargs="+", choices=ALGEBRA_IDS, default=["all"])
    parser.add_argument("--policy", nargs="+", choices=_POLICIES, default=["deduction"])
    parser.add_argument("--output", type=Path, help="Jauna JSON datne ar visu mēģinājumu iznākumiem")
    parser.add_argument("--plan", action="store_true", help="Pārbaudīt ievades un parādīt apjomu pirms meklēšanas")
    parser.add_argument("--reviewed-plan", type=Path, help="Fiksēts avotu pārbaudes plāns ar ievadu kontrolsummām")
    parser.add_argument("--search-seconds", type=int, default=15, help="Meklēšanas laika robeža sekundēs")
    parser.add_argument("--cpu-seconds", type=int, default=25, help="Procesu CPU laika robeža sekundēs")
    args = parser.parse_args()
    if min(args.search_seconds, args.cpu_seconds) < 1:
        parser.error("Laika robežām jābūt pozitīvām.")
    budget = None
    if (args.search_seconds, args.cpu_seconds) != (15, 25):
        budget = Budget(time_s=args.search_seconds, load_s=15, cpu_s=args.cpu_seconds, memory_mb=1024)
    try:
        scan_collection(args.dataset, args.output, args.domain, args.ar, args.policy, plan_only=args.plan,
                        reviewed_plan=args.reviewed_plan, budget=budget)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
