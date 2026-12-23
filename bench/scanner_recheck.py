"""Apply the current independent verifier to saved scanner transcripts."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from bench.latvia.scan import write_json
from bench.scanner_auxiliary import certify_construction
from bench.scanner_certificate import ROOT, goal_certificate
from bench.scanner_replay import distinct_requests, noncollinear_requests, orientation_requests, replay


def recheck(path, *, source_conditions=False):
    raw = path.read_bytes()
    archive = json.loads(raw)
    reviews = {}
    if source_conditions:
        from bench.scanner_placements import placement_reviews

        reviews = placement_reviews("latvian", "usamo")
    cases = []
    for row in archive["results"]:
        original = row["result"]
        if original["status"] != "transcript":
            continue
        problem, proof = original["input"], original["proof"]
        if not isinstance(proof, str) or not proof.strip():
            raise ValueError(f"Transcript missing for {row['id']}")
        domain, mode = row["domain"], row["ar_mode"]
        config = archive["configs"][domain][mode]
        requests = noncollinear_requests(problem, proof)
        placed = []
        if source_conditions and original.get("source_reviewed") and row["id"] in reviews:
            from bench.scanner_placements import check_drawing
            from bench.scanner_reviewed import disc_noncollinearity

            source = reviews[row["id"]]
            if check_drawing(source, original):
                raise ValueError(f"Saved figure violates reviewed conditions for {row['id']}")
            placed = disc_noncollinearity(problem, source["placement_review"], requests)
        handled = {tuple(proof["points"]) for proof in placed}
        certificate = goal_certificate(problem, noncollinear=[group for group in requests if group not in handled],
                                       orientations=orientation_requests(problem, proof),
                                       distinct=distinct_requests(problem, proof))
        auxiliary = None
        checked = {"status": "unchecked", "reason": "The original goal needs a coordinate certificate."}
        if certificate["status"] == "verified":
            options = {"angle_algebra": mode in ("angles", "all"),
                       "ratio_algebra": mode in ("ratios", "all"),
                       "noncollinear": [*certificate.get("noncollinear", ()), *placed],
                       "orientations": certificate.get("orientations", ()),
                       "distinct": certificate.get("distinct", ())}
            checked = replay(problem, proof, config["enabled_rules"], **options)
            if checked["status"] != "verified" and original["aux"] and original["depth"] == 1:
                auxiliary = certify_construction(problem, original["aux"])
                if auxiliary is not None:
                    checked = replay(problem, proof, config["enabled_rules"], auxiliary=auxiliary, **options)
        cases.append({"id": row["id"], "domain": domain, "ar_mode": mode, "policy": row["policy"],
                      "proof_sha256": sha256(proof.encode()).hexdigest(),
                      "originally_verified": original["independently_verified"],
                      "goal_certificate": certificate, "transcript_check": checked,
                      "source_conditions_used": placed,
                      "auxiliary_certificate": auxiliary.certificate() if auxiliary is not None else None})
    sources = ("bench/scanner_recheck.py", "bench/scanner_certificate.py", "bench/scanner_replay.py",
               "bench/scanner_auxiliary.py", "bench/latvia/exact_coordinates.py", "bench/latvia/construction.py",
               "bench/latvia/ar_audit.py", "bench/scanner_reviewed.py", "bench/scanner_placements.py",
               "results/scanner-evaluation/ievadu-parbaude.json")
    return {"kind": "Exploratory verification of saved transcripts without new search",
            "input_sha256": sha256(raw).hexdigest(), "source_conditions": source_conditions, "cases": cases,
            "source_sha256": {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in sources}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source-conditions", action="store_true", help="Use registered placement theorems when applicable")
    args = parser.parse_args()
    if args.archive.resolve() == args.output.resolve():
        parser.error("The original archive and rechecked results need separate paths.")
    write_json(args.output, recheck(args.archive, source_conditions=args.source_conditions))


if __name__ == "__main__":
    main()
