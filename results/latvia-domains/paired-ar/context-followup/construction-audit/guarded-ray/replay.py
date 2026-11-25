"""Run a controlled, prospective full-rule deduction pair for the guarded rays."""

import argparse
import hashlib
import json
import os
import platform
from dataclasses import asdict
from importlib.metadata import distribution
from pathlib import Path
from tempfile import TemporaryDirectory

import newclid
from newclid.jgex.formulation import JGEXFormulation
from newclid.jgex.problem_builder import JGEXProblemBuilder
from newclid.predicates import predicate_from_construction
from newclid.symbols.points_registry import PointsRegisty

from bench.latvia.context_geometry import OPEN_CASE
from bench.latvia.scan import prepare, write_json
from bench.latvia.scan_plan import ROOT, sha256
from pipeline.solve import solve

HERE = Path(__file__).resolve().parent


def drawing(text, seed, *, goal_blind=True):
    formulation = JGEXFormulation.from_text(text)
    selected = (JGEXFormulation(name="check", setup_clauses=formulation.setup_clauses, goals=())
                if goal_blind else formulation)
    builder = JGEXProblemBuilder(rng=seed).with_problem(selected)
    try:
        setup = builder.build(max_attempts_to_satisfy_goals_numerically=1) if goal_blind else builder.build()
    except ValueError as error:
        return {"built": False, "failure": str(error), "goals": {}}
    registry = PointsRegisty()
    coordinates = {}
    for point in setup.points:
        registry.add_point(point)
        coordinates[point.name] = [float(point.num.x), float(point.num.y)]
    goals = {}
    for construction in formulation.goals:
        predicate = predicate_from_construction(construction, registry)
        goals[str(construction)] = predicate is not None and bool(predicate.check_numerical())
    b, m, n = (complex(*coordinates[name]) for name in "bmn")
    ratio = (n - b) / (m - b)
    return {"built": True, "cos_MBN": ratio.real / abs(ratio), "goals": goals, "coordinates": coordinates}


def package_info(name):
    d = distribution(name)
    result = {"version": d.version}
    for filename in ("METADATA", "RECORD"):
        if data := d.read_text(filename):
            result[f"{filename.lower()}_sha256"] = hashlib.sha256(data.encode()).hexdigest()
    return result


def package_source_hash(folder):
    digest = hashlib.sha256()
    for path in sorted(folder.rglob("*.py")):
        digest.update(path.relative_to(folder).as_posix().encode() + b"\0" + bytes.fromhex(sha256(path)))
    return digest.hexdigest()


def main(output, seed):
    output.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        cases, configs = prepare(work)
        current = json.loads((work / "inputs.json").read_text())
        original_config = next(p for p in configs if p.stem == "full-deduction")
        configuration = json.loads(original_config.read_text())
        configuration["tools"]["ddar"]["options"]["seed"] = seed
        config_path = output / "full-deduction.json"
        write_json(config_path, configuration)
        if seed == 0 and config_path.read_bytes() != original_config.read_bytes():
            raise ValueError("The seed-0 configuration differs from the frozen full-deduction config")
        rule_file = ROOT / configuration["tools"]["ddar"]["options"]["config"]
        inputs = {"archived_id": OPEN_CASE, "prospective": True, "seed": seed,
                  "runtime": {**current["packages"], "python": platform.python_version()},
                  "package_metadata": {key: package_info(key) for key in current["packages"]},
                  "newclid_python_tree_sha256": package_source_hash(Path(newclid.__file__).resolve().parent),
                  "solver_sources": current["solver_sources"], "config_sha256": sha256(config_path),
                  "scheduling": {"cpu_affinity": sorted(os.sched_getaffinity(0)), "nice": os.nice(0),
                                 "env": {key: os.environ.get(key) for key in
                                         ("PYTHONHASHSEED", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS")}},
                  "rule_file": str(rule_file.relative_to(ROOT)), "rule_sha256": sha256(rule_file)}
        variant = (HERE / "guarded-formalization.txt").read_text().strip()
        input_texts = {"frozen_text": cases[OPEN_CASE], "guarded_rays": variant}
        inputs["inputs"] = {name: {"text": text, "sha256": hashlib.sha256(text.encode()).hexdigest()}
                            for name, text in input_texts.items()}
        archived = json.loads((ROOT / "results/latvia-domains/completed/original-inputs.json").read_text())
        if archived["problems"][OPEN_CASE] != inputs["inputs"]["frozen_text"]["sha256"]:
            raise ValueError("Frozen formalization changed")
        inputs["archived_config_sha256"] = sha256(original_config)
        write_json(output / "inputs.json", inputs)
        for name, text in input_texts.items():
            preflight = drawing(text, seed)
            write_json(output / f"{name}-preflight.json", preflight)
            both_goals_hold = len(preflight["goals"]) == 2 and all(preflight["goals"].values())
            if seed == 0 and (not both_goals_hold or abs(preflight["cos_MBN"] - 0.5) > 1e-7):
                raise ValueError(f"Expected both seed-0 goals to pass in {name}")
            if not both_goals_hold:
                write_json(output / f"{name}-conditioned-drawing.json", drawing(text, seed, goal_blind=False))
            print(f"{name} seed {seed}: preflight complete", flush=True)
            result = asdict(solve(text, configuration))
            write_json(output / f"{name}-result.json", result)
            print(f"{name} seed {seed}: {result['failure_reason'] or 'proved'}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=0)
    arguments = parser.parse_args()
    main(arguments.output, arguments.seed)
