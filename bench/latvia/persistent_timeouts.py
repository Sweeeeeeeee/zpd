"""Profile rule activity and test a single rule omission on persistent original timeouts."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import signal
import sys

import historical_stage_timing
from native_rule_replay import TRANSFER
from original_budget_pairs import OUTPUT as BUDGET
from original_input_stages import cases, classify
from python_midpoint_control import DOMAIN, digest, frozen_solver, read, write

OUTPUT = DOMAIN / "persistent-timeouts"
CPUS = (7, 11)
DRIVER = Path(__file__).resolve()


def child(output, events):
    sys.path.insert(0, str(Path.cwd()))
    from ddar.rule_config import DDARConfig

    mode = os.environ["ZPD_RULE_ACTIVITY_ARM"]
    if mode.startswith("omit-"):
        target = mode.removeprefix("omit-")
        original = DDARConfig.rules

        def configured_rules(config):
            rules = original(config)
            retained = [rule for rule in rules if rule.id != target]
            if len(retained) != len(rules) - 1:
                raise ValueError(f"Rule {target} is absent or repeated")
            return retained
        DDARConfig.rules = configured_rules

    # The observer opens a new file prior to the first tick. Append samples on
    # a separate path so the observer's buffered descriptor cannot overwrite them.
    if mode == "profile":
        sample_path = events.with_suffix(".samples")
        def tick(sig, frame):
            with sample_path.open("a") as stream:
                location = frame.f_globals.get("__name__", "") + "." + frame.f_code.co_name
                rid = None
                while frame is not None:
                    module = frame.f_globals.get("__name__", "")
                    if module.startswith(("newclid.", "ddar.")):
                        value = getattr(frame.f_locals.get("rule"), "id", None)
                        if isinstance(value, str) and re.fullmatch(r"r\d+", value):
                            rid = value
                            break
                    frame = frame.f_back
                stream.write(json.dumps([location, rid])+"\n")
        signal.signal(signal.SIGALRM, tick)
        signal.setitimer(signal.ITIMER_REAL, .5, .5)
    historical_stage_timing.observe(output, events)


def measure(arm, checkout, text, config, solve):
    from dataclasses import asdict
    import subprocess
    import tempfile
    from unittest.mock import patch
    launch = subprocess.Popen
    with tempfile.TemporaryDirectory() as temp:
        events = Path(temp) / "events.jsonl"
        def traced(argv, **kwargs):
            if argv[1:4] != ["-m", "pipeline.solve", "--_child"] or Path(kwargs["cwd"]) != checkout:
                raise ValueError("Unexpected solver entry point")
            env = dict(kwargs.pop("env", os.environ), ZPD_RULE_ACTIVITY_ARM=arm)
            return launch([argv[0], str(DRIVER), "--child", argv[4], "--events", str(events)], env=env, **kwargs)
        with patch.object(subprocess, "Popen", traced):
            result = asdict(solve(text, config))
        log = [json.loads(l) for l in events.read_text().splitlines()]
        sample_path = events.with_suffix(".samples")
        samples = [json.loads(l) for l in sample_path.read_text().splitlines()] if sample_path.exists() else []
    if result["solved"] != bool(result["proof"]):
        raise ValueError("Success flag and transcript disagree")
    return dict(result=result, events=log, samples=samples)


def select_rule(samples):
    counts = Counter(rule for _, rule in samples if rule is not None)
    return next((rule for rule in sorted(counts, key=lambda key: (-counts[key], key)) if counts[rule] >= 5), None)


def run(lane, checkout):
    source = BUDGET / "summary.json"
    cohort = {name: row["arms"]["1-600"] for name,row in read(source)["cases"].items()
              if row["arms"]["1-600"]["stage"] == "deduction" and row["arms"]["1-600"]["outcome"] == "wall_time_limit"}
    originals = {name:(text, row) for name,text,row in cases()}
    inputs = dict(source=digest(source), protocol=digest(OUTPUT/"protocol.md"), driver=digest(DRIVER),
                  observer=digest(Path(historical_stage_timing.__file__)), plan=digest(TRANSFER))
    if checkout:
        os.sched_setaffinity(0, {CPUS[lane]})
        os.setpriority(os.PRIO_PROCESS, 0, 10)
        config, solve = frozen_solver(checkout, "original", dict(read(TRANSFER), cpu_affinity=[CPUS[lane]]))
    rows = {}
    for index, (name, source_arm) in enumerate(sorted(cohort.items())):
        if lane is not None and index % len(CPUS) != lane:
            continue
        text, archived = originals[name]
        if digest(BUDGET/"records"/name/"1-600.json") != source_arm["sha256"]:
            raise ValueError(f"Changed reference for {name}")

        def arm(label, mode):
            path = OUTPUT/"records"/name/(label+".json")
            expected = dict(**inputs, name=name, cpu=CPUS[index%2], arm=mode, original_sha256=archived["formalization_sha256"],
                            source_arm=source_arm["sha256"])
            if checkout and not path.exists():
                write(path, dict(inputs=expected, **measure(mode, checkout, text, config, solve)))
            obj = read(path)
            if obj["inputs"] != expected or bool(obj["result"]["proof"]) != obj["result"]["solved"]:
                raise ValueError(f"Changed measurement at {path}")
            return obj

        profile = arm("profile", "profile")
        samples = profile["samples"]
        if not samples:
            raise ValueError(f"No samples collected for {name}")
        target = select_rule(samples)
        counts = Counter(rule for _,rule in samples if rule)
        functions = Counter(f for f,_ in samples)
        row = dict(samples=len(samples), named_rule_samples=sum(counts.values()), target=target,
                   rule_counts=dict(counts), functions=dict(functions.most_common()), comparison={})
        if target:
            order = [("full","full"), ("omit","omit-"+target)]
            if index % 2:
                order.reverse()
            for rep in (1,2):
                if rep==2:
                    if row["comparison"]["1-full"]["solved"] or not row["comparison"]["1-omit"]["solved"]:
                        break
                    order.reverse()
                for label, mode in order:
                    key=f"{rep}-{label}"
                    result = arm(key, mode)
                    outcome, stage = classify(result)
                    row["comparison"][key] = dict(solved=result["result"]["solved"],outcome=outcome,stage=stage,
                                                  sha256=digest(OUTPUT/"records"/name/(key+".json")))
        rows[name] = row
        print(name, target, row["comparison"],flush=True)
    if lane is not None:
        return
    write(OUTPUT/"summary.json",dict(inputs=inputs,cases=rows))
    lines=["# Rule activity on persistent deduction timeouts","",
           "All entries timed out in deduction even at 600 seconds in the source experiment. A new 60-second profile selected the most frequently sampled eligible rule. Both subsequent 60-second arms ran without sampling. [Protocol](protocol.md) · [Machine-readable counts](summary.json)","",
           "| Contest entry | Samples | Selected rule (samples) | Full rules | Omit selected rule |","|---|---:|---|---|---|"]
    for name,r in rows.items():
        comp=r["comparison"]
        def outcome(arm):
            if arm not in comp: return "—"
            return comp[arm]["outcome"]+" / "+comp[arm]["stage"]
        target = f"{r['target']} ({r['rule_counts'][r['target']]})" if r["target"] else "none"
        lines.append(f"| [{name.removeprefix('latvia/')}](records/{name}/) | {r['samples']} | {target} | {outcome('1-full')} | {outcome('1-omit')} |")
    (OUTPUT/"README.md").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--child");p.add_argument("--events",type=Path)
    p.add_argument("--checkout",type=Path);p.add_argument("--lane",type=int,choices=(0,1))
    args=p.parse_args()
    if args.child:
        child(args.child,args.events)
    elif args.checkout is not None and args.lane is None:
        p.error("--checkout requires --lane")
    else:
        run(args.lane,args.checkout.resolve() if args.checkout else None)
