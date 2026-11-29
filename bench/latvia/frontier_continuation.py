"""Continue identical forked proof states with or without one checked missing application."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
from time import monotonic, sleep

import psutil

from frontier_rule_check import OUTPUT as INSPECTIONS
from mapper_transfer import CPUS, Expired, expire
from native_rule_replay import TRANSFER, selected_cases
from native_trace_frontier import OUT as FRONTIERS
from python_midpoint_control import DOMAIN, digest, frozen_solver, read, write

OUTPUT = DOMAIN / "frontier-continuation"


def timed(thunk, seconds):
    start = monotonic()
    signal.alarm(seconds)
    try:
        value = thunk()
        return value, "returned", round(monotonic() - start, 4)
    except Expired:
        return None, "time_limit", round(monotonic() - start, 4)
    except Exception as error:
        return (
            None,
            f"{type(error).__name__}: {str(error)[:150]}",
            round(monotonic() - start, 4),
        )
    finally:
        signal.alarm(0)


def continue_arm(solver, justification, tag):
    from ddar.engine import complete_ar_traceback
    from newclid.agent.ddarn import DDARN

    state = solver.proof_state
    graph = state.graph.hyper_graph
    before = len(graph)
    applied = False
    if tag == "add":
        applied = state.apply(justification)
        if not applied:
            raise ValueError("The checked target could not be inserted")
    if type(solver.deductive_agent) is not DDARN:
        raise ValueError("Unexpected historical deduction agent")
    solver.deductive_agent = DDARN()
    won, stop, elapsed = timed(solver.run, 60)
    out = dict(
        start_size=before,
        applied=applied,
        target_stored=justification.predicate in graph,
        stop=stop if stop != "returned" else "goal_reached" if won else "saturated",
        elapsed_s=elapsed,
        end_size=len(graph),
        proof=None,
    )
    if won:

        def export():
            complete_ar_traceback(solver)
            return solver.proof()

        out["proof"], out["export_outcome"], out["export_elapsed_s"] = timed(export, 10)
    return out


def isolated_arm(solver, why, tag):
    with tempfile.TemporaryFile(mode="w+t") as stream:
        pid = os.fork()
        if pid == 0:
            try:
                data = continue_arm(solver, why, tag)
            except Exception as error:
                data = dict(arm_error=f"{type(error).__name__}: {str(error)[:160]}")
            stream.write(json.dumps(data))
            stream.flush()
            os._exit(0)
        _, ret = os.waitpid(pid, 0)
        if ret:
            return dict(arm_error=f"child wait status {ret}")
        stream.seek(0)
        return json.load(stream)


def one(name, lane, order, checkout):
    if os.nice(0) < 10:
        os.setpriority(os.PRIO_PROCESS, 0, 10)
    frozen_solver(checkout, "original", dict(read(TRANSFER), cpu_affinity=[CPUS[lane]]))
    from ddar.engine import build_solver, prepare_rule
    from ddar.rule_config import DDARConfig, RULES_BY_ID
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    from newclid.predicates import predicate_from_construction
    from newclid.predicate_types import PredicateArgument
    from newclid.problem import PredicateConstruction
    from newclid.rule_matching.mapping_matcher import MappingMatcher

    prior = read(INSPECTIONS / "records" / (name + ".json"))["result"]
    step = read(FRONTIERS / "records" / (name + ".json"))["result"]["steps"][
        prior["step"]
    ]
    assignment = {
        k: PredicateArgument(v) for k, v in prior["check"]["valid"]["mapping"].items()
    }

    class Provided:
        def mappings(self, *_, **__):
            yield assignment

    solver = build_solver(
        JGEXProblemBuilder(rng=0)
        .with_problem_from_txt(selected_cases()[name]["text"])
        .build(),
        DDARConfig.from_json(checkout / "ddar/configs/domains/full.json"),
        seed=0,
    )
    signal.signal(signal.SIGALRM, expire)
    won, stop, elapsed = timed(solver.run, 60)
    state = solver.proof_state
    target = predicate_from_construction(
        PredicateConstruction(string=step["expression"]), state.symbols.points
    )
    rule = prepare_rule(RULES_BY_ID[prior["rule"]])
    graph = state.graph.hyper_graph
    data = dict(
        initial=stop if stop != "returned" else "goal_reached" if won else "saturated",
        initial_s=elapsed,
        initial_size=len(graph),
        rule=prior["rule"],
        target=str(target),
        arms={},
    )
    if target in graph:
        return dict(data, status="already_stored")
    derived, check_status, _ = timed(
        lambda: MappingMatcher(Provided()).match_theorem(rule, state), 15
    )
    matches = [why for why in (derived or []) if why.predicate == target]
    if not matches or target in graph:
        return dict(
            data,
            status="target_cached_in_check"
            if target in graph
            else check_status
            if check_status != "returned"
            else "not_returned",
        )
    if len(matches) != 1:
        raise ValueError("Ambiguous supplied rule justification")
    (why,) = matches
    data.update(
        status="paired", pre_fork_size=len(graph), premises=list(map(str, why.premises))
    )
    for tag in order:
        data["arms"][tag] = isolated_arm(solver, why, tag)
        if (
            len(graph) != data["pre_fork_size"]
            or target in graph
            or data["arms"][tag].get("start_size") != len(graph)
        ):
            raise ValueError(
                f"Fork isolation failed for {tag}: {data['arms'][tag].get('arm_error')}"
            )
    return data


def measure(cmd, checkout):
    with tempfile.TemporaryFile(mode="w+t") as stream:
        proc = subprocess.Popen(
            cmd, cwd=checkout, stdout=stream, start_new_session=True
        )
        parent = psutil.Process(proc.pid)
        start = monotonic()
        peak = 0
        stopped = None
        while proc.poll() is None:
            try:
                peak = max(
                    peak,
                    sum(
                        p.memory_info().rss
                        for p in [parent, *parent.children(recursive=True)]
                    ),
                )
            except psutil.NoSuchProcess:
                continue
            if peak > 2048 * 1024**2 or monotonic() - start > 240:
                stopped = (
                    "watchdog_memory" if peak > 2048 * 1024**2 else "watchdog_wall"
                )
                os.killpg(proc.pid, signal.SIGKILL)
                break
            sleep(0.15)
        proc.wait()
        if stopped:
            return dict(status=stopped, arms={}), peak
        if proc.returncode:
            raise ValueError("Continuation worker failed")
        stream.seek(0)
        return json.loads(stream.readlines()[-1]), peak


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lane", type=int, choices=(0, 1))
    parser.add_argument("--checkout", type=Path)
    parser.add_argument("--one")
    parser.add_argument("--reverse", action="store_true")
    parser.add_argument("--until", type=datetime.fromisoformat)
    args = parser.parse_args()
    if args.one:
        print(
            json.dumps(
                one(
                    args.one,
                    args.lane,
                    ["add", "control"] if args.reverse else ["control", "add"],
                    args.checkout.resolve(),
                ),
                ensure_ascii=False,
            )
        )
        return
    eligible = [
        n
        for n, v in read(INSPECTIONS / "summary.json")["cases"].items()
        if v["status"] == "valid_mapping_omitted_by_matcher"
    ]
    if len(eligible) != 18:
        raise ValueError("The frozen eligibility list changed")
    cases = {}
    for i, name in enumerate(eligible):
        lane = i % 2
        if args.lane is not None and args.lane != lane:
            continue
        path = OUTPUT / "records" / (name + ".json")
        inp = dict(
            case=name,
            cpu=CPUS[lane],
            order=["add", "control"] if i % 2 else ["control", "add"],
            base_sha256=digest(INSPECTIONS / "records" / (name + ".json")),
            code_sha256=digest(Path(__file__)),
            protocol_sha256=digest(OUTPUT / "protocol.md"),
        )
        if not path.exists() and args.lane is not None:
            if not args.until or args.until.utcoffset() is None:
                raise ValueError("A timezone-aware cutoff is required")
            if datetime.now(timezone.utc) >= args.until:
                return
            checkout = args.checkout.resolve()
            cmd = [
                sys.executable,
                str(Path(__file__).resolve()),
                "--lane",
                str(lane),
                "--one",
                name,
                "--checkout",
                str(checkout),
            ]
            if i % 2:
                cmd.append("--reverse")
            result, peak = measure(cmd, checkout)
            write(
                path, dict(inputs=inp, result=result, peak_mib=round(peak / 1024**2, 2))
            )
        if not path.exists():
            cases[name] = dict(status="unmeasured")
            continue
        row = read(path)
        if row["inputs"] != inp:
            raise ValueError(path)
        r = row["result"]
        cases[name] = dict(
            status=r["status"],
            arms={
                k: dict(stop=v.get("stop"), transcript=bool(v.get("proof")))
                for k, v in r["arms"].items()
            },
            sha256=digest(path),
        )
        if args.lane is not None:
            print(name, cases[name], flush=True)
    if args.lane is None:
        write(
            OUTPUT / "summary.json",
            dict(
                cases=cases, counts=dict(Counter(r["status"] for r in cases.values()))
            ),
        )


if __name__ == "__main__":
    main()
