"""Recheck the JGEXDiv recovery comparison without repeating the search."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from bench.latvia.scan import ROOT, write_json
from bench.scanner_jgexdiv import BUDGET, EXPECTED_BLOB, load_cases, summarize
from bench.scanner_replay import replay
from bench.scanner_trace_audit import audit
from ddar.domains import domain_config


def verify(source, report):
    raw = report.read_bytes()
    data = json.loads(raw)
    policies = ("deduction", "recovery")
    rules = domain_config("full", "all")["enabled_rules"]
    if (data["dataset_blob"] != EXPECTED_BLOB or tuple(data["policies"]) != policies
            or data["budget"] != vars(BUDGET) or data["recovery_seconds"] != 3
            or data["seed"] != 0 or data["rule_set"] != "full" or data["ar_mode"] != "all"
            or data["enabled_rules"] != rules):
        raise ValueError("Unexpected sample or search configuration")
    for path, digest in data["source_sha256"].items():
        if sha256((ROOT / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Different source for {path}")
    records = data["records"]
    if data["summary"] != summarize(records, policies):
        raise ValueError("Summary does not match individual records")
    proofs = {}
    gains = []
    for record, (item, problem) in zip(records, load_cases(source), strict=True):
        row = item["row"]
        if any(record.get(key) != value for key, value in item.items()):
            raise ValueError(f"Input mismatch in row {row}")
        if problem is None:
            if "measurements" in record:
                raise ValueError(f"Excluded row {row} has measurements")
            continue
        arms = record["measurements"]
        a, b = (arms[name] for name in policies)
        if not record["same_figure"] or not a["figure_sha256"] or a["figure_sha256"] != b["figure_sha256"]:
            raise ValueError(f"Unmatched drawing in row {row}")
        if b["verified_in_budget"] and not a["verified_in_budget"]:
            gains.append(row)
        for result in (a, b):
            if not result["verified_in_budget"]:
                continue
            proof = result["proof"]
            if (not result["independently_verified"] or result["proof_uses_auxiliary"] is not False
                    or not proof or sha256(proof.encode()).hexdigest() != result["proof_sha256"]
                    or result["cpu_s"] > BUDGET.cpu_s or result["place_and_load_s"] > BUDGET.load_s
                    or round(result["wall_s"] - result["place_and_load_s"], 3) > BUDGET.time_s):
                raise ValueError(f"Invalid verified outcome in row {row}")
            proofs[row, result["proof_sha256"]] = {
                "row": row, "same_figure": True, "same_proof": True,
                "result": {"input": problem, "proof": proof, "aux": [], "rule_set": "full", "ar_mode": "all",
                           "goal": problem.split("?")[-1].strip(), "transcript_check": {"status": "verified"}},
            }
    with TemporaryDirectory() as work:
        path = Path(work) / "proofs.json"
        write_json(path, {"records": list(proofs.values())})
        checked = audit(path)
    if checked["verification"] != {"verified": len(proofs)}:
        raise ValueError("At least one accepted transcript failed replay")
    checked["input_sha256"] = sha256(raw).hexdigest()
    checked["gained_rows"] = gains
    checked["source_sha256"]["bench/scanner_recovery_audit.py"] = sha256(Path(__file__).read_bytes()).hexdigest()
    if gains == [110]:
        record = records[109]
        proof = record["measurements"]["recovery"]["proof"]
        problem = load_cases(source)[109][1]
        controls = {"wrong_premise": proof.replace("[C1] =(AR Deduction)", "[C0] =(AR Deduction)"),
                    "wrong_goal_reference": proof.replace("Proved [0]", "Proved [9]"),
                    "angle_algebra_disabled": proof}
        checked["negative_controls"] = {}
        for name, text in controls.items():
            no_angles = name == "angle_algebra_disabled"
            if not no_angles and text == proof:
                raise ValueError(f"Control {name} did not change the proof")
            result = replay(problem, text, rules, ratio_algebra=True, angle_algebra=not no_angles)
            if result["status"] == "verified":
                raise ValueError(f"Control {name} was accepted")
            checked["negative_controls"][name] = result["status"]
    return checked


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write_json(args.output, verify(args.source, args.report))
