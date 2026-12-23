"""Recheck fixed scanner transcripts and count proof steps separately from given goals."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from bench.latvia.scan import ROOT, write_json
from bench.scanner_certificate import goal_certificate
from bench.scanner_replay import distinct_requests, noncollinear_requests, orientation_requests, replay
from ddar.domains import domain_config


def audit(path):
    raw = path.read_bytes()
    evidence = json.loads(raw)
    rows = []
    for row in evidence["records"]:
        if not (row["same_proof"] and row["same_figure"]):
            continue
        original = row["result"]
        problem, proof = original["input"], original["proof"]
        if not proof or original["aux"]:
            raise ValueError(f"Expected a fixed given-point proof for record {row['row']}.")
        domain, mode = original["rule_set"], original["ar_mode"]
        certificate = goal_certificate(problem, reuse_imports=True, noncollinear=noncollinear_requests(problem, proof),
                                       orientations=orientation_requests(problem, proof),
                                       distinct=distinct_requests(problem, proof))
        if certificate["status"] == "verified":
            checked = replay(problem, proof, domain_config(domain, mode)["enabled_rules"],
                             angle_algebra=mode in ("angles", "all"), ratio_algebra=mode in ("ratios", "all"),
                             noncollinear=certificate.get("noncollinear", ()), orientations=certificate.get("orientations", ()),
                             distinct=certificate.get("distinct", ()))
        else:
            checked = {"status": "unchecked", "reason": "A coordinate certificate for the original figure is required for this replay."}
        steps = checked.get("steps")
        rows.append({"row": row["row"], "goal": original["goal"], "proof_sha256": sha256(proof.encode()).hexdigest(),
                     "previous_verification": original["transcript_check"]["status"],
                     "certificate": {key: certificate[key] for key in ("status", "reason") if key in certificate},
                     "verifier": {key: checked[key] for key in ("status", "reason") if key in checked},
                     "checked_steps": len(steps) if steps is not None else None})
    sources = ("bench/scanner_trace_audit.py", "bench/scanner_certificate.py", "bench/scanner_replay.py", "bench/latvia/exact_coordinates.py")
    return {"input_sha256": sha256(raw).hexdigest(), "matching_transcripts": len(rows),
            "source_sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in sources},
            "previous": dict(Counter(row["previous_verification"] for row in rows)),
            "verification": dict(Counter(row["verifier"]["status"] for row in rows)),
            "verified_only_from_construction": sum(row["checked_steps"] == 0 for row in rows),
            "records": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write_json(args.output, audit(args.archive))
