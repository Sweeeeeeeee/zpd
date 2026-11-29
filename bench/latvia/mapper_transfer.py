"""Measure the midpoint and SAS substitution changes on all eligible native traces."""
import argparse
from collections import Counter
from itertools import product
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
from time import monotonic, sleep

import psutil

from native_rule_replay import OUTPUT as PRIMARY, TRANSFER, selected_cases
from python_midpoint_control import DOMAIN, digest, frozen_solver, read, write

OUTPUT = DOMAIN / "mapper-transfer"
CPUS = (7, 11)


def design():
    selected = []
    for name, data in selected_cases().items():
        reference = PRIMARY / "records" / name / "restricted.json"
        rules = read(reference)["inputs"]["enabled_rules"]
        if "r51" in rules or "r62" in rules:
            arms = list(product((False, True) if "r51" in rules else (False,),
                                (False, True) if "r62" in rules else (False,)))
            if len(selected) % 2:
                arms.reverse()
            selected.append((name, data, reference, rules, arms))
    return selected


def arm_tag(midpoint, sas):
    return {(False, False): "control", (True, False): "midpoint",
            (False, True): "sas", (True, True): "both"}[midpoint, sas]


class Expired(Exception):
    pass


def expire(*_):
    raise Expired()


def one(name, arm, lane, checkout):
    _, data, _, rules, arms = next(row for row in design() if row[0] == name)
    midpoint, sas = next(flags for flags in arms if arm_tag(*flags) == arm)
    plan = dict(read(TRANSFER), cpu_affinity=[CPUS[lane]])
    if os.nice(0) < plan["nice"]:
        os.setpriority(os.PRIO_PROCESS, 0, plan["nice"])
    frozen_solver(checkout, "revised", plan)
    from ddar import engine
    from ddar.rule_config import DDARConfig
    from ddar.runner import justification_label
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    from newclid.predicate_types import PredicateArgument
    from newclid.predicates._index import PredicateType
    from newclid.problem import PredicateConstruction
    from newclid.rule_matching.mapping_matcher import FilterMapper

    class TrialMapper(engine.SkipDegenerateMapper):
        def mappings(self, rule, points, proof):
            if midpoint and rule.id == "r51":
                for mapping in FilterMapper.mappings(self, rule, points, proof):
                    bound = dict(mapping, **{"1/2": PredicateArgument("1/2")})
                    try:
                        for part in rule.premises + rule.conclusions:
                            PredicateConstruction.from_predicate_type_and_args(
                                PredicateType(part.name), tuple(bound[v] for v in part.variables))
                    except (KeyError, ValueError):
                        continue
                    yield bound
                return
            yield from super().mappings(rule, points, proof)
            if sas and rule.id == "r62":
                name, *terms = rule.premises_txt[0].split()
                if name != "eqratio" or len(terms) != 8:
                    raise ValueError("Unexpected direct-SAS rule")
                perm = (0, 1, 4, 5, 2, 3, 6, 7)
                alternate = " ".join([name, *(terms[i] for i in perm)])
                indexed = rule.model_copy(update={"premises_txt": (alternate, *rule.premises_txt[1:])})
                yield from super().mappings(indexed, points, proof)

    if midpoint or sas:
        engine.SkipDegenerateMapper = TrialMapper
    cfg = DDARConfig.from_json(checkout / "ddar/configs/domains/full.json")
    cfg.enabled_rules = rules
    setup = JGEXProblemBuilder(rng=0).with_problem_from_txt(data["text"]).build()
    solver = engine.build_solver(setup, cfg, seed=0)
    state = solver.proof_state
    signal.signal(signal.SIGALRM, expire)
    started = monotonic()
    signal.alarm(60)
    error = proof = None
    try:
        outcome = "goal_reached" if solver.run() else "saturated"
    except Expired:
        outcome = "time_limit"
    except Exception as exc:
        outcome = "engine_exception"
        error = f"{type(exc).__name__}: {str(exc)[:200]}"
    finally:
        signal.alarm(0)
    elapsed = round(monotonic() - started, 4)
    if outcome == "goal_reached":
        signal.alarm(15)
        try:
            engine.complete_ar_traceback(solver)
            proof = solver.proof()
        except Exception as exc:
            error = f"{type(exc).__name__}: {str(exc)[:240]}"
        finally:
            signal.alarm(0)
    graph = state.graph.hyper_graph
    facts = {rule: sorted(str(p) for p, j in graph.items() if justification_label(j) == rule)
             for rule in ("r51", "r62")}
    return dict(outcome=outcome, error=error, proof=proof, elapsed_s=elapsed,
                graph_size=len(graph), facts=facts)


def measure(cmd, checkout):
    with tempfile.TemporaryFile(mode="w+t") as output:
        proc = subprocess.Popen(cmd, cwd=checkout, stdout=output, start_new_session=True)
        parent = psutil.Process(proc.pid)
        started = monotonic()
        peak = 0
        stopped = None
        while proc.poll() is None:
            try:
                peak = max(peak, sum(p.memory_info().rss for p in [parent, *parent.children(recursive=True)]))
            except psutil.NoSuchProcess:
                continue
            if peak > 2048 * 1024**2 or monotonic() - started > 125:
                stopped = "watchdog_memory" if peak > 2048 * 1024**2 else "watchdog_wall"
                os.killpg(proc.pid, signal.SIGKILL)
                break
            sleep(0.1)
        proc.wait()
        if stopped:
            return {"outcome": stopped, "proof": None, "facts": {}}, peak
        if proc.returncode:
            raise ValueError("Mapper diagnostic process failed")
        output.seek(0)
        return json.loads(output.readlines()[-1]), peak


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lane", type=int, choices=(0, 1))
    parser.add_argument("--checkout", type=Path)
    parser.add_argument("--one")
    parser.add_argument("--arm")
    args = parser.parse_args()
    if args.one:
        print(json.dumps(one(args.one, args.arm, args.lane, args.checkout.resolve()), ensure_ascii=False))
        return
    cases = {}
    for index, (name, _, reference, rules, arms) in enumerate(design()):
        lane = index % 2
        if args.lane is not None and lane != args.lane:
            continue
        cases[name] = {}
        for flags in arms:
            arm = arm_tag(*flags)
            path = OUTPUT / "records" / name / (arm + ".json")
            inputs = dict(name=name, arm=arm, cpu=CPUS[lane], rule_ids=rules,
                          reference_sha256=digest(reference), protocol_sha256=digest(OUTPUT / "protocol.md"),
                          historical_manifest_sha256=read(TRANSFER)["source_manifests_sha256"]["revised"],
                          code_sha256=digest(Path(__file__)))
            if args.lane is not None and not path.exists():
                checkout = args.checkout.resolve()
                cmd = [sys.executable, str(Path(__file__).resolve()), "--lane", str(lane), "--checkout",
                       str(checkout), "--one", name, "--arm", arm]
                result, peak = measure(cmd, checkout)
                write(path, dict(inputs=inputs, result=result, peak_mib=round(peak / 1024**2, 2)))
                print(name, arm, result["outcome"], flush=True)
            obj = read(path)
            if obj["inputs"] != inputs:
                raise ValueError(path)
            result = obj["result"]
            cases[name][arm] = dict(outcome=result["outcome"], transcript=bool(result["proof"]),
                                    facts={r: len(v) for r, v in result["facts"].items()}, sha256=digest(path))
    if args.lane is None:
        outcomes = Counter(v["outcome"] for row in cases.values() for v in row.values())
        write(OUTPUT / "summary.json", dict(outcomes=dict(outcomes), cases=cases))


if __name__ == "__main__":
    main()
