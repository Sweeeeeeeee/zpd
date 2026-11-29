"""Reconstruct the seed-0 Python proof after checking two circular reasons."""

import argparse
import json
import os
import signal
from pathlib import Path

from newclid.deductors.deductor_interface import ARDeduction
from newclid.jgex.problem_builder import JGEXProblemBuilder
from newclid.justifications.justification import Assumption, DirectConsequence, justify_dependency
from newclid.rule_matching.mapping_matcher import MappingMatcher

from bench.latvia.sas_ratio_matching import (
    FULL_CONFIG,
    SASRatioMapper,
    TRACE_RULES,
    checked_proof,
    expire,
    make_predicate,
    source_text,
)
from bench.latvia.scan import write_json
from bench.latvia.scan_plan import sha256
from ddar.engine import build_solver
from ddar.rule_config import DDARConfig


def reconstruct(original_path):
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise ValueError("Set PYTHONHASHSEED=0")
    original = json.loads(original_path.read_text())
    trial = original["measurement"]
    text = source_text()
    if original["inputs"]["text"] != text or (
        trial["domain"], trial["seed"], trial["mode"], trial["outcome"]
    ) != ("trace", 0, "alternendo", "proved"):
        raise ValueError("Expected the measured seed-0 alternendo record")
    config = DDARConfig.from_json(FULL_CONFIG)
    config.enabled_rules = list(TRACE_RULES)
    setup = JGEXProblemBuilder(rng=0).with_problem_from_txt(text).build()
    solver = build_solver(setup, config, seed=0)
    state = solver.proof_state
    state._matcher = MappingMatcher(SASRatioMapper())
    previous_alarm = signal.signal(signal.SIGALRM, expire)
    signal.alarm(trial["time_limit_s"])
    try:
        if not solver.run():
            raise ValueError("The measured goal check did not reproduce")
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous_alarm)
    proof, error = checked_proof(solver)
    if proof is not None or error != trial["proof_error"]:
        raise ValueError("The measured traceback issue did not reproduce")

    graph = state.graph.hyper_graph
    collinear = make_predicate(state, "coll a c e")
    perpendicular = make_predicate(state, "perp a c e h")
    if not all(isinstance(graph.get(fact), Assumption) for fact in (collinear, perpendicular)):
        raise ValueError("The frozen input must directly supply the common line and perpendicularity")
    replacements = []
    for spelling, distinct_spelling in (("perp c e e h", "diff c e"), ("perp a e e h", "diff a e")):
        fact = make_predicate(state, spelling)
        distinct = make_predicate(state, distinct_spelling)
        old_reason = graph.get(fact)
        if not isinstance(old_reason, ARDeduction):
            raise ValueError(f"Expected an AR reason for {fact}")
        previous_premises = justify_dependency(old_reason, state)
        if fact not in previous_premises or not distinct.check_numerical():
            raise ValueError(f"Expected a circular reason for two distinct points on AC: {fact}")
        new_premises = (collinear, perpendicular, distinct)
        graph[fact] = DirectConsequence(predicate=fact, premises=new_premises)
        replacements.append({
            "fact": str(fact),
            "previous_premises": list(map(str, previous_premises)),
            "reconstructed_premises": list(map(str, new_premises)),
        })
    proof, error = checked_proof(solver)
    if error or "AO ⟂ BE : Proved" not in proof or "(r62 SAS" not in proof:
        raise ValueError(f"Expected an acyclic goal transcript using r62. {error}")
    return {
        "measured_record_sha256": sha256(original_path),
        "reconstruction_source_sha256": sha256(Path(__file__)),
        "reproduced_traceback_error": trial["proof_error"],
        "replacements": replacements,
        "reconstructed_proof": proof,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original_record", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write_json(args.output, reconstruct(args.original_record))
