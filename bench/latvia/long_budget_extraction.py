"""Inspect every original input reaching proof extraction only in the longer study."""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

import psutil

import historical_trace_cycles as observer
from original_budget_pairs import OUTPUT as BUDGET
from original_input_stages import cases
from python_midpoint_control import DOMAIN, REPO, digest, read, write

OUTPUT = DOMAIN / "long-budget-extraction"
CPU = 5


def capture(name, checkout):
    original = next(text for key, text, _ in cases() if key == name)
    os.sched_setaffinity(0, {CPU})

    class DiagnosticTimers:
        SIGALRM = signal.SIGALRM
        signal = staticmethod(signal.signal)

        @staticmethod
        def alarm(seconds):
            return signal.alarm(600 if seconds == 60 else seconds)

    with patch.object(observer, "signal", DiagnosticTimers), patch.object(
        observer, "selected_cases", return_value={name: {"text": original}}
    ):
        return observer.one(0, name, checkout)


def measure(name, checkout):
    command = [sys.executable, str(Path(__file__).resolve()), "--checkout", str(checkout), "--one", name]
    with tempfile.TemporaryFile(mode="w+t") as output:
        proc = subprocess.Popen(command, cwd=checkout, stdout=output, start_new_session=True)
        monitor = psutil.Process(proc.pid)
        start = time.monotonic()
        peak = 0
        while proc.poll() is None:
            try:
                peak = max(peak, sum(p.memory_info().rss for p in [monitor, *monitor.children(recursive=True)]))
            except psutil.NoSuchProcess:
                continue
            if peak > 2048 * 1024**2 or time.monotonic() - start > 660:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
                return {"outcome": "watchdog_memory" if peak > 2048*1024**2 else "watchdog_wall"}, peak
            time.sleep(.2)
        if proc.returncode:
            raise RuntimeError(f"Graph worker failed for {name}")
        output.seek(0)
        return json.loads(output.readlines()[-1]), peak


def run(checkout):
    sys.path.append(str(REPO))
    from bench.latvia import restore_historical_algebra as restoration

    budget_path = BUDGET / "summary.json"
    population = read(budget_path)["cases"]
    originals = {key: data for key, _, data in cases()}
    selected = {key: row["arms"]["1-600"] for key, row in population.items()
                if row["arms"]["1-600"]["stage"] == "extract_proof_dependencies"
                and row["arms"]["1-600"]["outcome"] == "wall_time_limit"}
    fingerprints = {str(p.relative_to(REPO)): digest(p) for p in (
        budget_path, OUTPUT/"protocol.md", Path(__file__).resolve(), Path(observer.__file__),
        Path(restoration.__file__), observer.TRANSFER)}
    rows = {}
    for name, arm in sorted(selected.items()):
        arm_path = BUDGET/"records"/name/"1-600.json"
        if digest(arm_path) != arm["sha256"]:
            raise ValueError(f"Source changed at {arm_path}")
        inputs = dict(name=name, source=fingerprints, prior_sha256=arm["sha256"], cpu=CPU,
                      original_sha256=originals[name]["formalization_sha256"])
        path = OUTPUT/"records"/(name+".json")
        if checkout and not path.exists():
            graph, peak = measure(name, checkout)
            proof = restoration.restore(graph) if graph.get("extraction") == "complete" else None
            if proof:
                restoration.verify_equations(proof)
            write(path, dict(inputs=inputs, result=graph, reconstruction=proof, peak_mib=round(peak/1024**2, 2)))
        record = read(path)
        if record["inputs"] != inputs:
            raise ValueError(f"Changed inputs for {name}")
        graph = record["result"]
        proof = record["reconstruction"]
        if graph.get("extraction") == "complete":
            if proof != restoration.restore(graph):
                raise ValueError(f"Reconstruction differs for {name}")
            restoration.verify_equations(proof)
        rows[name] = dict(outcome=graph["outcome"], extraction=graph.get("extraction"),
                          cycles=len(graph.get("cycles", [])), all_goals=bool(proof and proof["goals"] and all(proof["goals"].values())),
                          sha256=digest(path))
        print(name, rows[name], flush=True)
    write(OUTPUT/"summary.json", dict(inputs=fingerprints, cases=rows))
    lines = ["# Original figures reaching extraction at 600 seconds", "",
             "The longer-budget experiment selected every original figure that reached proof extraction and timed out at 600 seconds. The diagnostic examines goal ancestry in a fresh run. [Protocol](protocol.md) · [Source experiment](../original-budget-pairs/) · [Record hashes](summary.json)", "",
             "| Contest entry | Deduction | Graph | Cyclic components | All goals reconstructed |", "|---|---|---|---:|---|"]
    for name, row in rows.items():
        lines.append(f"| [{name.removeprefix('latvia/')}](records/{name}.json) | {row['outcome']} | {row['extraction'] or 'unavailable'} | {row['cycles']} | {'yes' if row['all_goals'] else 'no'} |")
    (OUTPUT/"README.md").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path)
    parser.add_argument("--one")
    args = parser.parse_args()
    if args.one:
        print(json.dumps(capture(args.one, args.checkout.resolve()), ensure_ascii=False))
    else:
        run(args.checkout.resolve() if args.checkout else None)
