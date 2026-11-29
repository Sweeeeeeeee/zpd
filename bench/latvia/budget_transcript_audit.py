"""Check the printed algebra appendices of the replicated longer-budget recoveries."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import platform

import sympy
from bench.latvia.ar_audit import audit_proof


def sha(data):
    return hashlib.sha256(data).hexdigest()


def examine(study):
    summary_path = study / "summary.json"
    summary = json.loads(summary_path.read_bytes())
    cases = {}
    for name in sorted(summary["reproduced"]):
        case = summary["cases"][name]
        copies = {}
        distinct = {}
        for repeat in (1, 2):
            if case["arms"][f"{repeat}-60"]["transcript"]:
                raise ValueError(f"Short arm also returned a transcript for {name}")
            key = f"{repeat}-600"
            path = study / "records" / name / (key + ".json")
            data = path.read_bytes()
            if sha(data) != case["arms"][key]["sha256"]:
                raise ValueError(f"Record digest mismatch for {path}")
            record = json.loads(data)
            result = record["result"]
            inputs = record["inputs"]
            if (not result["solved"] or not result["proof"] or
                    (inputs["name"], inputs["repeat"], inputs["seconds"]) != (name, repeat, 600)):
                raise ValueError(f"Ineligible record {path}")
            proof_hash = sha(result["proof"].encode())
            copies[key] = {"record_sha256": sha(data), "proof_sha256": proof_hash}
            steps = audit_proof(dict(result, name=name))
            if proof_hash in distinct and distinct[proof_hash] != steps:
                raise ValueError(f"Identical proof has different appendix judgments: {name}")
            distinct[proof_hash] = steps
        cases[name] = {"copies": copies, "distinct_proofs": distinct}
    counts = Counter(row["outcome"] for case in cases.values()
                     for steps in case["distinct_proofs"].values() for row in steps)
    return {"study_summary_sha256": sha(summary_path.read_bytes()), "platform": platform.machine(),
            "python": platform.python_version(), "sympy": sympy.__version__, "counts": counts, "cases": cases}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    print(json.dumps(examine(parser.parse_args().study), ensure_ascii=False, indent=2))
