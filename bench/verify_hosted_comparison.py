"""Validate a recovered public-data benchmark against its plan and local controls."""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZipFile

from bench.latvia.scan_plan import ROOT, sha256
from kaggle.recover_job import job_reference, validate_archive, validate_counts

sys.path.insert(0, str(ROOT / "kaggle"))
from zpd_accel.comparison import summarize

PILOTS = {
    "ag1-cpu": ("ag1_pilot", "ag1-pilot-job.json"),
    "memory-pilot": ("memory_pilot", "memory-pilot-job.json"),
    "cpu-sixty": ("cpu_sixty", "cpu-sixty-job.json"),
    "cpu-large-sixty": ("cpu_large_sixty", "cpu-large-sixty-job.json"),
}


def load(path):
    return json.loads(path.read_text())


def save(path, contents):
    if path.exists() and path.read_bytes() != contents:
        raise ValueError(f"Previously published content differs at {path.name}")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(contents)


def existing_rows(domain, expected_size):
    directory = ROOT / "results/compare-external"
    reference = load(directory / "jgex-four" / (domain + ".json"))
    rows = {(r["name"], r["policy"]): r for r in reference["measurements"]}
    if expected_size == 60:
        for path in (directory / "jgex-sixty/records" / domain).rglob("*.json"):
            result = load(path)["result"]
            rows[result["name"], result["policy"]] = result
    return reference, rows


def validate_report(plan, tag, domain, report, partial):
    inp = report["inputs"]
    names, baseline, models = inp["problem_ids"], plan["baseline"], plan["proposers"]
    reference, local = existing_rows(domain, plan["expected_problem_ids"])
    counterpart = (
        load(ROOT / "results/compare-cloud/nov29-t4" / (domain + ".json"))
        if tag == "memory-pilot"
        else reference
    )
    other = counterpart["inputs"]
    if (
        set(names) != set(plan["problem_ids"])
        or inp["domain"] != domain
        or set(inp["policies"]) != {baseline, *models}
    ):
        raise ValueError(f"Unexpected cases or policies in {domain}")
    runtime = inp["runtime"]
    if runtime["python_hash_seed"] != 0 or set(runtime["thread_env"].values()) != {1}:
        raise ValueError("Hosted numerical thread settings differ from the study")
    for policy in (baseline, *models):
        current = inp["configs"][policy]
        expected = deepcopy(other["configs"][policy])
        if tag == "memory-pilot" and policy != baseline:
            expected["budget"]["memory_mb"] = plan["proposer_memory_mib"]
        if current != expected or not inp["policies"][policy]["ready"]:
            raise ValueError(
                f"Configuration or readiness differs for {domain}/{policy}"
            )
        expected_device = (
            "cuda:0" if (tag == "memory-pilot" and policy != baseline) else "cpu"
        )
        if inp["policies"][policy]["device"] != expected_device:
            raise ValueError(f"Unexpected device for {domain}/{policy}")
    shared = other["file_sha256"].keys() & inp["file_sha256"].keys()
    different = sorted(
        k for k in shared if other["file_sha256"][k] != inp["file_sha256"][k]
    )
    dataset = plan["dataset"]
    if dataset not in shared or dataset in different:
        raise ValueError("JGEX dataset checksum differs")
    weights = sorted(
        k
        for k in shared
        if k.startswith("models/") and k.endswith((".safetensors", ".npz", ".model"))
    )
    required_weights = set()
    for model in models:
        if model == "ag1":
            required_weights.update(
                {
                    "models/ag1/ag_ckpt_vocab/geometry.757.model",
                    "models/ag1/ag_ckpt_vocab/params_only.npz",
                }
            )
        else:
            directory = inp["configs"][model]["tools"][model]["options"]["model"]
            required_weights.add(f"{directory}/model.safetensors")
    if not required_weights <= set(weights) or set(weights) & set(different):
        raise ValueError("A required model asset is missing or its checksum differs")
    if tag == "memory-pilot":
        allowed = {
            f"pipeline/configs/compare/{d}/{q}.json"
            for d in plan["domains"]
            for q in models
        }
        if set(different) - allowed:
            raise ValueError(
                "The hosted memory repeat differs outside the planned configuration edits"
            )
    if partial:
        rows = [
            {**r, "name": n, "policy": p}
            for key, r in report["rows"].items()
            for n, p in [json.loads(key)]
        ]
    else:
        rows = report["measurements"]
        if summarize(rows, names, inp["configs"]) != report["summary"]:
            raise ValueError("Full report does not reproduce")
    # Use only deduction controls from the still-growing sixty-case local study.
    # Its proposer subset can grow after publication and must not change this comparison.
    pairs = []
    for r in rows:
        k = r["name"], r["policy"]
        if r["policy"] == baseline and k not in local:
            raise ValueError(f"Missing the local deduction control for {domain}/{k[0]}")
        if r["policy"] == baseline:
            opposite = local[k]
            pairs.append(
                dict(
                    name=r["name"],
                    local=opposite["failure_reason"] or "proved",
                    hosted=r["failure_reason"] or "proved",
                )
            )
    return rows, dict(
        runtime=runtime,
        shared_fingerprints=len(shared),
        differences=different,
        matched_weights=weights,
        paired_controls=pairs,
    )


def verify(tag, archive, target, write, published_only=False):
    plan_tag, receipt_file = PILOTS[tag]
    plan_path = ROOT / "kaggle" / f"cloud_{plan_tag}_plan.json"
    plan = load(plan_path)
    target = target or ROOT / "results/compare-cloud" / tag
    bodies = {}
    if published_only:
        if write or archive:
            raise ValueError(
                "A checkout-only verification cannot write output or read a private archive"
            )
        observed = load(target / "verification.json")
        allowed = {"benchmark-manifest.json"} | {
            domain + suffix
            for domain in plan["domains"]
            for suffix in (".json", ".partial.json")
        }
        names = set(observed["member_sha256"])
        disk_names = {p.name for p in target.glob("*.json")} - {"verification.json"}
        if (
            not names <= allowed
            or names != disk_names
            or "benchmark-manifest.json" not in names
        ):
            raise ValueError("Published members differ from the planned filenames")
        bodies = {name: (target / name).read_bytes() for name in sorted(names)}
        archive_digest = observed["archive_sha256"]
    else:
        if archive is None:
            private = ROOT / ".kaggle"
            owner, name, version = job_reference(
                None, None, private / receipt_file, plan["archive"]
            )
            archive = (
                private / "outputs" / owner / name / f"v{version}" / plan["archive"]
            )
        validate_archive(archive, plan_path)
        with ZipFile(archive) as source:
            bodies = {
                Path(member).name: source.read(member) for member in source.namelist()
            }
        archive_digest = sha256(archive)
    documents = {name: json.loads(body) for name, body in bodies.items()}
    members = {name: hashlib.sha256(body).hexdigest() for name, body in bodies.items()}
    if published_only:
        prefix = "zpd-results-" + plan["device"] + "/"
        files = {
            prefix + "comparison/" + name: data
            for name, data in documents.items()
            if name != "benchmark-manifest.json"
        }
        validate_counts(documents["benchmark-manifest.json"], files, prefix, plan)
    manifest = documents["benchmark-manifest.json"]
    checks = {}
    outcomes, calls = defaultdict(Counter), defaultdict(Counter)
    for domain in plan["domains"]:
        name = next(
            (s for s in (domain + ".json", domain + ".partial.json") if s in documents),
            None,
        )
        if name is None:
            continue
        rows, checks[domain] = validate_report(
            plan, tag, domain, documents[name], ".partial." in name
        )
        for r in rows:
            p = r["policy"]
            outcomes[p][r["failure_reason"] or "proved"] += 1
            calls[p]["rows"] += 1
            calls[p]["completed_tool_call_reported"] += bool(r["tool_calls"].get(p))
            calls[p]["stopped_while_loading"] += bool(
                r["failure_reason"] and r["load_time"] == r["wall_time"]
            )
            calls[p]["proved_after_auxiliary"] += bool(r["solved"] and r["aux"])
    summary = dict(
        archive_sha256=archive_digest,
        member_sha256=members,
        plan_sha256=sha256(plan_path),
        status=manifest["status"],
        measured=manifest["measured_cells"],
        domains=checks,
        outcomes=dict(outcomes),
        recorded_calls=dict(calls),
    )
    if write:
        for name, contents in bodies.items():
            save(target / name, contents)
        save(
            target / "verification.json",
            (json.dumps(summary, indent=2, ensure_ascii=False) + "\n").encode(),
        )
    else:
        for name, contents in bodies.items():
            if (target / name).read_bytes() != contents:
                raise ValueError(
                    "Published member does not match the recovered archive"
                )
        if load(target / "verification.json") != summary:
            raise ValueError("Verified summary does not match the published one")
    print(tag, summary["status"], summary["measured"], dict(outcomes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot", choices=PILOTS)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--publish-local",
        action="store_true",
        help="write the verified public-data results to the local checkout",
    )
    parser.add_argument(
        "--published-only",
        action="store_true",
        help="verify published members, counts and comparisons without the private archive",
    )
    args = parser.parse_args()
    verify(
        args.pilot, args.archive, args.output, args.publish_local, args.published_only
    )
