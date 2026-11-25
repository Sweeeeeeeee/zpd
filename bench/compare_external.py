"""Measure local CPU external proposers on shared reference and proof-search slices."""

import argparse
import hashlib
import json
import os
import platform
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict
from importlib.util import find_spec
from importlib.metadata import version
from pathlib import Path
from statistics import median

from bench.compare_light import DATASET, FAILURES, read_problems, select
from bench.eval_proposers import HF, ag1_prompt, from_ag1, problems
from bench.latvia.scan import write_json
from bench.latvia.scan_plan import ROOT, sha256
from bench.measurement_cache import measurements, require_single_thread
from bench.publish import construction
from pipeline.ag1_tool import AG1Tool
from pipeline.hf_tool import HFLMTool
from pipeline.solve import _tree_usage, config_budget, solve
from pipeline.translate import UntranslatableAux, aux_to_clauses

REGISTRY = ROOT / "models/registry.json"
VAL = ROOT / "data/genesisgeo/val.txt"
TRAIN = ROOT / "data/genesisgeo/train.txt"
AG1_DIR = ROOT / "third_party/alphageometry"
AG1_PYTHON = ROOT / ".venv-ag1/bin/python"
MODELS = {
    "smollm2_135m": ("float32", 2048),
    "smollm2_360m": ("float32", 2560),
    "qwen3_0_6b_base": ("bfloat16", 2560),
    "genesisgeo": ("bfloat16", 3072),
    "qwen25_1_5b": ("bfloat16", 3584),
    "ag1": (None, 4096),
}
N = 4
BEAM = 4
LOAD_S = 120
CASE_S = 180
RESERVE_MIB = 768
JGEX_DOMAIN = "circles"
JGEX_NAME = "examples/complete2/unsolved1/complete_010_Other_gao_Y_yL182-1.gex"
PACKAGES = ("torch", "transformers", "safetensors", "numpy", "newclid", "huggingface_hub")


def available_memory_mib():
    with open("/proc/meminfo") as file:
        for line in file:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 1024
    raise RuntimeError("Cannot read Linux MemAvailable")


def cpu_name():
    with open("/proc/cpuinfo") as file:
        for line in file:
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    return platform.machine()


def registry():
    items = json.loads(REGISTRY.read_text())
    return {name: items[name] for name in MODELS}


def asset_paths(name):
    item = registry()[name]
    path = ROOT / item["path"]
    if name == "ag1":
        return [path / "params_only.npz", path / "geometry.757.model", AG1_PYTHON, AG1_DIR / "defs.txt",
                AG1_DIR / "rules.txt", AG1_DIR / "meliad_lib/meliad/transformer/configs/base_htrans.gin"]
    return [path / "model.safetensors", path / "config.json", path / "tokenizer.json",
            path / "tokenizer_config.json"]


def inventory(names):
    return {
        "cpu": cpu_name(),
        "python": platform.python_version(),
        "packages": {name: version(name) for name in PACKAGES},
        "ag1_python": probe_ag1(),
        "models": {name: {"registry": registry()[name], "cpu_dtype": MODELS[name][0],
                          "resident_budget_mib": MODELS[name][1],
                          "files": {path.relative_to(ROOT).as_posix(): path.stat().st_size if path.is_file() else None
                                    for path in asset_paths(name)}}
                   for name in names},
        "disk_available_bytes": os.statvfs(ROOT).f_bavail * os.statvfs(ROOT).f_frsize,
        "mem_available_mib": round(available_memory_mib(), 1),
        "affinity": sorted(os.sched_getaffinity(0)),
    }


def source_provenance():
    paths = (
        "bench/compare_external.py", "bench/eval_proposers.py", "bench/measurement_cache.py",
        "bench/publish.py", "bench/compare_problems.txt", "results/jgex_ag_231/ddar_unsolved.txt",
        "pipeline/search.py", "pipeline/solve.py", "pipeline/tools.py",
        "pipeline/ag1_server.py", "pipeline/ag1_tool.py", "pipeline/hf_tool.py", "pipeline/translate.py",
        "ddar/configs/domains/circles.json", "ddar/engine.py", "ddar/incidence.py", "ddar/rule_config.py",
        "third_party/alphageometry/alphageometry.py", "third_party/alphageometry/graph.py",
        "third_party/alphageometry/beam_search.py", "third_party/alphageometry/lm_inference.py",
        "third_party/alphageometry/meliad_lib/meliad/transformer/models.py",
    )
    spec = find_spec("newclid")
    installed = Path(spec.origin).parent
    files = {
        **{path: sha256(ROOT / path) for path in paths if (ROOT / path).is_file()},
        **{"newclid/" + path.relative_to(installed).as_posix(): sha256(path)
           for path in sorted(installed.rglob("*.py"))},
    }
    for model in registry().values():
        folder = ROOT / model["path"]
        for path in sorted(folder.glob("*")):
            if path.is_file() and path.suffix in {".json", ".jinja", ".txt", ".vocab"}:
                files[path.relative_to(ROOT).as_posix()] = sha256(path)
    revisions = {}
    for name, path in (("project", ROOT), ("ag1", AG1_DIR), ("meliad", AG1_DIR / "meliad_lib/meliad")):
        if not (path / ".git").exists():
            continue
        process = subprocess.run(["git", "-C", path, "rev-parse", "HEAD"], capture_output=True, text=True)
        if process.returncode == 0:
            revisions[name] = process.stdout.strip()
    return {"sha256_of_sources": files, "git_revisions": revisions}


def probe_ag1():
    if not AG1_PYTHON.is_file():
        return {"status": "missing_interpreter"}
    query = ("import importlib.metadata as m, json, sys; "
             "print(json.dumps(dict(python=sys.version.split()[0], versions={"
             "k:m.version(k) for k in ['jax','jaxlib','tensorflow','numpy','flax','sentencepiece']})))")
    try:
        process = subprocess.run([AG1_PYTHON, "-c", query], capture_output=True, text=True, timeout=20, cwd=ROOT)
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"status": type(error).__name__}
    if process.returncode:
        return {"status": "failed", "error": clean_error(process.stderr.strip().splitlines()[-1:] or process.returncode)}
    return {"status": "package_metadata_available", **json.loads(process.stdout)}


def clean_error(error):
    return str(error).replace(str(ROOT), "<repo>")[:300]


class ObservedProposer:
    """Persist markers outside the solver worker so they survive its watchdog."""

    def __init__(self, trace_path, **options):
        self.trace_path = Path(trace_path)
        self.events = []
        self.mark("load_started")
        super().__init__(**options)
        self.mark("load_completed")

    def mark(self, event, **details):
        self.events.append({"event": event, **details})
        write_json(self.trace_path, self.events)

    def run(self, state):
        self.mark("invocation_started")
        start = time.monotonic()
        errors = getattr(self, "errors", 0)
        result = super().run(state)
        details = {"proposals": len(result or []), "seconds": round(time.monotonic() - start, 3)}
        if getattr(self, "errors", 0) > errors:
            details["backend_error"] = clean_error(self.last_error)
        self.mark("invocation_returned", **details)
        return result


class ObservedHF(ObservedProposer, HFLMTool):
    pass


class ObservedAG1(ObservedProposer, AG1Tool):
    pass


def sample():
    rows = problems(N)
    if len(rows) != N:
        raise ValueError("Validation split does not contain the four archived sample rows")
    return rows


def references(examples):
    return [{"index": i, "problem_sha256": hashlib.sha256(problem.encode()).hexdigest(),
             "reference": f"{point} : {gold}"} for i, (problem, point, gold) in enumerate(examples)]


def score(problem, point, gold, beams):
    name_map = {name: name for clause in problem.partition("?")[0].split(";")
                for name in clause.partition(":")[0].split()}
    expected = construction(f"{point} : {gold}")
    translated = []
    for beam in beams:
        try:
            translated.append(list(aux_to_clauses(beam, name_map)))
        except UntranslatableAux:
            translated.append(None)
    matches = [expected is not None and construction(beam) == expected for beam in beams]
    return {"beams": beams, "newclid_clauses": translated, "strict_matches": matches}


def worker(name, output):
    report = {"rows": [], "phase": "load", "phase_started": time.monotonic()}
    write_json(output, report)

    def phase(label):
        report.update(phase=label, phase_started=time.monotonic())
        write_json(output, report)

    item = registry()[name]
    ag1 = None
    try:
        if name == "ag1":
            ag1 = AG1Tool(beam_size=BEAM, ckpt=item["path"], timeout_s=CASE_S + 5,
                          log=str(output.with_name("ag1.log")))
        else:
            hf = HF(item["path"], BEAM, item["prompt"], MODELS[name][0])
        report["load_s"] = round(time.monotonic() - report["phase_started"], 3)
        for i, (problem, point, gold) in enumerate(sample()):
            phase(f"problem_{i}")
            started = time.monotonic()
            try:
                if ag1:
                    beams = [from_ag1(raw) for raw, _ in ag1.raw(ag1_prompt(problem))]
                else:
                    beams = hf(problem, point)
                seconds = time.monotonic() - started
                row = {"status": "measured", **score(problem, point, gold, beams), "inference_s": round(seconds, 3)}
            except (ValueError, RuntimeError, KeyError, IndexError, BrokenPipeError) as error:
                row = {"status": "inference_error", "error": clean_error(error),
                       "inference_s": round(time.monotonic() - started, 3)}
            report["rows"].append({"index": i, **row})
            write_json(output, report)
        phase("finished")
    except Exception as error:
        report["error"] = clean_error(f"{type(error).__name__}: {error}")
        phase("failed")
    finally:
        if ag1:
            ag1.close()


def guarded_offline(name):
    budget = MODELS[name][1]
    memory_before = round(available_memory_mib(), 1)
    result = {"memory_available_at_start_mib": memory_before, "peak_tree_rss_mib": None}
    if memory_before < budget + RESERVE_MIB:
        return {**result, "stop_reason": "insufficient_host_headroom", "load_s": None, "rows": []}
    with tempfile.TemporaryDirectory(prefix="zpd-ext-") as scratch:
        progress_path = Path(scratch) / "progress.json"
        error_path = Path(scratch) / "stderr.log"
        child_env = {**os.environ, "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"}
        with error_path.open("w") as error_log:
            proc = subprocess.Popen([sys.executable, "-m", "bench.compare_external", "_worker", str(progress_path),
                                     "--models", name], cwd=ROOT, env=child_env, start_new_session=True,
                                    stdout=subprocess.DEVNULL, stderr=error_log)
            tick = os.sysconf("SC_CLK_TCK")
            peak = 0.0
            started = time.monotonic()
            progress = {"phase": "load", "phase_started": started, "rows": []}
            reason = None
            try:
                while proc.poll() is None:
                    if progress_path.is_file():
                        progress = json.loads(progress_path.read_text())
                    rss, _ = _tree_usage(proc.pid, tick)
                    peak = max(peak, rss / 1024)
                    phase = progress["phase"]
                    elapsed = time.monotonic() - progress["phase_started"]
                    if peak > budget:
                        reason = "process_tree_rss_limit"
                    elif available_memory_mib() < RESERVE_MIB:
                        reason = "host_memory_reserve"
                    elif phase == "load" and elapsed > LOAD_S:
                        reason = "load_time_limit"
                    elif phase.startswith("problem_") and elapsed > CASE_S:
                        reason = "case_time_limit"
                    elif time.monotonic() - started > LOAD_S + CASE_S * N + 10:
                        reason = "total_time_limit"
                    if reason:
                        break
                    time.sleep(0.1)
            finally:
                if proc.poll() is None:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                proc.wait()
        if progress_path.is_file():
            progress = json.loads(progress_path.read_text())
        if reason is None and progress["phase"] != "finished":
            if progress["phase"] == "failed":
                reason = "worker_error" if "load_s" in progress else "model_start_error"
            else:
                reason = "worker_exit"
        result.update(stop_reason=reason, stop_phase=progress["phase"], peak_tree_rss_mib=round(peak, 1),
                      worker_exit_code=proc.returncode,
                      load_s=progress.get("load_s"), rows=progress["rows"], wall_s=round(time.monotonic()-started, 3))
        if "error" in progress:
            result["error"] = progress["error"]
        if reason and name == "ag1":
            ag1_log = Path(scratch) / "ag1.log"
            if ag1_log.is_file() and "Traceback" in ag1_log.read_text():
                result["backend_error"] = clean_error(ag1_log.read_text().strip().splitlines()[-1])
        return result


def fingerprints(names):
    paths = [REGISTRY, VAL, TRAIN, ROOT / "bench/eval_proposers.py", ROOT / "pipeline/hf_tool.py"]
    paths.extend(p for name in names for p in asset_paths(name))
    return {p.relative_to(ROOT).as_posix(): sha256(p) for p in paths if p.is_file()}


def run_offline(output, names):
    manifest = {"format": "first_aux_offline", "sample": references(sample()), "beam": BEAM,
                "call_s": CASE_S, "load_s": LOAD_S, "minimum_host_reserve_mib": RESERVE_MIB,
                "specs": {name: {"dtype": MODELS[name][0], "rss_limit_mib": MODELS[name][1]} for name in names},
                "runtime": {"python": platform.python_version(), "cpu": cpu_name(),
                            "affinity": sorted(os.sched_getaffinity(0)), "packages": {name: version(name) for name in PACKAGES},
                            "ag1": probe_ag1()},
                "files_sha256": fingerprints(names)}
    with measurements(output, manifest) as get:
        records = {}
        for model in names:
            missing = [p.relative_to(ROOT).as_posix() for p in asset_paths(model) if not p.is_file()]
            if missing:
                result = {"stop_reason": "missing_local_assets", "missing_files": missing, "rows": []}
            else:
                result = get("offline", model, lambda: guarded_offline(model))
            records[model] = result
            print(f"{model}: {len(result['rows'])}/{N} rows, {result['stop_reason'] or 'finished'}", flush=True)
        write_json(output, {**manifest, "results": records})


def jgex_run(problem, name, path, observed):
    headroom = round(available_memory_mib(), 1)
    if not observed or name == "ddar":
        return {"status": "measured", "host_headroom_at_start_mib": headroom, **asdict(solve(problem, path))}
    config = json.loads(path.read_text())
    tool = config["tools"][name]
    tool["class"] = "bench.compare_external:" + ("ObservedAG1" if name == "ag1" else "ObservedHF")
    with tempfile.TemporaryDirectory(prefix="zpd-external-trace-") as scratch:
        trace = Path(scratch) / "trace.json"
        tool["options"]["trace_path"] = str(trace)
        result = asdict(solve(problem, config))
        return {"status": "measured", "host_headroom_at_start_mib": headroom,
                "events": json.loads(trace.read_text()) if trace.is_file() else [], **result}


def run_jgex(output, names, observed=False):
    data = read_problems(DATASET)
    if JGEX_NAME not in select(data, set(FAILURES.read_text().splitlines())):
        raise ValueError("The JGEX source no longer contains the paired light-grid case")
    paths = {name: ROOT / f"pipeline/configs/compare/{JGEX_DOMAIN}/{name}.json" for name in ("ddar", *names)}
    meta = {"format": "jgex_proof_search", "domain": JGEX_DOMAIN, "name": JGEX_NAME,
            "problem_sha256": hashlib.sha256(data[JGEX_NAME].encode()).hexdigest(),
            "policy_config_sha256": {name: sha256(path) for name, path in paths.items()},
            "files_sha256": fingerprints(names), "affinity": sorted(os.sched_getaffinity(0)), "cpu": cpu_name(),
            "packages": {p: version(p) for p in PACKAGES}, "host_reserve_mib": RESERVE_MIB}
    if observed:
        meta["format"] = "jgex_proof_search_with_proposer_trace"
    with measurements(output, meta) as get:
        results = {}
        for name, path in paths.items():
            budget = config_budget(path)
            need = min(budget.memory_mb, 1024) if name == "ddar" else budget.memory_mb
            missing = name != "ddar" and any(not p.is_file() for p in asset_paths(name))
            if missing:
                record = {"status": "missing_local_assets"}
            elif (headroom := available_memory_mib()) < need + RESERVE_MIB:
                record = {"status": "insufficient_host_headroom", "host_headroom_at_start_mib": round(headroom, 1)}
            else:
                record = get(JGEX_NAME, name, lambda: jgex_run(data[JGEX_NAME], name, path, observed))
            results[name] = record
            print(f"{name}: {record.get('failure_reason') or record['status']}", flush=True)
            if name == "ddar" and (record["status"] != "measured" or record["solved"]):
                break
        write_json(output, {**meta, "results": results})


def offline_metrics(result, planned):
    rows = result["rows"]
    indexed = {row["index"]: row for row in rows}
    if len(indexed) != len(rows) or not set(indexed) <= planned:
        raise ValueError("External-model rows contain duplicate or unexpected indices")
    measured = {i: row for i, row in indexed.items() if row["status"] == "measured"}
    for row in measured.values():
        if len(row["beams"]) != len(row["newclid_clauses"]) or len(row["beams"]) != len(row["strict_matches"]):
            raise ValueError("Beam predictions, translations and scores are unequal in length")
    return {
        "measured": sorted(measured),
        "planned": len(planned),
        "errors": sorted(indexed.keys() - measured.keys()),
        "missing": sorted(planned - indexed.keys()),
        "strict_top1": sum(bool(row["strict_matches"] and row["strict_matches"][0]) for row in measured.values()),
        "strict_top4": sum(any(row["strict_matches"]) for row in measured.values()),
        "beams": sum(len(row["beams"]) for row in measured.values()),
        "translated_beams": sum(sum(clauses is not None for clauses in row["newclid_clauses"])
                                for row in measured.values()),
        "median_inference_s": median(row["inference_s"] for row in measured.values()) if measured else None,
    }


def jgex_metrics(row, name):
    if row["status"] != "measured":
        return {"outcome": row["status"], "invoked": None}
    if row["solved"] == bool(row["failure_reason"]) or row["solved"] != bool(row["proof"]):
        raise ValueError("Inconsistent JGEX solver outcome")
    # A watchdog kill or child crash yields no tool counters.
    calls = row["tool_calls"].get(name)
    return {"outcome": "proved" if row["solved"] else row["failure_reason"],
            "invoked": bool(calls) if calls is not None else None,
            "search_s": round(row["wall_time"] - row["load_time"], 3), "load_s": row["load_time"],
            "peak_tree_rss_mib": row["peak_memory_mb"]}


def summarize(folder):
    completed_path = folder / "first-aux.json"
    offline_path = completed_path if completed_path.is_file() else folder / "first-aux-interrupted.json"
    offline = json.loads(offline_path.read_text())
    jgex = json.loads((folder / "circles.json").read_text())
    sample_rows = set(range(N))
    if offline["sample"] != references(sample()) or offline["beam"] != BEAM:
        raise ValueError("External-model benchmark used different validation rows or beam width")
    if jgex["name"] != JGEX_NAME or jgex["domain"] != JGEX_DOMAIN:
        raise ValueError("External-model proof search used a different JGEX input")
    metrics = {name: offline_metrics(row, sample_rows) for name, row in offline["results"].items()}
    fully_paired = sorted(set.intersection(*(set(row["measured"]) for row in metrics.values()))) if metrics else []
    search = {name: jgex_metrics(row, name) for name, row in jgex["results"].items()}
    return {"offline_source": offline_path.name, "offline_complete": completed_path.is_file(),
            "offline": metrics, "indices_measured_by_every_model": fully_paired, "jgex": search}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("inventory", "provenance", "offline", "jgex", "trace", "summary", "_worker"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--models", choices=tuple(MODELS), nargs="+", default=list(MODELS))
    args = parser.parse_args()
    if len(args.models) != len(set(args.models)):
        parser.error("Use each model once")
    if args.mode == "_worker":
        worker(args.models[0], args.output)
    elif args.mode == "inventory":
        write_json(args.output, inventory(args.models))
    elif args.mode == "provenance":
        write_json(args.output, source_provenance())
    elif args.mode == "summary":
        write_json(args.output / "summary.json", summarize(args.output))
    else:
        require_single_thread()
        if len(os.sched_getaffinity(0)) != 1:
            parser.error("Pin this CPU experiment to one logical CPU with taskset")
        os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
        if args.mode == "offline":
            run_offline(args.output, args.models)
        else:
            run_jgex(args.output, args.models, observed=args.mode == "trace")


if __name__ == "__main__":
    main()
