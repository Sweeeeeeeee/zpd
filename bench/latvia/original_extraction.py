"""Capture and check the goal graph of historical extraction timeouts on unchanged inputs."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

import historical_trace_cycles as observer
from mapper_transfer import measure
from original_input_stages import OUTPUT as STAGES, cases
from python_midpoint_control import DOMAIN, REPO, digest, read, write

OUTPUT = DOMAIN / "original-extraction"


def run(checkout):
    # Reconstruction imports today's analysis helpers. The isolated graph worker
    # must import the archived solver before any current-tree solver module.
    sys.path.append(str(REPO))
    from bench.latvia import restore_historical_algebra as restoration

    population = read(STAGES / "summary.json")["cases"]
    originals = {name: entry for name, _, entry in cases()}
    if set(population) != set(originals):
        raise ValueError("Original population changed")
    selected = sorted(name for name, row in population.items()
                      if row["replay"] == "wall_time_limit" and row["stage"] == "extract_proof_dependencies")
    inputs = {str(path.relative_to(REPO)): digest(path) for path in (
        STAGES / "summary.json", OUTPUT / "protocol.md", Path(__file__).resolve(),
        Path(observer.__file__), Path(restoration.__file__), observer.TRANSFER)}
    summary = {}
    for name in selected:
        stage_path = STAGES / "records" / (name + ".json")
        expected = dict(source=inputs, name=name, original_line_sha256=originals[name]["formalization_sha256"],
                        stage_record_sha256=digest(stage_path), cpu=5)
        if population[name]["sha256"] != expected["stage_record_sha256"]:
            raise ValueError(f"Stage record changed for {name}")
        path = OUTPUT / "records" / (name + ".json")
        if checkout and not path.exists():
            command = [sys.executable, str(Path(__file__).resolve()), "--checkout", str(checkout), "--one", name]
            graph, peak = measure(command, checkout)
            proof = None
            if graph.get("extraction") == "complete":
                proof = restoration.restore(graph)
                restoration.verify_equations(proof)
            write(path, dict(inputs=expected, result=graph, reconstruction=proof, peak_mib=round(peak/1024**2, 2)))
        record = read(path)
        if record["inputs"] != expected:
            raise ValueError(f"Graph inputs changed for {name}")
        graph = record["result"]
        proof = record["reconstruction"]
        if proof is not None:
            restoration.verify_equations(proof)
            if proof != restoration.restore(graph):
                raise ValueError(f"Rebuilt graph derivation differs for {name}")
        summary[name] = dict(outcome=graph["outcome"], extraction=graph.get("extraction"), cycles=len(graph.get("cycles", [])),
                             all_goals=bool(proof and proof["goals"] and all(proof["goals"].values())),
                             sha256=digest(path))
        print(name, summary[name], flush=True)
    completed = sum(row["extraction"] == "complete" for row in summary.values())
    cyclic = sum(bool(row["cycles"]) for row in summary.values())
    restored = sum(row["all_goals"] for row in summary.values())
    write(OUTPUT / "summary.json", dict(inputs=inputs, eligible=len(selected), complete_graphs=completed,
                                        cyclic_graphs=cyclic, all_goals_reconstructed=restored, cases=summary))
    lines = ["# Proof dependencies on the original figures", "",
             f"The stage replay selected {len(selected)} original extraction timeouts. The separate diagnostic captured {completed} complete goal graphs. {cyclic} contained a cycle and {restored} admitted a checked reconstruction of every goal. Drawing-dependent steps are retained in each record. [Protocol](protocol.md) · [Counts and hashes](summary.json)", "",
             "| Contest ID | Deduction | Graph inspection | Cyclic components | All goals reconstructed |", "|---|---|---|---:|---|"]
    for name, row in summary.items():
        lines.append(f"| [{name.removeprefix('latvia/')}](records/{name}.json) | {row['outcome']} | {row['extraction'] or 'unavailable'} | {row['cycles']} | {'yes' if row['all_goals'] else 'no'} |")
    (OUTPUT / "README.md").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, help="measure missing records using the historical checkout")
    parser.add_argument("--one", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.one:
        text = next(text for name, text, _ in cases() if name == args.one)
        # The archived observer's normal cohort uses augmented inputs. Here its only
        # substitution is the unchanged, hash-checked contest line for this ID.
        with patch.object(observer, "selected_cases", return_value={args.one: {"text": text}}):
            print(json.dumps(observer.one(0, args.one, args.checkout.resolve()), ensure_ascii=False))
    else:
        run(args.checkout.resolve() if args.checkout else None)
