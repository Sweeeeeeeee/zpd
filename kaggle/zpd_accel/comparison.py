"""Run the JGEX proposer comparison with an explicitly selected model device."""
import argparse
import json
import os
import platform
import signal
import subprocess
from collections import Counter
from contextlib import contextmanager
from dataclasses import asdict
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from bench.compare_configs import DOMAINS, PROPOSERS
from bench.dataset import read_problems
from bench.latvia.scan import write_json
from bench.latvia.scan_plan import ROOT, sha256
from bench.measurement_cache import measurements, require_single_thread
from pipeline.solve import solve
from zpd_accel.devices import cuda_details

DATASET = ROOT / "bench/compare_problems.txt"
CONFIG_ROOT = ROOT / "pipeline/configs/compare"
REGISTRY = ROOT / "models/registry.json"
TRAINING = ROOT / "data/genesisgeo/train.txt"
DEFAULT_POLICIES = ("heuristics", "mini", "mini_long", "mid")
HF_ADAPTER = "pipeline.hf_tool:HFLMTool"
CUDA_HF_ADAPTER = "zpd_accel.devices:CUDAHFLMTool"
CUDA_GEO_ADAPTER = "zpd_accel.devices:CUDATransformerTool"


def selected_problems(only):
    dataset = read_problems(DATASET)
    if only is None:
        return dataset
    names = only.read_text().splitlines()
    names = [name.strip() for name in names if name.strip() and not name.lstrip().startswith("#")]
    if not names or len(names) != len(set(names)):
        raise ValueError("The --only file must list distinct benchmark IDs, one per line")
    requested = set(names)
    unknown = requested - dataset.keys()
    if unknown:
        raise ValueError("Unknown JGEX IDs in --only: " + ", ".join(sorted(unknown)))
    return {name: problem for name, problem in dataset.items() if name in requested}


def required_file(path):
    if not path.is_file() or not path.stat().st_size:
        raise FileNotFoundError(f"Missing or empty input file {path}")
    return path


def hf_files(path):
    """Resolve the inference files from a local safetensors snapshot."""
    required_file(path / "config.json")
    if not any(all((path / name).is_file() and (path / name).stat().st_size for name in group)
               for group in (("tokenizer.json",), ("tokenizer.model",), ("vocab.json", "merges.txt"))):
        raise FileNotFoundError(f"Missing tokenizer files in {path}")
    weights = path / "model.safetensors"
    if weights.is_file():
        model_files = [required_file(weights)]
    else:
        index = required_file(path / "model.safetensors.index.json")
        weight_map = json.loads(index.read_text()).get("weight_map")
        if not isinstance(weight_map, dict) or not weight_map:
            raise ValueError(f"Invalid safetensors weight map in {index}")
        shards = weight_map.values()
        if any(not isinstance(shard, str) or Path(shard).name != shard or not shard.endswith(".safetensors")
               for shard in shards):
            raise ValueError(f"Invalid safetensors shard names in {index}")
        model_files = [index, *(required_file(path / shard) for shard in sorted(set(shards)))]
    text_files = [p for p in path.iterdir() if p.is_file() and p.suffix in (".json", ".txt", ".model", ".jinja")]
    return sorted(set(model_files + text_files))


def ag1_inputs(options):
    python = ROOT / options.get("python", ".venv-ag1/bin/python")
    ag = ROOT / options.get("ag_dir", "third_party/alphageometry")
    checkpoint = ROOT / options.get("ckpt", "models/ag1/ag_ckpt_vocab")
    if not os.access(python, os.X_OK):
        raise FileNotFoundError("AG1 requires the separate executable Python 3.10 environment in .venv-ag1")
    mandatory = [ag / "alphageometry.py", ag / "meliad_lib/meliad/transformer/models.py",
                 checkpoint / "geometry.757.model"]
    weights = checkpoint / "params_only.npz"
    mandatory.append(weights if weights.is_file() else checkpoint / "checkpoint_10999999")
    files = [required_file(p) for p in mandatory]
    source_files = [p for p in ag.rglob("*") if p.is_file() and p.suffix in (".py", ".gin", ".txt")
                    and ".git" not in p.relative_to(ag).parts]
    probe = """import json, platform
from importlib.metadata import version
print(json.dumps({'python': platform.python_version(), 'packages': {
    k: version(k) for k in ('jax', 'jaxlib', 'tensorflow', 'flax', 't5', 'gin-config', 'sentencepiece')}}))
"""
    try:
        runtime = json.loads(subprocess.run([str(python), "-c", probe], capture_output=True, text=True,
                                            check=True, timeout=15).stdout)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise RuntimeError("AG1's Python 3.10 environment or its pinned packages need repair") from exc
    if not runtime["python"].startswith("3.10."):
        raise ValueError(f"AG1 requires Python 3.10; its environment reports {runtime['python']}")
    return sorted(set(files + source_files)), runtime


def policy_config(domain, name, metadata, args, cuda):
    path = CONFIG_ROOT / domain / f"{name}.json"
    config = json.loads(path.read_text())
    if not config.get("strict_tools"):
        raise ValueError(f"Comparison config permits silent tool fallback: {path}")
    rules = required_file(ROOT / config["tools"]["ddar"]["options"]["config"])
    backend, files, extra = "cpu", [path, rules], {}
    kind = metadata.get("kind")
    if kind == "geo-lm":
        spec = config["tools"]["transformer"]
        files.append(required_file(ROOT / spec["options"]["checkpoint"]))
        if args.device == "cuda":
            spec["class"] = CUDA_GEO_ADAPTER
            spec["options"].pop("device", None)
            backend = "cuda:0"
        else:
            spec["options"]["device"] = "cpu"
    elif kind == "hf":
        spec = config["tools"][name]
        options = spec["options"]
        # A local snapshot is mandatory. The inherited tool cannot fetch a model during a solve.
        if options["model"] != metadata["path"] or spec.get("class") != HF_ADAPTER:
            raise ValueError(f"The Hugging Face config and local model registry disagree for {name}")
        files.extend(hf_files(ROOT / options["model"]))
        if options["prompt"] == "fewshot":
            files.append(required_file(TRAINING))
        if args.device == "cuda":
            dtype = args.hf_dtype or options.get("dtype", "bfloat16")
            if dtype == "bfloat16" and not cuda["native_bfloat16"]:
                raise ValueError("CUDA device lacks native bfloat16; choose --hf-dtype float16 or float32")
            options["dtype"] = dtype
            spec["class"] = CUDA_HF_ADAPTER
            backend = "cuda:0"
        extra["dtype"] = options.get("dtype", "bfloat16")
    elif kind == "ag1":
        assets, runtime = ag1_inputs(config["tools"][name]["options"])
        files.extend(assets)
        extra["runtime"] = runtime
    if args.memory_mib is not None:
        config["budget"]["memory_mb"] = args.memory_mib
    if args.search_seconds is not None:
        config["budget"]["time_s"] = args.search_seconds
    if args.load_seconds is not None:
        config["budget"]["load_s"] = args.load_seconds
    return config, files, dict(device=backend, **extra)


def environment(cuda):
    packages = ("newclid", "numpy", "sympy", "pydantic", "torch", "transformers", "safetensors")
    cpu = sorted({line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                  if line.startswith("model name") and ":" in line})
    return {
        "python": platform.python_version(), "packages": {package: version(package) for package in packages},
        "machine": platform.machine(), "cpu_models": cpu, "cuda": cuda,
        "thread_env": {key: 1 for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS")},
        "python_hash_seed": 0,
    }


def plan(args):
    registry = json.loads(REGISTRY.read_text())
    names = ("ddar", *args.models)
    cuda = None
    cuda_error = None
    if args.device == "cuda" and any(registry.get(name, {}).get("kind") in ("hf", "geo-lm") for name in names):
        import torch

        try:
            cuda = cuda_details(torch)
        except RuntimeError as exc:
            cuda_error = str(exc)
    runtime = environment(cuda)
    configs, inventory, statuses, problems = {}, set(), {}, []
    for domain in args.domains:
        configs[domain] = {}
        statuses[domain] = {}
        for name in names:
            metadata = registry.get(name, {})
            source = metadata.get("source") or metadata.get("path")
            try:
                if cuda_error and metadata.get("kind") in ("hf", "geo-lm"):
                    raise RuntimeError(cuda_error)
                config, files, placement = policy_config(domain, name, metadata, args, cuda)
                baseline = configs[domain].get("ddar")
                if baseline and config["tools"]["ddar"] != baseline["tools"]["ddar"]:
                    raise ValueError(f"{name} uses different deduction settings from its baseline")
            except (OSError, ValueError, KeyError, RuntimeError) as exc:
                statuses[domain][name] = dict(ready=False, reason=str(exc), source=source)
                problems.append(f"{domain}/{name}: {exc}")
            else:
                configs[domain][name] = config
                statuses[domain][name] = dict(ready=True, source=source, budget=config["budget"], **placement)
                inventory.update(files)
    return configs, inventory, statuses, problems, runtime


def fingerprints(inputs):
    files = set(inputs) | {DATASET, REGISTRY, ROOT / "bench/measurement_cache.py", ROOT / "bench/dataset.py"}
    for name in ("pipeline", "ddar", "geo-lm/geo_lm", "kaggle/zpd_accel"):
        files.update((ROOT / name).rglob("*.py"))
    return {str(path.relative_to(ROOT)): sha256(path) for path in sorted(files)}


class PauseRun(Exception):
    """Leave the current cache available for the next invocation."""


@contextmanager
def finish_current_cell():
    """Let the solver watchdog reap the active child before interrupting."""
    stop = []

    def request_stop(signum, _frame):
        if not stop:
            stop.append(signum)

    old_handlers = {signum: signal.signal(signum, request_stop) for signum in (signal.SIGINT, signal.SIGTERM)}
    try:
        yield stop
    finally:
        for signum, handler in old_handlers.items():
            signal.signal(signum, handler)


def summarize(rows, cases, policies):
    if not isinstance(rows, list):
        raise ValueError("Missing measurements in completed report")
    counts = {policy: dict(measured=0, proved=0, with_auxiliary_construction=0, failure_reasons=Counter())
              for policy in policies}
    measured = set()
    baseline_failures = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Expected a measurement record in the completed report")
        policy, name = row.get("policy"), row.get("name")
        if policy not in policies or name not in cases or (policy, name) in measured:
            raise ValueError(f"Unexpected or duplicate measurement {(policy, name)}")
        measured.add((policy, name))
        proved, proof, failure = row.get("solved"), row.get("proof"), row.get("failure_reason")
        if (not isinstance(proved, bool) or proved != bool(isinstance(proof, str) and proof)
                or proved == bool(isinstance(failure, str) and failure)):
            raise ValueError(f"Inconsistent outcome at {(policy, name)}")
        result = counts[policy]
        result["measured"] += 1
        if proved:
            depth, aux = row.get("depth"), row.get("aux")
            if not isinstance(depth, int) or not isinstance(aux, list) or depth != len(aux):
                raise ValueError(f"Inconsistent depth at {(policy, name)}")
            result["proved"] += 1
            result["with_auxiliary_construction"] += depth > 0
        else:
            result["failure_reasons"][failure] += 1
            if policy == "ddar":
                baseline_failures.add(name)
    expected = {("ddar", name) for name in cases}
    expected.update((policy, name) for policy in policies if policy != "ddar" for name in baseline_failures)
    if measured != expected:
        raise ValueError("Completed report does not cover the baseline and its unproved cases")
    return counts


def run(output, cases, configs, details, runtime, hashes, new_cells):
    with finish_current_cell() as stop:
        try:
            for domain, policies in configs.items():
                if stop:
                    raise PauseRun
                report_path = output / f"{domain}.json"
                inputs = {"schema": 1, "domain": domain, "problem_ids": list(cases), "runtime": runtime,
                          "configs": policies, "policies": details[domain], "file_sha256": hashes}
                if report_path.is_file():
                    previous = json.loads(report_path.read_text())
                    if previous.get("inputs") != inputs:
                        raise ValueError(f"Completed report at {report_path} has different inputs; choose a new output path")
                    if summarize(previous.get("measurements"), cases, policies) != previous.get("summary"):
                        raise ValueError(f"Summary disagrees with completed measurements in {report_path}")
                    print(f"Already complete: {report_path}", flush=True)
                    continue
                rows = []

                def measure(problem, policy):
                    nonlocal new_cells
                    if stop or new_cells == 0:
                        raise PauseRun
                    result = asdict(solve(problem, policies[policy]))
                    if new_cells is not None:
                        new_cells -= 1
                    return result

                with measurements(report_path, inputs) as get:
                    eligible = cases
                    for policy in policies:
                        for name, problem in eligible.items():
                            result = get(name, policy, lambda: measure(problem, policy))
                            rows.append({**result, "name": name, "policy": policy})
                            status = "proved" if result["solved"] else result["failure_reason"]
                            print(f"{domain}/{policy} {name} {status}", flush=True)
                        if policy == "ddar":
                            eligible = {row["name"]: cases[row["name"]] for row in rows if not row["solved"]}
                    write_json(report_path, {"inputs": inputs, "measurements": rows,
                                             "summary": summarize(rows, cases, policies)})
        except PauseRun:
            print("Paused after saving completed cells. Rerun with the same inputs and output directory.", flush=True)
        return 128 + stop[0] if stop else 0


def positive_int(raw):
    value = int(raw)
    if value < 1:
        raise argparse.ArgumentTypeError("must be positive")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("/kaggle/working/zpd-artifacts/proposer-comparison")
                        if Path("/kaggle/working").is_dir() else None)
    parser.add_argument("--models", nargs="+", choices=[name for name in PROPOSERS if name != "ddar"],
                        default=DEFAULT_POLICIES)
    parser.add_argument("--domains", nargs="+", choices=DOMAINS, default=DOMAINS)
    parser.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    parser.add_argument("--hf-dtype", choices=("float16", "bfloat16", "float32"))
    parser.add_argument("--search-seconds", type=positive_int)
    parser.add_argument("--load-seconds", type=positive_int)
    parser.add_argument("--memory-mib", type=positive_int, help="Override the per-case host RSS watchdog")
    parser.add_argument("--only", type=Path, help="Text file listing benchmark IDs, one per line")
    parser.add_argument("--check", action="store_true", help="Check capabilities and input files without loading models")
    parser.add_argument("--max-new-cells", type=positive_int, help="Pause after this many previously unmeasured cells")
    args = parser.parse_args()
    if not args.check and args.output is None:
        parser.error("--output is required outside a Kaggle workspace")
    if args.device == "cpu" and args.hf_dtype is not None:
        parser.error("--hf-dtype applies to CUDA comparisons")
    if len(set(args.models)) != len(args.models) or len(set(args.domains)) != len(args.domains):
        parser.error("Specify each model and domain once")
    try:
        require_single_thread()
        if os.environ.get("HF_HUB_OFFLINE") != "1" or os.environ.get("TRANSFORMERS_OFFLINE") != "1":
            raise ValueError("Use bash kaggle/compare.sh to set offline model and solver environment variables")
        cases = selected_problems(args.only)
        configs, files, statuses, errors, runtime = plan(args)
        if args.check:
            print(json.dumps({"cases": len(cases), "runtime": runtime, "domains": statuses}, indent=2))
            return 2 if errors else 0
        if errors:
            parser.error("; ".join(errors))
        return run(args.output, cases, configs, statuses, runtime, fingerprints(files), args.max_new_cells)
    except (ValueError, OSError, PackageNotFoundError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
