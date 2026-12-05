"""Replay the point constructions that extended deduction in the completed circle-rule scan."""
import argparse
import json
from dataclasses import asdict
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from bench.latvia.scan import prepare, write_json
from bench.latvia.scan_plan import sha256
from bench.latvia.scanner_records import trace_level
from pipeline.solve import solve
from pipeline.tools import AuxConstruction, ProofState


def read_rows(folder, config):
    rows = [json.loads(line) for line in (folder / (config + ".jsonl")).read_text().splitlines()]
    indexed = {row["name"]: row for row in rows}
    if len(rows) != len(indexed) or any(row["config"] != config for row in rows):
        raise ValueError(f"Unexpected original record in {config}")
    return indexed


def original_gains(folder):
    deduction = read_rows(folder, "circles-deduction")
    sources = {}
    for policy in ("heuristics", "combined"):
        rows = read_rows(folder, "circles-" + policy)
        if rows.keys() != deduction.keys():
            raise ValueError("Policy inputs differ from deduction")
        for name, row in rows.items():
            if deduction[name]["solved"] or not row["solved"] or not row["aux"]:
                continue
            point, = row["aux"]
            key = (name, point["source"], tuple(point["clauses"]))
            sources.setdefault(key, {})[policy] = row["proof"]

    return sources


def fresh_search(folder, output):
    """Search the original statements again, without injecting the archived point."""
    names = sorted({name for name, _, _ in original_gains(folder)})
    presets = ("circles-deduction", "circles-heuristics", "circles-combined", "full-deduction")
    frozen = json.loads((folder / "original-inputs.json").read_text())
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        cases, _ = prepare(work)
        manifest = json.loads((work / "inputs.json").read_text())
        manifest["problems"] = {name: manifest["problems"][name] for name in names}
        if any(frozen["problems"][name] != digest for name, digest in manifest["problems"].items()):
            raise ValueError("Selected problem differs from the original scan")
        manifest["configurations"] = {}
        measurements = []
        for index, preset in enumerate(presets):
            archived = read_rows(folder, preset)
            config = work / "configs" / (preset + ".json")
            manifest["configurations"][preset] = sha256(config)
            for name in (names if index % 2 == 0 else reversed(names)):
                result = solve(cases[name], config)
                previous = archived[name]
                measurements.append(dict(
                    name=name, config=preset, input=cases[name],
                    observed_level=trace_level(result.proof, result.aux),
                    archive_level=trace_level(previous["proof"], previous["aux"]),
                    same_transcript=bool(result.proof and result.proof == previous["proof"]),
                    result=asdict(result),
                ))
                print(preset, name, result.failure_reason or "solved", flush=True)
        write_json(output, dict(date=date.today().isoformat(),
                                selection="Both entries that first reached the goal with one auxiliary point in the original circle-rule scan.",
                                manifest=manifest, measurements=measurements))


def replay(folder, output):
    sources = original_gains(folder)
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        cases, _ = prepare(work)
        manifest = folder / "original-inputs.json"
        if (work / "inputs.json").read_bytes() != manifest.read_bytes() or cases.keys() != json.loads(manifest.read_text())["problems"].keys():
            raise ValueError("Use the frozen original solver and corpus")
        config = work / "configs/circles-deduction.json"
        measurements = []
        for (name, tool, clauses), proofs in sorted(sources.items()):
            state = ProofState.from_text(cases[name]).child(AuxConstruction(clauses, tool))
            result = solve(state.text(), config)
            measurements.append(dict(name=name, original_policies=list(proofs), source=tool,
                                     clauses=list(clauses), problem_with_point=state.text(),
                                     same_transcript={p: bool(result.proof and result.proof == proof)
                                                      for p, proof in proofs.items()},
                                     result=asdict(result)))
        write_json(output, dict(input_sha256=sha256(manifest), config_sha256=sha256(config),
                                measurements=measurements))


def verify(folder, report):
    from bench.latvia.scan import accepted_cases

    manifest = folder / "original-inputs.json"
    plan = folder.parents[1] / "latvia-domain-plan.json"
    frozen = json.loads(plan.read_text())["configs"]["circles-deduction.json"]
    if (sha256(plan) != json.loads(manifest.read_text())["configuration_manifest_sha256"]
            or report["config_sha256"] != frozen or report["input_sha256"] != sha256(manifest)):
        raise ValueError("Replay evidence differs from the original configuration")
    sources = original_gains(folder)
    cases = accepted_cases()
    seen = set()
    repeated = 0
    for row in report["measurements"]:
        key = (row["name"], row["source"], tuple(row["clauses"]))
        if key not in sources or key in seen:
            raise ValueError("Unexpected or duplicate replayed construction")
        seen.add(key)
        proofs = sources[key]
        state = ProofState.from_text(cases[key[0]]).child(AuxConstruction(key[2], key[1]))
        result = row["result"]
        matches = {policy: bool(result["proof"] and result["proof"] == proof)
                   for policy, proof in proofs.items()}
        if (row["problem_with_point"] != state.text() or list(proofs) != row["original_policies"]
                or row["same_transcript"] != matches):
            raise ValueError("Replay differs from the archived problem or transcript")
        if (not result["solved"] or not result["proof"] or result["failure_reason"] or result["aux"]
                or result["tools_used"] != ["ddar"] or result["ddar_calls"] != 1 or result["depth"] != 0):
            raise ValueError("Replay lacks a proof using deduction alone")
        repeated += sum(matches.values())
    if seen != sources.keys():
        raise ValueError("Missing replay for an added point")
    return {"constructions": len(seen), "matching_transcripts": repeated}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("completed", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fresh-search", action="store_true", help="start from the original problems without supplying the point")
    args = parser.parse_args()
    if args.fresh_search:
        fresh_search(args.completed, args.output)
    else:
        replay(args.completed, args.output)
