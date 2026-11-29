"""Match the remote appendix judgments to the proof body and its construction context."""
import argparse
import json
from pathlib import Path

from bench.latvia.printed_ar_audit import audit
from bench.latvia.printed_ar_context import result_for
from bench.latvia.python_midpoint_control import DOMAIN, REPO, digest, read, sha
from bench.latvia.translation_status import problem_line


def contextualize(appendix):
    study = DOMAIN / "original-budget-pairs"
    if digest(study/"summary.json") != appendix["study_summary_sha256"]:
        raise ValueError("The remote audit used a different study summary")
    rows = {}
    for name, case in appendix["cases"].items():
        text = problem_line(REPO/"problems/latvia/geometry_translated"/(name.removeprefix("latvia/")+".txt"))
        by_hash = {}
        for arm, source in case["copies"].items():
            record_path = study/"records"/name/(arm+".json")
            record = read(record_path)
            if digest(record_path) != source["record_sha256"] or sha(text.encode()) != record["inputs"]["original_sha256"]:
                raise ValueError(f"Input mismatch for {name}")
            proof = record["result"]["proof"]
            key = sha(proof.encode())
            if key != source["proof_sha256"]:
                raise ValueError(f"Transcript mismatch for {name}")
            if key in by_hash:
                continue
            direct = audit(proof)
            for body, entry in zip(direct, case["distinct_proofs"][key], strict=True):
                if (body["step"], body["goal"], body["premises"]) != (entry["step"], entry["goal"], entry["premises"]):
                    raise ValueError(f"Body and appendix disagree for {name}")
                if body["status"].startswith("certified") != (entry["outcome"] == "follows"):
                    raise ValueError(f"Checkers disagree for {name}")
            by_hash[key] = dict(direct=direct, context=result_for(text, proof, direct))
        rows[name] = by_hash
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("appendix_audit", type=Path)
    print(json.dumps(contextualize(read(parser.parse_args().appendix_audit)),ensure_ascii=False,indent=2))
