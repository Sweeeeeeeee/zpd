"""Test whether ratio matching blocks the direct SAS rule on one archived case."""

import argparse
import inspect
import json
import os
import platform
import signal
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from time import monotonic

from newclid.jgex.problem_builder import JGEXProblemBuilder
from newclid.justifications._index import JustificationError
from newclid.justifications.justification import justify_dependency
from newclid.predicates import predicate_from_construction
from newclid.predicates.equal_ratios import EqRatio
from newclid.problem import PredicateConstruction
from newclid.rule_matching.efficient_statement import eqratio_perms
from newclid.rule_matching.mapping_matcher import FilterMapper, MappingMatcher

from bench.latvia.python_proof_requirements import (
    ARCHIVE,
    CASE,
    RATIO,
    SAS_RATIO,
    SIMILARITY,
    TRACE_RULES,
    TrialTimeout,
    expire,
    source_text,
)
from bench.latvia.scan import write_json
from bench.latvia.scan_plan import ROOT, sha256
from ddar.engine import SkipDegenerateMapper, build_solver, complete_ar_traceback, prepare_rule
from ddar.rule_config import DDARConfig, RULES_BY_ID
from ddar.runner import justification_label

INCLUDED_ANGLE = "eqangle h a h o c b c e"
EXPECTED_MAPPING = dict(zip("ABCPQR", ("a", "h", "o", "b", "c", "e")))
FULL_CONFIG = ROOT / "ddar/configs/domains/full.json"
MODES = {
    "control": (False, True, None),
    "alternendo": (True, True, None),
    "without-r51": (False, False, None),
    "alternendo-without-r51": (True, False, None),
    "similarity-control": (False, True, SIMILARITY),
}


class SASRatioMapper(SkipDegenerateMapper):
    """Index r62 under its original ratio and the alternendo permutation."""

    def mappings(self, rule, points, proof):
        yield from super().mappings(rule, points, proof)
        if rule.id == "r62":
            name, *terms = rule.premises_txt[0].split()
            if name != "eqratio" or len(terms) != 8:
                raise ValueError("Expected r62 to begin with an equal-ratio premise")
            # x/y = u/v iff x/u = y/v, since all four lengths are positive.
            order = (0, 1, 4, 5, 2, 3, 6, 7)
            alternate = " ".join([name, *(terms[i] for i in order)])
            indexed_rule = rule.model_copy(
                update={"premises_txt": (alternate, *rule.premises_txt[1:])}
            )
            # MappingMatcher still checks and applies the original r62.
            yield from super().mappings(indexed_rule, points, proof)


def make_predicate(state, text):
    predicate = predicate_from_construction(PredicateConstruction(string=text), state.symbols.points)
    if predicate is None:
        raise ValueError(f"Invalid diagnostic predicate {text}")
    return predicate


def matcher_probe(state):
    """Check the original and alternate indexes against the same proof state."""
    ratio = make_predicate(state, SAS_RATIO)
    angle = make_predicate(state, INCLUDED_ANGLE)
    similarity = make_predicate(state, SIMILARITY)
    graph = state.graph.hyper_graph
    rule = prepare_rule(RULES_BY_ID["r62"])
    points = [p.name for p in state.symbols.points]
    return {
        "r62_premises": list(rule.premises_txt),
        "ratio_stored_as": str(ratio),
        "ratio_canonical_tokens": list(ratio.to_tokens()),
        "ratio_two_spellings_equal": ratio == make_predicate(state, RATIO),
        "included_angle_stored": angle in graph,
        "ratio_stored": ratio in graph,
        "expected_mapping": EXPECTED_MAPPING,
        "base_mapper_has_expected_mapping": any(
            mapping == EXPECTED_MAPPING for mapping in SkipDegenerateMapper().mappings(rule, points, state)
        ),
        "alternendo_mapper_has_expected_mapping": any(
            mapping == EXPECTED_MAPPING for mapping in SASRatioMapper().mappings(rule, points, state)
        ),
        "target_similarity_justification": (
            justification_label(graph[similarity]) if similarity in graph else None
        ),
    }


def checked_proof(solver):
    """Detect cycles before calling Newclid's proof writer."""
    state = solver.proof_state
    active = []
    done = set()

    def visit(predicate):
        if predicate in done:
            return
        if predicate in active:
            cycle = active[active.index(predicate):] + [predicate]
            raise ValueError("Traceback cycle: " + " -> ".join(map(str, cycle)))
        active.append(predicate)
        dependency = state.justify(predicate)
        for premise in justify_dependency(dependency, state):
            visit(premise)
        active.pop()
        done.add(predicate)

    previous_alarm = signal.signal(signal.SIGALRM, expire)
    signal.alarm(15)
    try:
        complete_ar_traceback(solver)
        for goal in state.goals:
            visit(goal)
        return solver.proof(), None
    except (ValueError, JustificationError) as error:
        return None, str(error)
    except TrialTimeout:
        return None, "Traceback reached its separate 15-second limit"
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous_alarm)


def measure(text, domain, seed, mode, seconds):
    alternendo, midpoint, added = MODES[mode]
    config = DDARConfig.from_json(FULL_CONFIG)
    target = "AO ⟂ BE"
    assumptions = (added,) if added else ()
    if domain == "trace":
        if not set(TRACE_RULES) <= set(config.rule_ids()):
            raise ValueError("A diagnostic rule is missing from the full domain")
        config.enabled_rules = list(TRACE_RULES)
    if domain == "fixture":
        config.enabled_rules = ["r62"]
        config.ar = False
        text = text.split(" ? ")[0] + " ? " + SIMILARITY
        target = "▲AHO ≅ ▲BCE"
        assumptions = (SAS_RATIO, INCLUDED_ANGLE)
    if not midpoint:
        config.disabled_rules.append("r51")
    setup = JGEXProblemBuilder(rng=seed).with_problem_from_txt(text).build()
    if assumptions:
        setup = setup.with_new(new_assumptions=tuple(
            PredicateConstruction(string=assumption) for assumption in assumptions
        ))
    solver = build_solver(setup, config, seed=seed)
    state = solver.proof_state
    if alternendo:
        state._matcher = MappingMatcher(SASRatioMapper())
    if [str(goal) for goal in state.goals] != [target]:
        raise ValueError(f"Expected the goal {target}")
    previous_alarm = signal.signal(signal.SIGALRM, expire)
    started = monotonic()
    signal.alarm(seconds)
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
    proof, proof_error = checked_proof(solver) if solved else (None, None)
    graph = state.graph.hyper_graph
    return {
        "domain": domain,
        "seed": seed,
        "mode": mode,
        "enabled_rule_ids": config.rule_ids(),
        "ar": config.ar,
        "goals": [str(goal) for goal in state.goals],
        "additional_assumptions": list(assumptions),
        "assumptions": [str(assumption) for assumption in setup.assumptions],
        "points": {p.name: [float(p.num.x), float(p.num.y)] for p in setup.points},
        "time_limit_s": seconds,
        "runtime_s": round(elapsed, 3),
        "outcome": outcome,
        "rule_firings": dict(sorted(Counter(
            label for dep in graph.values() if (label := justification_label(dep))
        ).items())),
        "matcher_probe": matcher_probe(state) if outcome != "time_limit" else None,
        "proof": proof,
        "proof_error": proof_error,
    }


def run(output, domain):
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise ValueError("Set PYTHONHASHSEED=0")
    text = source_text()
    inputs = {
        "name": CASE,
        "text": text,
        "historical_record_sha256": sha256(ARCHIVE / "completed/full-deduction.jsonl"),
        "rule_profile_sha256": sha256(FULL_CONFIG),
        "python": platform.python_version(),
        "dependencies": {name: version(name) for name in ("newclid", "numpy", "sympy")},
        "cpu_affinity": sorted(os.sched_getaffinity(0)),
        "nice": os.nice(0),
        "thread_limits": {key: os.environ.get(key) for key in (
            "OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"
        )},
        "source_sha256": {
            name: sha256(path)
            for name, path in (
                ("ddar/engine.py", ROOT / "ddar/engine.py"),
                ("ddar/incidence.py", ROOT / "ddar/incidence.py"),
                ("sas_ratio_matching.py", Path(__file__)),
                ("newclid/predicates/equal_ratios.py", Path(inspect.getfile(EqRatio))),
                ("newclid/rule_matching/efficient_statement.py", Path(inspect.getfile(eqratio_perms))),
                ("newclid/rule_matching/mapping_matcher.py", Path(inspect.getfile(FilterMapper))),
            )
        },
    }
    seeds, modes, seconds = {
        "fixture": ((0,), ("control", "alternendo"), 10),
        "trace": ((0, 1, 2), MODES, 60),
        "full": ((0,), ("control", "alternendo"), 120),
    }[domain]
    for seed in seeds:
        for mode in modes:
            path = output / f"{domain}-{seed}-{mode}.json"
            if path.exists():
                saved = json.loads(path.read_text())
                if saved["inputs"] != inputs or saved["measurement"]["time_limit_s"] != seconds:
                    raise ValueError(f"Recorded trial uses different inputs: {path}")
                continue
            measurement = measure(text, domain, seed, mode, seconds)
            write_json(path, {"inputs": inputs, "measurement": measurement})
            print(path.name, measurement["outcome"], measurement["runtime_s"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("domain", choices=("fixture", "trace", "full"))
    args = parser.parse_args()
    run(args.output, args.domain)
