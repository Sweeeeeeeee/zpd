"""Check the 22 historical positive geometry IDs using two independent methods."""

import argparse
from collections import Counter
from dataclasses import asdict
import json
import signal

from bench.latvia.exact_coordinates import check
from bench.latvia.printed_ar_audit import audit
from bench.latvia.python_midpoint_control import ARCHIVE, DOMAIN, REPO, digest, read, sha, write
from bench.latvia.translation_status import problem_line
from bench.latvia.yuclid_followup import BUDGET, CONFIG, runtime, solve

OUTPUT = DOMAIN / "positive-crosscheck"


def cases():
    rows = {}
    for path in sorted(ARCHIVE.glob("*.jsonl")):
        for item in map(json.loads, path.read_text().splitlines()):
            if not item["solved"]:
                continue
            name = item["name"]
            text = problem_line(
                REPO / "problems/latvia/geometry_translated" / (name.removeprefix("latvia/") + ".txt")
            )
            arms = rows.setdefault(name, {"root": text})
            additions = [c for offer in item["aux"] for c in offer["clauses"]]
            if additions:
                a, b = text.split("?")
                arm = a.strip() + "; " + "; ".join(additions) + " ? " + b.strip()
                arms[sha(arm.encode())[:12]] = arm
    frozen = read(ARCHIVE / "original-inputs.json")["problems"]
    if len(rows) != 22 or any(sha(a["root"].encode()) != frozen[n] for n, a in rows.items()):
        raise ValueError("Unexpected positive cohort or root")
    return dict(sorted(rows.items()))


class CaseTimeout(Exception):
    pass


def expire(*_):
    raise CaseTimeout()


def run(mode):
    records = {}
    environment = runtime() if mode == "native" else {}
    for n, arms in cases().items():
        for arm, text in arms.items():
            if mode == "exact" and arm != "root":
                continue
            path = OUTPUT / mode / n / (arm + ".json")
            inputs = dict(
                name=n,
                arm=arm,
                formalization_sha256=sha(text.encode()),
                mode=mode,
                runtime=environment,
                protocol_sha256=digest(OUTPUT / "protocol.md"),
                algorithm_sha256=digest(
                    REPO / ("bench/latvia/exact_coordinates.py" if mode == "exact" else "ddar/runner.py")
                ),
            )
            if path.exists():
                r = read(path)
                if r["inputs"] != inputs:
                    raise ValueError(path)
            else:
                if mode == "exact":
                    old = signal.signal(signal.SIGALRM, expire)
                    signal.alarm(120)
                    try:
                        outcome = check(text)
                    except CaseTimeout:
                        outcome = {"outcome": "symbolic time limit (120s)"}
                    finally:
                        signal.alarm(0)
                        signal.signal(signal.SIGALRM, old)
                    r = dict(inputs=inputs, result=outcome)
                else:
                    result = asdict(solve(text, CONFIG, BUDGET))
                    if result["solved"] != bool(result["proof"]):
                        raise ValueError(path)
                    r = dict(
                        inputs=inputs,
                        result=result,
                        ar_steps=audit(result["proof"]) if result["solved"] else [],
                    )
                write(path, r)
            val = r["result"]
            status = val["outcome"] if mode == "exact" else val["failure_reason"] or "proved"
            records.setdefault(n, {})[arm] = dict(outcome=status, sha256=digest(path))
            print(mode, n, arm, status, flush=True)
    write(
        OUTPUT / (mode + ".json"),
        dict(
            records=records,
            counts=dict(Counter(r["outcome"] for row in records.values() for r in row.values())),
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("exact", "native"))
    run(parser.parse_args().mode)
