"""Run the two live scanner policies on a single user-supplied JGEX problem."""

from __future__ import annotations

import json
import re
from dataclasses import asdict

from bench.scanner_certificate import goal_certificate
from bench.scanner_replay import replay
from pipeline.solve import ROOT, Budget, SolveResult, solve


_POINT = re.compile(r"[a-z][a-z0-9_]{0,11}")
_NUMBER = re.compile(r"-?[0-9]{1,6}(?:o|(?:pi)?/[1-9][0-9]{0,5})?")
_GOAL_ARITY = {
    "coll": 3, "midp": 3, "para": 4, "perp": 4, "cong": 4,
    "circle": 4, "cyclic": 4, "simtri": 6, "simtrir": 6,
    "contri": 6, "contrir": 6, "eqangle": 8, "eqratio": 8,
}
_POLICIES = ("deduction", "one_point")
DOMAINS = ("full", "circles", "no_similarity")


def _validate_operation(expression: str, new_points: list[str], existing: set[str]) -> str:
    # Use Newclid's installed construction signatures, including the output order
    # for operations that introduce several points in one clause.
    from newclid.jgex.constructions import ALL_JGEX_CONSTRUCTIONS_BY_NAME

    tokens = expression.split()
    if not tokens:
        raise ValueError("A construction is missing after '=' or ','.")
    op, *args = tokens
    definition = ALL_JGEX_CONSTRUCTIONS_BY_NAME.get(op)
    if definition is None:
        raise ValueError(f"Unknown Newclid construction '{op}'.")
    if len(args) != len(definition.args):
        raise ValueError(f"'{op}' expects {len(definition.args)} arguments.")
    mapping = dict(zip(definition.args, args))
    if [mapping[p] for p in definition.output_points] != new_points:
        raise ValueError(f"The points declared on the left must match the outputs of '{op}' in order.")
    for p in definition.input_points:
        if mapping[p] not in existing:
            raise ValueError(f"'{op}' uses undefined point '{mapping[p]}'.")
    for var in set(mapping).difference(definition.input_points, definition.output_points):
        if not _NUMBER.fullmatch(mapping[var]):
            raise ValueError(f"'{op}' expects a numerical argument in place of '{mapping[var]}'.")
    return " ".join(tokens)


def validate_problem(construction: str) -> str:
    """Validate and normalize a one-goal construction without running proof search."""
    if not isinstance(construction, str) or not construction.strip() or len(construction) > 5000:
        raise ValueError("Enter a JGEX construction of 1 to 5,000 characters.")
    if not re.fullmatch(r"[a-zA-Z0-9_ /?,;=\t\r\n-]+", construction):
        raise ValueError("Use JGEX point names, constructions, numerical literals and one goal.")
    if construction.count("?") != 1:
        raise ValueError("Separate the construction from one goal with '?'.")
    setup, goal = construction.lower().split("?")
    clauses = setup.strip().removesuffix(";").split(";")
    if len(clauses) > 32:
        raise ValueError("The live solver accepts up to 32 construction clauses.")
    normalized = []
    existing: set[str] = set()
    for clause in clauses:
        if clause.count("=") != 1:
            raise ValueError("Each clause must declare its new points before '='.")
        lhs, rhs = clause.split("=")
        declared = lhs.split()
        if not declared or any(not _POINT.fullmatch(p) for p in declared):
            raise ValueError("Use point names of up to 12 letters, digits or underscores starting with a letter.")
        if len(set(declared)) != len(declared) or existing.intersection(declared):
            raise ValueError("Each point may be declared only once.")
        if len(existing) + len(declared) > 32:
            raise ValueError("The live solver accepts up to 32 original points.")
        operations = [_validate_operation(expr, declared, existing) for expr in rhs.split(",")]
        normalized.append(" ".join(declared) + " = " + ", ".join(operations))
        existing.update(declared)

    tokens = goal.split()
    if not tokens or tokens[0] not in _GOAL_ARITY:
        raise ValueError("Use one supported goal: " + ", ".join(_GOAL_ARITY) + ".")
    op, *args = tokens
    if len(args) != _GOAL_ARITY[op]:
        raise ValueError(f"'{op}' expects {_GOAL_ARITY[op]} point names for a single goal.")
    for p in args:
        if p not in existing:
            raise ValueError(f"The goal uses undefined point '{p}'.")
    if op in ("para", "perp", "cong", "eqangle", "eqratio"):
        if any(a == b for a, b in zip(args[::2], args[1::2])):
            raise ValueError("Each line or segment in the goal needs two distinct endpoints.")
    if op in ("simtri", "simtrir", "contri", "contrir"):
        if len(set(args[:3])) != 3 or len(set(args[3:])) != 3:
            raise ValueError("Each triangle in the goal needs three distinct vertices.")
    goal = " ".join(tokens)
    from newclid.problem import PredicateConstruction

    try:
        PredicateConstruction.from_str(goal)
    except ValueError as exc:
        raise ValueError("The goal has invalid or degenerate arguments.") from exc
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


def scan_problem(construction: str, policy: str = "deduction", domain: str = "full", ar: bool = True) -> dict:
    """Return one bounded live pipeline result. Invalid requests raise ValueError."""
    if policy not in _POLICIES:
        raise ValueError("Choose the 'deduction' or 'one_point' search policy.")
    if domain not in DOMAINS or not isinstance(ar, bool):
        raise ValueError("Choose a supported rule domain and a Boolean algebra setting.")
    problem = validate_problem(construction)
    # Inherit the selected research rule set and its heuristic ordering. The
    # interactive policies only change the permitted breadth, depth and resources.
    domain_file = domain + ("" if ar else "_no_ar") + ".json"
    config = json.loads((ROOT / "pipeline/configs/domains" / domain_file).read_text())
    rules = json.loads((ROOT / config["tools"]["ddar"]["options"]["config"]).read_text())
    one_point = policy == "one_point"
    depth, candidates = (1, 4) if one_point else (0, 0)
    config["tools"]["heuristics"]["enabled"] = one_point
    config["tools"]["heuristics"]["options"]["max_candidates"] = candidates
    config["search"].update(max_depth=depth, branching=candidates, max_ddar_calls=1 + candidates)
    budget = Budget(time_s=15, load_s=15, cpu_s=25, memory_mb=1024)
    observed = {}
    result = solve(problem, config, budget, observations=observed)
    status, reason = _outcome(result)
    certificate = goal_certificate(problem)
    step_check = {"status": "unchecked", "reason": "No transcript was returned."}
    if status == "transcript":
        if result.aux:
            step_check["reason"] = "Automatic auxiliary constructions need a separate existence and step check."
        elif certificate["status"] != "verified":
            step_check["reason"] = "A coordinate certificate for the original figure is required for this replay."
        else:
            step_check = replay(problem, result.proof, rules["enabled_rules"])
    verified = step_check["status"] == "verified"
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
        "original_figure": observed.get("original_figure"),
        "independently_verified": verified, "within_easy_limits": easy, "aux": result.aux,
        "goal_certificate": certificate, "transcript_check": step_check,
        "rules_in_proof": result.rules_in_proof if result.proof else None,
        "rules_fired": result.rules_fired if has_record and status != "goal_without_transcript" else None,
        "depth": result.depth if has_record else None, "ddar_calls": result.ddar_calls if has_record else None,
        "wall_time": result.wall_time, "load_time": result.load_time, "cpu_time": result.cpu_time,
        "peak_memory_mb": result.peak_memory_mb, "rule_set": domain, "ar": ar,
        "seed": config["tools"]["ddar"]["options"]["seed"],
        "limits": {**asdict(budget), "max_depth": depth, "branching": candidates, "max_ddar_calls": 1 + candidates},
    }
