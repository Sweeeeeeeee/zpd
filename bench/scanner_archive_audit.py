"""Recheck the December development archive, preserving the original search outcomes."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory

from bench.latvia.scan import ROOT, write_json
from bench.scanner_recheck import recheck

ARCHIVE = ROOT / "results/difficulty/dec09-low-resource"


def audit():
    plan = json.loads((ARCHIVE / "design.json").read_text())
    original = json.loads((ARCHIVE / "summary.json").read_text())
    policies = [plan["primary_policy"], plan["secondary_policy"]]
    conditions = [(policy, domain) for policy in policies for domain in plan["domains"]]
    entries = plan["entries"]
    goals = {goal for groups in entries.values() for goal in groups}
    expected = {(goal, policy, domain) for goal in goals for policy, domain in conditions}
    recorded, passed, cases = {}, set(), []
    sources = None
    with tarfile.open(ARCHIVE / "lane-runs.tar.gz") as archive, TemporaryDirectory() as work:
        digests = original["resultDigests"]
        if sorted(archive.getnames()) != sorted(digests):
            raise ValueError("Unexpected lane files")
        for name, digest in digests.items():
            raw = archive.extractfile(name).read()
            if sha256(raw).hexdigest() != digest:
                raise ValueError(f"Changed archive member {name}")
            records = json.loads(raw)["results"]
            for row in records:
                key = row["id"], row["policy"], row["domain"]
                if key in recorded or row["ar_mode"] != plan["algebra"]:
                    raise ValueError(f"Duplicate or differently configured search: {key}")
                recorded[key] = row["result"]["status"]
                if row["result"]["independently_verified"]:
                    raise ValueError("This audit expects the original zero-verification archive")
            path = Path(work) / "lane.json"
            path.write_bytes(raw)
            report = recheck(path)
            sources = report["source_sha256"]
            for item in report["cases"]:
                key = item["id"], item["policy"], item["domain"]
                checked = item["transcript_check"]
                if checked["status"] == "verified":
                    passed.add(key)
                cases.append({
                    "id": item["id"], "policy": item["policy"], "domain": item["domain"],
                    "proof_sha256": item["proof_sha256"], "certificate": item["goal_certificate"]["status"],
                    "replay": checked["status"], "steps": len(checked["steps"]) if "steps" in checked else None,
                    "reason": checked.get("reason"),
                })
    if set(recorded) != expected or len(cases) != list(recorded.values()).count("transcript"):
        raise ValueError("The archive does not cover the planned searches and transcripts")
    summary = []
    for policy, domain in conditions:
        verified = {goal for goal, p, d in passed if (p, d) == (policy, domain)}
        complete = sorted(key for key, group in entries.items() if set(group) <= verified)
        summary.append({
            "policy": policy, "domain": domain,
            "transcripts": sum(recorded[goal, policy, domain] == "transcript" for goal in goals),
            "verified_goals": len(verified), "complete_entries": complete,
            "eligible_complete_entries": sorted(set(complete) & set(plan["eligible_ids"])),
        })
    return {
        "scope": "Formal encodings and saved transcripts only. No new search or source review.",
        "entries": len(entries), "goals": len(goals), "attempts": len(recorded),
        "search_outcomes": dict(Counter(recorded.values())),
        "certificates": dict(Counter(case["certificate"] for case in cases)),
        "verified_transcripts": len(passed), "distinct_verified_goals": len({key[0] for key in passed}),
        "distinct_verified_proofs": len({row["proof_sha256"] for row in cases if row["replay"] == "verified"}),
        "results_by_condition": summary, "lane_sha256": digests, "verifier_sources": sources, "cases": cases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    write_json(parser.parse_args().output, audit())


if __name__ == "__main__":
    main()
