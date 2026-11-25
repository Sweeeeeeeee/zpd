"""Inspect an archived Python saturation and supply one exact intermediate ratio."""

import argparse
import hashlib
import json
import os
import platform
import signal
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from time import monotonic

from newclid.deductors.deductor_interface import check_from_deductors
from newclid.jgex.problem_builder import JGEXProblemBuilder
from newclid.predicates import predicate_from_construction
from newclid.problem import PredicateConstruction
from newclid.rule_matching.mapping_matcher import FilterMapper

from bench.latvia.paired_ar import records
from bench.latvia.scan import write_json
from bench.latvia.scan_plan import ROOT, sha256
from bench.latvia.translation_status import problem_line
from ddar.engine import SkipDegenerateMapper, build_solver, complete_ar_traceback
from ddar.rule_config import DDARConfig, RULES_BY_ID
from ddar.runner import justification_label

CASE = "latvia/national/2017-18_68/grade11/p2"
ARCHIVE = ROOT / "results/latvia-domains"
RATIO = "eqratio a h b c h o c e"
SAS_RATIO = "eqratio h a h o c b c e"
SIMILARITY = "simtri a h o b c e"
ALTITUDE = "perp a h b c"
TRACE_RULES = ("r11", "r34", "r51", "r52", "r53", "r56", "r62", "r63", "r82")
CHECKS = (
    "rconst h b b c 1/2",
    "rconst h c b c 1/2",
    "rconst h o e h 1/2",
    "cong b h h c",
    "eqratio a b a c b h c h",
    "eqratio a b a c a h a h",
    ALTITUDE,
    "eqangle a b a h a h a c",
    "eqangle a h h o b c c e",
    "eqratio a h b h e h c e",
    RATIO,
    "simtri a h o b c e",
    "eqangle a o h o b e c e",
    "perp a o b e",
)


def source_text():
    path = ROOT / "problems/latvia/geometry_translated" / (CASE.removeprefix("latvia/") + ".txt")
    text = problem_line(path)
    archived = json.loads((ARCHIVE / "completed/original-inputs.json").read_text())
    if not text or hashlib.sha256(text.encode()).hexdigest() != archived["problems"][CASE]:
        raise ValueError("Study formalization differs from the frozen scan")
    return text


def compare_labels():
    directory = ARCHIVE / "yuclid-followup"
    names = [r["name"] for r in json.loads((directory / "summary.json").read_text())["rows"]
             if r["outcome"] == "proved"]
    rules = {name: set(DDARConfig.from_json(ROOT / f"ddar/configs/domains/{name}.json").rule_ids())
             for name in ("full", "no_similarity", "circles")}
    labels = set()
    rows = []
    for name in names:
        path = directory / "records" / (name + ".json")
        result = json.loads(path.read_text())["result"]
        if not result["solved"] or not result["proof"]:
            raise ValueError(f"Missing the archived diagnostic proof for {name}")
        used = set(result["rules_in_proof"])
        printed = {label for label in used if label.startswith("r")}
        labels.update(printed)
        rows.append({"name": name, "ar": sorted(s for s in used if s.startswith("AR:")),
                     "missing_by_domain": {domain: sorted(printed - enabled) for domain, enabled in rules.items()},
                     "proof_record_sha256": sha256(path)})
    return {"rows": rows, "distinct_rule_labels": sorted(labels),
            "all_labels_present": {domain: sum(not r["missing_by_domain"][domain] for r in rows)
                                   for domain in rules},
            "proofs_citing_ar": sum(bool(r["ar"]) for r in rows)}


def midpoint_mapping_probe():
    text = "a b = segment a b; m = midpoint m a b ? cong a m b m"
    setup = JGEXProblemBuilder(rng=0).with_problem_from_txt(text).build()
    config = DDARConfig(engine="python", enabled_rules=["r51"], ar=False)
    state = build_solver(setup, config, seed=0).proof_state
    points = [p.name for p in setup.points]
    rule = RULES_BY_ID["r51"]
    ordinary = list(FilterMapper().mappings(rule, points, state))
    filtered = list(SkipDegenerateMapper().mappings(rule, points, state))
    variables = {var for branch in rule.conclusions for var in branch.variables}
    return {"input": text, "engine_sha256": sha256(ROOT / "ddar/engine.py"),
            "rule_premises": list(rule.premises_txt), "rule_conclusions": list(rule.conclusions_txt),
            "ordinary_mappings": sorted(ordinary, key=lambda row: tuple(sorted(row.items()))),
            "filtered_mappings": sorted(filtered, key=lambda row: tuple(sorted(row.items()))),
            "unbound_tokens_in_conclusion": sorted(variables - set.intersection(*(set(m) for m in ordinary)))}


class TrialTimeout(Exception):
    pass


def expire(_signal, _frame):
    raise TrialTimeout()


def measure(domain, text, added):
    rule_path = ROOT / f"ddar/configs/domains/{'full' if domain == 'trace_labels' else domain}.json"
    config = DDARConfig.from_json(rule_path)
    if config.engine != "python" or not config.ar:
        raise ValueError("Expected the archived Python AR-on domain")
    if domain == "trace_labels":
        if not set(TRACE_RULES) <= set(config.rule_ids()):
            raise ValueError("A trace rule is absent from the selected full domain")
        config.enabled_rules = list(TRACE_RULES)
    setup = JGEXProblemBuilder(rng=0).with_problem_from_txt(text).build()
    if added:
        setup = setup.with_new(new_assumptions=(PredicateConstruction(string=added),))
    solver = build_solver(setup, config, seed=0)
    previous_alarm = signal.signal(signal.SIGALRM, expire)
    started = monotonic()
    signal.alarm(60)
    try:
        solved = solver.run()
        outcome = "proved" if solved else "deduction_finished"
    except TrialTimeout:
        solved = False
        outcome = "time_limit"
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous_alarm)
    elapsed = monotonic() - started
    state = solver.proof_state
    complete_ar_traceback(solver)
    graph = state.graph.hyper_graph
    graph_size = len(graph)
    fired = Counter(label for dep in graph.values() if (label := justification_label(dep)))
    facts = []
    for spelling in CHECKS if outcome != "time_limit" else ():
        fact = predicate_from_construction(PredicateConstruction(string=spelling), state.symbols.points)
        if fact is None:
            raise ValueError(f"Invalid diagnostic fact {spelling}")
        numerical = bool(fact.check_numerical())
        stored = fact in graph
        direct = fact.check(state) if numerical and not stored else None
        on_demand = stored or numerical and (
            check_from_deductors(fact, state.deductors, state.symbols) if direct is None else direct
        )
        facts.append({"input": spelling, "printed": str(fact), "numerically_true": numerical,
                      "stored": stored, "available_on_demand": bool(on_demand)})
    return {"domain": domain, "source_rule_config_sha256": sha256(rule_path), "seed": 0,
            "enabled_rule_ids": config.rule_ids(), "ar": config.ar, "engine": config.engine,
            "added_assumption": added, "solved": solved, "outcome": outcome, "runtime_s": round(elapsed, 3),
            "points": {p.name: [float(p.num.x), float(p.num.y)] for p in setup.points},
            "graph_size": graph_size, "rules_fired": dict(sorted(fired.items())), "facts": facts,
            "proof": solver.proof() if solved else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--domain", choices=("circles", "full", "trace_labels"))
    parser.add_argument("--probe-midpoint-rule", action="store_true")
    fact = parser.add_mutually_exclusive_group()
    fact.add_argument("--add-ratio", action="store_const", dest="fact", const=RATIO)
    fact.add_argument("--add-sas-ratio", action="store_const", dest="fact", const=SAS_RATIO)
    fact.add_argument("--add-similarity", action="store_const", dest="fact", const=SIMILARITY)
    fact.add_argument("--add-altitude", action="store_const", dest="fact", const=ALTITUDE)
    args = parser.parse_args()
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise ValueError("Set PYTHONHASHSEED=0")
    if args.probe_midpoint_rule:
        output = midpoint_mapping_probe()
    elif args.domain is None:
        output = compare_labels()
    else:
        text = source_text()
        archived_domain = "full" if args.domain == "trace_labels" else args.domain
        archived_path = ARCHIVE / "completed" / f"{archived_domain}-deduction.jsonl"
        original = records(archived_path, f"{archived_domain}-deduction")[CASE]
        output = {"name": CASE, "text": text, "archived_jsonl_sha256": sha256(archived_path),
                  "archived_domain": archived_domain,
                  "archived_outcome": original["failure_reason"], "archived_wall_time_s": original["wall_time"],
                  "runtime": {"python": platform.python_version(), "newclid": version("newclid"),
                              "numpy": version("numpy"), "sympy": version("sympy"),
                              "cpu_affinity": sorted(os.sched_getaffinity(0)), "nice": os.nice(0),
                              "solver_sha256": {source: sha256(ROOT / source) for source in
                                                ("ddar/engine.py", "ddar/incidence.py")}},
                  "solver_measurement": measure(args.domain, text, args.fact)}
    write_json(args.output, output)
    print(args.output, flush=True)


if __name__ == "__main__":
    main()
