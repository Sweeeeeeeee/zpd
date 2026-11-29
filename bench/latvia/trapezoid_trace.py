"""Probe a native proof's intermediate statements in the 2007–08 trapezoid."""

import argparse
from collections import Counter
import os
import signal
from time import monotonic

from newclid.deductors.deductor_interface import check_from_deductors
from newclid.jgex.problem_builder import JGEXProblemBuilder
from newclid.problem import PredicateConstruction
from bench.latvia.python_proof_requirements import TrialTimeout, expire
from bench.latvia.sas_ratio_matching import make_predicate, checked_proof
from bench.latvia.python_midpoint_control import DOMAIN, REPO, digest, read, write
from ddar.engine import build_solver
from ddar.rule_config import DDARConfig
from ddar.runner import justification_label

NATIVE = DOMAIN / "yuclid-source-intersections/latvia/school/2007-08_58/grade11/p3/0.json"
OUTPUT = DOMAIN / "trapezoid-trace"
# Number is the zero-based step in the saved positive-control transcript.
STEPS = [
    "para b k d k",
    "eqangle a d d k b c b k",
    "para c k a k",
    "eqangle a k d k c k b k",
    "simtri a d k c b k",
    "eqratio a d a k b c c k",
    "para a e b e",
    "para e m c e",
    "eqangle a e e m b e c e",
    "para a m a d",
    "eqangle a m e m b c c e",
    "simtri a e m b e c",
    "eqratio a e a m b e b c",
    "eqratio a e b e e m c e",
    "eqratio a k c k d k b k",
    "para a d d m",
    "para d m e k",
    "eqratio b k c e d k e m",
    "cong a m a d",
    "midp a d m",
    "para c h c e",
    "para c h e h",
    "para e m e h",
    "coll e h m",
    "para h m e h",
    "perp d h h m",
    "cong a d a h",
]


def probe(text, config, added, budget, seed):
    setup = JGEXProblemBuilder(rng=seed).with_problem_from_txt(text).build()
    if added:
        setup = setup.with_new(new_assumptions=tuple(PredicateConstruction(string=STEPS[i]) for i in added))
    solver = build_solver(setup, config, seed=seed)
    state = solver.proof_state
    start = monotonic()
    previous = signal.signal(signal.SIGALRM, expire)
    signal.alarm(budget)
    try:
        outcome = "solved" if solver.run() else "saturated"
    except TrialTimeout:
        outcome = "time_limit"
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)
    elapsed = monotonic() - start
    proof, proof_error = checked_proof(solver) if outcome == "solved" else (None, None)
    graph = state.graph.hyper_graph
    saved_graph = dict(graph)
    facts = []
    for i, line in enumerate(STEPS):
        predicate = make_predicate(state, line)
        stored = predicate in saved_graph
        numeric = bool(predicate.check_numerical())
        direct = predicate.check(state) if numeric and not stored else None
        on_demand = (
            stored
            or numeric
            and (
                check_from_deductors(predicate, state.deductors, state.symbols) if direct is None else direct
            )
        )
        facts.append(
            dict(
                step=i,
                text=line,
                numerically_true=numeric,
                stored=stored,
                available=bool(on_demand),
                justification=justification_label(saved_graph[predicate]) if stored else None,
            )
        )
    if not all(f["numerically_true"] for f in facts):
        raise ValueError("A transcript step disagrees with the drawing")
    return dict(
        outcome=outcome,
        runtime_s=round(elapsed, 3),
        proof=proof,
        proof_error=proof_error,
        graph_size=len(saved_graph),
        rule_counts=dict(Counter(justification_label(d) or "other" for d in saved_graph.values())),
        facts=facts,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rules", choices=("trace", "full", "downstream"))
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--seconds", type=int, default=180)
    parser.add_argument("--supply", type=int, nargs="*", default=[])
    args = parser.parse_args()
    if os.getenv("PYTHONHASHSEED") != "0" or sorted(set(args.supply)) != args.supply:
        raise ValueError("Use the fixed hash seed and distinct sorted step numbers")
    native = read(NATIVE)
    cfg = DDARConfig.from_json(REPO / "ddar/configs/domains/full.json")
    rules = native["cells"]["m"]["rules_in_proof"]
    if args.rules == "trace":
        cfg.enabled_rules = [r for r in cfg.rule_ids() if r in rules]
    if args.rules == "downstream":
        cfg.enabled_rules = ["r19", "r28", "r54", "r82"]
    text = native["inputs"]["texts"]["m"]
    inputs = dict(
        native_sha256=digest(NATIVE),
        engine_sha256=digest(REPO / "ddar/engine.py"),
        seed=args.seed,
        seconds=args.seconds,
        problem=text,
        rule_ids=cfg.rule_ids(),
        supplied_native_steps=args.supply,
        affinity=sorted(os.sched_getaffinity(0)),
        nice=os.nice(0),
    )
    tag = "_".join(map(str, args.supply)) or "none"
    path = OUTPUT / f"{args.rules}-{args.seed}-{args.seconds}-{tag}.json"
    if path.exists():
        if read(path)["inputs"] != inputs:
            raise ValueError(path)
        return
    row = probe(text, cfg, args.supply, args.seconds, args.seed)
    write(path, dict(inputs=inputs, result=row))
    print(
        path.name,
        row["outcome"],
        bool(row["proof"]),
        [f["step"] for f in row["facts"] if not f["available"]],
        flush=True,
    )


if __name__ == "__main__":
    main()
