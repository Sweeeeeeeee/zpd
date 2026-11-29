"""Inspect the ancestry of goals reached only after the longer omission experiment."""
import argparse
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import time

import psutil

import long_budget_extraction as graphs
import persistent_long_omissions as long_trials
import persistent_timeouts as profiles
from original_input_stages import cases, classify
from python_midpoint_control import DOMAIN, REPO, digest, read, write

OUTPUT = DOMAIN / "omission-extraction"
DRIVER = Path(__file__).resolve()


def worker(name, rule, checkout):
    sys.path.insert(0, str(checkout))
    from ddar.rule_config import DDARConfig
    original_rules = DDARConfig.rules

    def omit(config):
        rules = original_rules(config)
        kept = [r for r in rules if r.id != rule]
        if len(kept) != len(rules) - 1:
            raise ValueError("Omission rule absent or duplicated")
        return kept

    DDARConfig.rules = omit
    return graphs.capture(name, checkout)


def measure(name, rule, checkout):
    command = [sys.executable,str(DRIVER),"--one",name,"--rule",rule,"--checkout",str(checkout)]
    with tempfile.TemporaryFile(mode="w+t") as out:
        process = subprocess.Popen(command, cwd=checkout, stdout=out, start_new_session=True)
        monitor = psutil.Process(process.pid)
        start = time.monotonic()
        peak = 0
        while process.poll() is None:
            try:
                peak = max(peak, sum(p.memory_info().rss for p in [monitor, *monitor.children(recursive=True)]))
            except psutil.NoSuchProcess:
                continue
            if peak > 2048 * 1024**2 or time.monotonic() - start > 660:
                os.killpg(process.pid,signal.SIGKILL)
                process.wait()
                return dict(outcome="watchdog_memory" if peak > 2048*1024**2 else "watchdog_wall"), peak
            time.sleep(.2)
        if process.returncode:
            raise RuntimeError(f"Graph capture failed for {name}")
        out.seek(0)
        return json.loads(out.readlines()[-1]), peak


def run(checkout):
    sys.path.append(str(REPO))
    from bench.latvia import restore_historical_algebra as restoration
    short=read(profiles.OUTPUT/"summary.json")["cases"]
    originals={name: row for name, _, row in cases()}
    fingerprints=dict(driver=digest(DRIVER), protocol=digest(OUTPUT/"protocol.md"), graph_driver=digest(Path(graphs.__file__)),
                      observer=digest(Path(graphs.observer.__file__)), restoration=digest(Path(restoration.__file__)),
                      profile=digest(profiles.OUTPUT/"summary.json"), long_driver=digest(Path(long_trials.__file__)))
    rows={}
    pending={name for name, row in short.items() if row["target"]}
    stop=time.monotonic()+5400
    while pending:
        progressed=False
        for name in sorted(pending):
            prior=long_trials.OUTPUT/"records"/name/"omitted.json"
            if not prior.is_file():
                continue
            progressed=True
            pending.remove(name)
            arm=read(prior)
            rule=short[name]["target"]
            if (arm["inputs"]["arm"] != "omit-"+rule or arm["inputs"]["original_sha256"] != originals[name]["formalization_sha256"]
                    or arm["inputs"]["driver"]!=fingerprints["long_driver"]):
                raise ValueError(f"Changed omitted arm for {name}")
            if not (classify(arm)==("wall_time_limit","extract_proof_dependencies") and any(e.get("goal_check") for e in arm["events"])):
                continue
            expected=dict(**fingerprints, name=name, rule=rule, reference_sha256=digest(prior),
                          original_sha256=originals[name]["formalization_sha256"], cpu=graphs.CPU)
            path=OUTPUT/"records"/(name+".json")
            if checkout and not path.exists():
                graph, peak=measure(name,rule,checkout)
                proof=restoration.restore(graph) if graph.get("extraction")=="complete" else None
                if proof is not None:
                    restoration.verify_equations(proof)
                write(path,dict(inputs=expected,result=graph,reconstruction=proof,peak_mib=round(peak/1024**2,2)))
            saved=read(path)
            if saved["inputs"]!=expected:
                raise ValueError(f"Changed goal graph inputs for {name}")
            graph=saved["result"];proof=saved["reconstruction"]
            if graph.get("extraction")=="complete":
                if proof != restoration.restore(graph):raise ValueError(f"Changed reconstruction at {path}")
                restoration.verify_equations(proof)
            rows[name]=dict(outcome=graph["outcome"],graph=graph.get("extraction"),cycles=len(graph.get("cycles",[])),
                            all_goals=bool(proof and proof["goals"] and all(proof["goals"].values())),sha256=digest(path))
            print(name,rows[name],flush=True)
        if pending and not progressed:
            if not checkout or time.monotonic()>stop:raise ValueError(f"Long omission arms missing for {sorted(pending)}")
            time.sleep(5)
    rows=dict(sorted(rows.items()))
    write(OUTPUT/"summary.json",dict(inputs=fingerprints,cases=rows))
    lines=["# Goal graphs after a single-rule omission","",
           "The ordinary 600-second omitted-rule run reached the goal before timing out in extraction on every selected figure. Fresh diagnostic runs yielded the following results. [Selection and limits](protocol.md) · [Ordinary omission results](../persistent-long-omissions/) · [Record hashes](summary.json)","",
           "| Original figure | Deduction | Graph capture | Cyclic components | All goals reconstructed |","|---|---|---|---:|---|"]
    for name,row in rows.items():
        lines.append(f"| [{name.removeprefix('latvia/')}](records/{name}.json) | {row['outcome']} | {row['graph'] or 'unavailable'} | {row['cycles']} | {'yes' if row['all_goals'] else 'no'} |")
    (OUTPUT/"README.md").write_text("\n".join(lines)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkout",type=Path);p.add_argument("--one");p.add_argument("--rule")
    args=p.parse_args()
    if args.one:
        if not args.checkout or not args.rule or not re.fullmatch(r"r\d+",args.rule):p.error("Provide the selected rule and archive")
        print(json.dumps(worker(args.one,args.rule,args.checkout.resolve()),ensure_ascii=False))
    else:
        run(args.checkout.resolve() if args.checkout else None)
