"""Find the first unavailable native inference in a captured original Python proof state."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
from time import monotonic, sleep
import unicodedata
import psutil

from native_rule_replay import TRANSFER, selected_cases
from python_midpoint_control import DOMAIN, digest, frozen_solver, read, sha, write

OUT = DOMAIN / "native-trace-frontier"
STEP = re.compile(r"^(\d+)\. \| (.*?) =\((.*?)\)> (.+) \[(\d+)\]$")
POINT = r"[A-Z][0-9]*"
SEGMENT = rf"(?:{POINT}){{2}}"


def native_result(name, selected):
    if selected["augmented"]:
        path = DOMAIN / read(TRANSFER)["cases"][name]["native_record"]
        record = read(path)
        if "cells" in record:
            res = next(
                v
                for arm, v in record["cells"].items()
                if v["solved"] and record["inputs"]["texts"][arm] == selected["text"]
            )
        else:
            res = record["result"]
            if record["problem"] != selected["text"]:
                raise ValueError("Native proof uses a different supplied construction")
    else:
        path = DOMAIN / "yuclid-followup/records" / (name + ".json")
        res = read(path)["result"]
    if digest(path) != selected["native_record_sha256"]:
        raise ValueError("Changed native proof")
    return res["proof"]


def translate(text, rule):
    s = unicodedata.normalize("NFKC", text)
    pts = [a.lower() for a in re.findall(POINT, s)]
    if s.startswith("∠("):
        op = "eqangle"
    elif s.startswith("▲"):
        if "Reverse" in rule:
            op = "simtrir"
        elif "Direct" in rule:
            op = "simtri"
        else:
            raise ValueError(f"Missing orientation {s} from {rule}")
    elif "are collinear" in s:
        op = "coll"
    elif "are cyclic" in s:
        op = "cyclic"
    elif "is the midpoint" in s:
        op = "midp"
    elif " ∥ " in s:
        op = "para"
    elif " ⟂ " in s:
        op = "perp"
    elif ":" in s:
        if const := re.search(r" = (\d+/\d+)$", s):
            op = "rconst"
            pts.append(const.group(1))
        else:
            op = "eqratio"
    elif " = " in s:
        op = "cong"
    else:
        raise ValueError(s)
    return " ".join([op, *pts])


def transcript(proof):
    steps = []
    for line in proof.split("# Proof:")[1].split("# Appendix")[0].splitlines():
        if not line.strip():
            continue
        match = STEP.fullmatch(line)
        if not match:
            raise ValueError(line)
        index, lhs, rule, goal, label = match.groups()
        if index != f"{len(steps):03}" or int(label) != len(steps):
            raise ValueError("Unexpected native proof numbering")
        refs = re.findall(r"\[([CN]?\d+)\]", lhs)
        parents = [int(x) for x in refs if x.isdigit()]
        if any(i >= len(steps) for i in parents):
            raise ValueError("Native proof cites a later step")
        steps.append(
            dict(
                step=int(index),
                rule=rule,
                goal=goal,
                expression=translate(goal, rule),
                parents=parents,
                initial_refs=[x for x in refs if not x.isdigit()],
            )
        )
    return steps


class TrialExpired(Exception):
    pass


def expire(*_):
    raise TrialExpired()


def one(name, lane, checkout):
    case = selected_cases()[name]
    plan = dict(read(TRANSFER), cpu_affinity=[5 + 4 * lane])
    if os.nice(0) < plan["nice"]:
        os.setpriority(os.PRIO_PROCESS, 0, plan["nice"])
    frozen_solver(checkout, "original", plan)
    from newclid.deductors.deductor_interface import check_from_deductors
    from newclid.jgex.problem_builder import JGEXProblemBuilder
    from newclid.predicates import predicate_from_construction
    from newclid.problem import PredicateConstruction
    from ddar.engine import build_solver
    from ddar.rule_config import DDARConfig
    from ddar.runner import justification_label

    body = native_result(name, case)
    steps = transcript(body)
    setup = JGEXProblemBuilder(rng=0).with_problem_from_txt(case["text"]).build()
    solver = build_solver(
        setup, DDARConfig.from_json(checkout / "ddar/configs/domains/full.json"), seed=0
    )
    state = solver.proof_state
    signal.signal(signal.SIGALRM, expire)
    signal.alarm(60)
    now = monotonic()
    message = None
    try:
        outcome = "goal_reached" if solver.run() else "saturated"
    except TrialExpired:
        outcome = "time_limit"
    except Exception as e:
        outcome = "engine_exception"
        message = f"{type(e).__name__}: {str(e)[:140]}"
    finally:
        signal.alarm(0)
    duration = monotonic() - now
    graph = state.graph.hyper_graph
    initial_size = len(graph)
    for step in steps:
        fact = predicate_from_construction(
            PredicateConstruction(string=step["expression"]), state.symbols.points
        )
        if fact is None:
            raise ValueError(f"Invalid translated predicate {step}")
        stored = fact in graph
        numeric = bool(fact.check_numerical())
        direct = fact.check(state) if not stored and numeric else None
        avail = (
            stored
            or numeric
            and (
                check_from_deductors(fact, state.deductors, state.symbols)
                if direct is None
                else direct
            )
        )
        step.update(
            python_numerical=numeric,
            stored=stored,
            available=bool(avail),
            python_spelling=str(fact),
            stored_rule=justification_label(graph[fact]) if stored else None,
        )
    if len(graph) != initial_size:
        raise ValueError("Inspection changed the captured graph")
    return dict(
        outcome=outcome,
        exception=message,
        elapsed_s=round(duration, 3),
        graph_size=initial_size,
        steps=steps,
        initially_incompatible=[s["step"] for s in steps if not s["python_numerical"]],
        frontier=[
            s["step"]
            for s in steps
            if s["python_numerical"]
            and not s["available"]
            and all(steps[i]["available"] for i in s["parents"])
        ],
        all_available=all(s["available"] for s in steps),
        reached_goals=[str(g) for g in state.goals if g in graph],
    )


def measure(lane, checkout):
    cases = selected_cases()
    for i, (name, case) in enumerate(cases.items()):
        if i % 2 != lane:
            continue
        path = OUT / "records" / (name + ".json")
        inputs = dict(
            name=name,
            cpu=5 + 4 * lane,
            native_record_sha256=case["native_record_sha256"],
            original_manifest_sha256=read(TRANSFER)["source_manifests_sha256"][
                "original"
            ],
            problem_sha256=sha(case["text"].encode()),
            native_proof_sha256=sha(native_result(name, case).encode()),
            protocol_sha256=digest(OUT / "protocol.md"),
            augmented=case["augmented"],
        )
        if path.exists():
            if read(path)["inputs"] != inputs:
                raise ValueError(path)
            continue
        cmd = [
            sys.executable,
            str(Path(__file__).resolve()),
            "--lane",
            str(lane),
            "--checkout",
            str(checkout),
            "--one",
            name,
        ]
        with tempfile.TemporaryFile(mode="w+t") as capture:
            proc = subprocess.Popen(
                cmd, cwd=checkout, stdout=capture, text=True, start_new_session=True
            )
            parent = psutil.Process(proc.pid)
            started = monotonic()
            peak = 0
            stop = None
            while proc.poll() is None:
                try:
                    rss = sum(
                        p.memory_info().rss
                        for p in [parent, *parent.children(recursive=True)]
                        if p.is_running()
                    )
                except psutil.NoSuchProcess:
                    continue
                peak = max(peak, rss)
                if peak > 2048 * 1024**2 or monotonic() - started > 125:
                    stop = (
                        "watchdog_memory" if peak > 2048 * 1024**2 else "watchdog_wall"
                    )
                    os.killpg(proc.pid, signal.SIGKILL)
                    break
                sleep(0.1)
            proc.wait()
            capture.seek(0)
            output = capture.read()
        if stop:
            result = dict(outcome=stop, steps=[])
        elif proc.returncode:
            raise ValueError(f"State collection failed for {name}")
        else:
            result = json.loads(output.splitlines()[-1])
        write(
            path, dict(inputs=inputs, result=result, peak_mib=round(peak / 1024**2, 2))
        )
        print(
            name, result["outcome"], (result.get("frontier") or [None])[0], flush=True
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lane", type=int, choices=(0, 1))
    parser.add_argument("--checkout", type=Path)
    parser.add_argument("--one")
    args = parser.parse_args()
    if args.one:
        print(
            json.dumps(
                one(args.one, args.lane, args.checkout.resolve()), ensure_ascii=False
            )
        )
    elif args.lane is not None:
        measure(args.lane, args.checkout.resolve())
    else:
        results = {}
        for name, case in selected_cases().items():
            path = OUT / "records" / (name + ".json")
            data = read(path)
            if data["inputs"]["native_record_sha256"] != case["native_record_sha256"]:
                raise ValueError(name)
            result = data["result"]
            front = result.get("frontier", [])
            result_line = result["steps"][front[0]] if front else None
            results[name] = dict(
                outcome=result["outcome"],
                available=sum(s["available"] for s in result["steps"]),
                steps=len(result["steps"]),
                first=result_line,
                record_sha256=digest(path),
            )
        write(
            OUT / "summary.json",
            dict(
                cases=results,
                outcomes=dict(Counter(r["outcome"] for r in results.values())),
            ),
        )


if __name__ == "__main__":
    main()
