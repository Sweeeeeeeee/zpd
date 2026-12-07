"""Run the Geo-LM validation sweep within a cumulative 12-hour budget."""
from __future__ import annotations

import argparse
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from dataclasses import dataclass
from datetime import datetime, timezone
import errno
import gc
import importlib.util
from itertools import count
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback

import palaist
from geo_lm.config import ModelConfig

OUT = palaist.GEO_LM / "runs" / "overnight"
PROFILES = ("small", "medium-gated", "medium", "large")
BUDGET_SECONDS = 12 * 60 * 60
HEARTBEAT_SECONDS = 15
STATE_VERSION = 1


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_state(path, data):
    """Keep the previous state readable during an interruption."""
    tmp = None
    try:
        with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as stream:
            tmp = Path(stream.name)
            json.dump(data, stream, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        for retry in range(5):
            try:
                tmp.replace(path)
                break
            except PermissionError:
                if os.name != "nt" or retry == 4:
                    raise
                time.sleep(0.05)
        if os.name == "posix":
            directory = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def read_state(path, defaults):
    state = palaist.read_json(path) if path.exists() else {"version": STATE_VERSION, **defaults}
    if state.get("version") != STATE_VERSION:
        raise ValueError(f"Unrecognized overnight state format in {path}")
    return state


class Budget:
    """Count active invocations. A hard kill can lose up to one heartbeat interval."""

    def __init__(self, path):
        self.path = path
        state = read_state(path, {"active_seconds": 0.0})
        self.prior = float(state["active_seconds"])
        if not 0 <= self.prior < float("inf"):
            raise ValueError(f"Invalid active time in {path}")
        self.started = time.monotonic()
        self.deadline = self.started + max(0, BUDGET_SECONDS - self.prior)
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.heartbeat, daemon=True)

    def elapsed(self):
        return self.prior + time.monotonic() - self.started

    def save(self):
        write_state(self.path, {"version": STATE_VERSION, "active_seconds": self.elapsed(),
                                "budget_seconds": BUDGET_SECONDS, "updated_at": timestamp()})

    def heartbeat(self):
        while not self.stop.wait(HEARTBEAT_SECONDS):
            try:
                self.save()
            except OSError as exc:
                print(f"Overnight budget heartbeat could not be saved: {exc}", file=sys.__stderr__, flush=True)

    def __enter__(self):
        self.save()
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.stop.set()
        self.thread.join()
        self.save()


@dataclass(frozen=True)
class Job:
    phase: str
    profile: str
    seed: int
    steps: int
    snapshot_every: int
    snapshot_keep: int

    @property
    def name(self):
        return f"{self.phase}-{self.profile}-seed{self.seed}"


def job_rounds(config):
    seed = config["train"]["seed"]
    yield [Job("pilot", profile, seed, 1000, 250, 4) for profile in PROFILES]
    for next_seed in count(seed + 1):
        yield [Job("full", profile, next_seed, config["train"]["max_steps"], 1000, 5)
               for profile in PROFILES]


def progress(out, max_steps):
    result = {}
    log = out / "log.jsonl"
    if not log.is_file():
        return result
    with log.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.endswith("\n"):
                break
            event = json.loads(line)
            result["step"] = event["step"]
            if event["event"] == "eval" and (
                "best_val_loss" not in result or event["val_loss"] < result["best_val_loss"]
            ):
                result.update(best_val_loss=event["val_loss"], best_step=event["step"])
            if event["event"] == "finish" and event["step"] == max_steps:
                if not all((out / name).is_file() for name in ("best.pt", "last.pt")):
                    raise ValueError(f"Finished run is missing a checkpoint in {out}")
                result.update(best_checkpoint="best.pt", complete=True)
    return result


def log_message(message):
    line = f"{timestamp()}  {message}"
    with (OUT / "overnight.log").open("a", encoding="utf-8") as stream:
        print(line, file=stream)
    print(line, flush=True)


def write_handoff():
    try:
        from overnight_results import write_handoff as export_results

        export_results(OUT)
    except Exception as exc:
        message = f"Could not write SEND-RESULTS.zip: {exc}"
        try:
            log_message(message)
        except OSError:
            print(message, file=sys.stderr, flush=True)


@contextmanager
def windows_awake():
    if os.name != "nt":
        yield
        return
    import ctypes

    continuous = 0x80000000  # ES_CONTINUOUS
    system_required = 0x00000001  # ES_SYSTEM_REQUIRED
    try:
        set_execution_state = ctypes.windll.kernel32.SetThreadExecutionState
        set_execution_state.argtypes = [ctypes.c_uint32]
        set_execution_state.restype = ctypes.c_uint32
        active = bool(set_execution_state(continuous | system_required))
    except (AttributeError, OSError):
        active = False
    if not active:
        log_message("Windows did not grant the temporary request to keep the system awake.")
    try:
        yield
    finally:
        if active and not set_execution_state(continuous):
            log_message("Windows could not release the temporary sleep request.")


def attempt_paths(job, number):
    base = OUT / job.name / f"attempt-{number:03d}"
    out, console = base / "run", base / "console.log"
    if out.resolve() != out or console.resolve() != console:
        raise ValueError(f"Symlinks are not supported in overnight run paths: {base}")
    return out, console


def record_path(path):
    return path.relative_to(OUT).as_posix()


def disk_requirement(out, params, keep):
    # Old and staged best, last, retained weights and one new snapshot before pruning.
    peak = (36 + 4 * keep) * params + 256 * 1024**2
    stable = [out / "best.pt", out / "last.pt", *out.glob("step-*.pt")]
    existing = sum(path.stat().st_size for path in stable if path.is_file())
    return max(256 * 1024**2, peak - existing)


def is_oom(exc):
    message = str(exc).lower()
    phrases = ("out of memory", "can't allocate memory", "cannot allocate memory",
               "not enough memory", "cublas_status_alloc_failed")
    return (isinstance(exc, MemoryError)
            or getattr(exc, "errno", None) == errno.ENOMEM
            or type(exc).__name__ == "OutOfMemoryError"
            or any(phrase in message for phrase in phrases))


def clear_memory(device):
    gc.collect()
    import torch

    if device == "cuda":
        torch.cuda.empty_cache()
    if device == "mps":
        torch.mps.empty_cache()


def lower_microbatch(micro, effective):
    return next((value for value in range(micro - 1, 0, -1) if effective % value == 0), 0)


class ConsoleTee:
    def __init__(self, terminal, log):
        self.terminal = terminal
        self.log = log
        self.line_start = True

    def write(self, text):
        for line in text.splitlines(keepends=True):
            output = f"{timestamp()}  {line}" if self.line_start and line != "\n" else line
            self.log.write(output)
            self.terminal.write(output)
            self.line_start = line.endswith("\n")
        return len(text)

    def flush(self):
        self.log.flush()
        self.terminal.flush()

    def __getattr__(self, name):
        return getattr(self.terminal, name)


def run_job(job, args, preset, source_sha, facts, budget, state):
    model = ModelConfig.from_dict(preset["model_defaults"] | preset["models"][job.profile])
    params = model.parameter_count()
    entry = state["runs"].setdefault(job.name, {
        "phase": job.phase, "profile": job.profile, "seed": job.seed,
        "max_steps": job.steps, "parameters": params, "attempts": [],
    })

    def update(status):
        entry.update(status=status, updated_at=timestamp())
        write_state(OUT / "queue.json", state)

    def blocked(reason):
        entry["reason"] = reason
        update("blocked")
        log_message(f"{job.name} skipped. {reason}")
        return "blocked"

    def finish(attempt, out, result):
        attempt.update(result, status="complete", updated_at=timestamp())
        entry.update(step=result["step"], best_val_loss=result.get("best_val_loss"),
                     best_step=result.get("best_step"), best_checkpoint=record_path(out / "best.pt"))
        update("complete")

    attempts = entry["attempts"]
    previous = attempts[-1] if attempts else None
    if previous:
        out, _ = attempt_paths(job, previous["number"])
        result = progress(out, job.steps)
        if result.get("complete"):
            if entry["status"] != "complete":
                finish(previous, out, result)
                log_message(f"{job.name} recovered as complete")
                write_handoff()
            return "complete"
        if entry["status"] == "complete":
            raise ValueError(f"Out-of-sync overnight state for completed run {out}")

    device = facts["device"]
    if device == "cuda" and facts["free_gib"] <= 16 * params / palaist.GIB:
        return blocked("Free CUDA memory is below the model, gradients and AdamW state estimate.")

    effective = preset["effective_batch"]
    micro = palaist.microbatch_for(model, facts, None, effective)
    device_label = facts.get("accelerator", device)
    prior_ooms = [
        attempt["microbatch"]
        for run in state["runs"].values() if run["profile"] == job.profile
        for attempt in run["attempts"]
        if attempt["status"] == "oom" and attempt["accelerator"] == device_label
    ]
    if prior_ooms:
        micro = min(micro, lower_microbatch(min(prior_ooms), effective))

    while time.monotonic() < budget.deadline:
        resume = False
        if previous and previous["status"] != "oom":
            out, console = attempt_paths(job, previous["number"])
            resume = (out / "last.pt").is_file() and (out / "run.json").is_file()
            if not out.parent.exists():
                resume = True  # allocation was recorded before directory creation
            elif not resume and previous["status"] != "interrupted_before_checkpoint":
                previous.update(status="interrupted_before_checkpoint", updated_at=timestamp())
                update("pending")
                log_message(f"{job.name} preserved unfinished attempt {previous['number']} at {out.parent}")

        if resume:
            attempt = previous
            micro = attempt["microbatch"]
        else:
            if not micro:
                return blocked("This accelerator previously ran out of memory at microbatch 1.")
            number = previous["number"] + 1 if previous else 1
            out, console = attempt_paths(job, number)
            while out.parent.exists():
                number += 1
                out, console = attempt_paths(job, number)
            attempt = {"number": number, "microbatch": micro, "directory": record_path(out),
                       "console_log": record_path(console), "accelerator": device_label}

        required = disk_requirement(out, params, job.snapshot_keep)
        free = shutil.disk_usage(OUT).free
        if free < required:
            return blocked(f"Approximately {required / palaist.GIB:.2f} GiB free disk space is needed. "
                           f"{free / palaist.GIB:.2f} GiB is available.")

        if not resume:
            attempts.append(attempt)
        attempt.pop("error", None)
        entry.pop("reason", None)
        attempt.update(status="running", updated_at=timestamp())
        update("running")
        out.parent.mkdir(parents=True, exist_ok=True)
        details = f"{job.name}, microbatch {micro}, {job.steps:,} steps"
        log_message(f"{'Resuming' if resume else 'Starting'} {details}. Log: {console}")
        train_options = dict(preset["train"], max_steps=job.steps,
                             snapshot_every=job.snapshot_every, snapshot_keep=job.snapshot_keep)
        run_args = argparse.Namespace(profile=job.profile, seed=job.seed, data_dir=args.data_dir,
                                      out=out, microbatch=micro, threads=args.threads)
        with console.open("a", encoding="utf-8", buffering=1) as stream:
            print(f"\n{timestamp()}  {details}", file=stream)
            stdout = ConsoleTee(sys.stdout, stream)
            stderr = ConsoleTee(sys.stderr, stream)
            try:
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    result = palaist.run_experiment(run_args, dict(preset, train=train_options), model,
                                                    source_sha, facts, micro, deadline=budget.deadline)
            except KeyboardInterrupt:
                attempt.update(status="interrupted", updated_at=timestamp())
                update("interrupted")
                raise
            except (OSError, MemoryError, RuntimeError) as exc:
                traceback.print_exc(file=stream)
                attempt["error"] = str(exc)
                archive_write_error = "file write failed" in str(exc) or "unexpected pos" in str(exc)
                if is_oom(exc):
                    attempt.update(status="oom", updated_at=timestamp())
                    update("oom")
                elif (getattr(exc, "errno", None) == errno.ENOSPC
                      or archive_write_error and shutil.disk_usage(OUT).free < required):
                    attempt.update(status="disk_blocked", updated_at=timestamp())
                    return blocked(f"Checkpoint write ran out of disk space. See {console}")
                else:
                    attempt.update(status="error", updated_at=timestamp())
                    update("error")
                    raise
            except (ValueError, FloatingPointError):
                traceback.print_exc(file=stream)
                attempt.update(status="error", updated_at=timestamp())
                update("error")
                raise

        if attempt["status"] == "oom":
            previous = attempt
            micro = lower_microbatch(micro, effective)
            log_message(f"{details} ran out of memory. Preserved {out.parent}. "
                        + (f"Retrying at microbatch {micro}." if micro else "Trying other profiles."))
            clear_memory(device)
            continue

        observed = progress(out, job.steps)
        if result and result.get("paused"):
            attempt.update(observed, step=result["step"], status="paused", updated_at=timestamp())
            entry["step"] = result["step"]
            update("paused")
            log_message(f"{job.name} paused at step {result['step']}.")
            return "deadline"
        if not observed.get("complete"):
            raise ValueError(f"Training returned without a completion or pause record for {out}")
        finish(attempt, out, observed)
        log_message(f"{job.name} complete. Best validation loss {observed.get('best_val_loss')}.")
        write_handoff()
        return "complete"
    return "deadline"


def run_queue(args, preset):
    if OUT.resolve() != OUT:
        raise ValueError(f"Symlinks are not supported for overnight output: {OUT}")
    OUT.mkdir(parents=True, exist_ok=True)
    with palaist.locked(OUT / "queue.lock"):
        budget = Budget(OUT / "budget.json")
        if budget.prior >= BUDGET_SECONDS:
            log_message("The 12-hour overnight budget is already exhausted.")
            write_handoff()
            return 0
        try:
            with budget, windows_awake():
                return run_rounds(args, preset, budget)
        except KeyboardInterrupt:
            log_message("Overnight queue interrupted. Run the same command to continue.")
            return 130
        finally:
            write_handoff()


def run_rounds(args, preset, budget):
    state = read_state(OUT / "queue.json", {"runs": {}})
    source_sha = palaist.digest(palaist.SOURCE)
    if source_sha != preset["source_sha256"]:
        raise ValueError(f"GenesisGeo archive checksum mismatch: {palaist.SOURCE}")
    _, facts = palaist.hardware(args.device)
    palaist.show_hardware(facts)
    log_message(f"Overnight queue on {facts.get('accelerator', facts['device'])}. "
                f"{max(0, budget.deadline - time.monotonic()) / 3600:.2f} active hours left.")
    blocked_profiles = set()
    for jobs in job_rounds(preset):
        for job in jobs:
            if time.monotonic() >= budget.deadline:
                log_message("The 12-hour overnight budget is exhausted.")
                return 0
            if job.profile in blocked_profiles:
                continue
            outcome = run_job(job, args, preset, source_sha, facts, budget, state)
            if outcome == "deadline":
                log_message("The 12-hour overnight budget is exhausted.")
                return 0
            if outcome == "blocked":
                blocked_profiles.add(job.profile)
        if len(blocked_profiles) == len(PROFILES):
            log_message("The queue stopped because every profile was blocked.")
            return 2


def show_status():
    budget = read_state(OUT / "budget.json", {"active_seconds": 0.0})
    state = read_state(OUT / "queue.json", {"runs": {}})
    print(f"{budget['active_seconds'] / 3600:.2f} of 12.00 active hours used. Output: {OUT}")
    for name, run in state["runs"].items():
        detail = run.get("reason", "")
        if run["attempts"] and not detail:
            attempt = run["attempts"][-1]
            observed = progress(OUT / attempt["directory"], run["max_steps"])
            step = observed.get("step", run.get("step", 0))
            detail = f"{step:,}/{run['max_steps']:,} steps. {attempt['directory']}"
        print(f"{name}  {run['status']}  {detail}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true", help="print the job order without starting the queue")
    mode.add_argument("--status", action="store_true", help="read the current budget and run index")
    parser.add_argument("--device", default="auto", choices=("auto", "cuda", "mps", "cpu"))
    parser.add_argument("--threads", default=2, type=int)
    parser.add_argument("--data-dir", type=Path, default=palaist.SOURCE.parent)
    args = parser.parse_args(argv)
    if args.threads < 1:
        parser.error("--threads must be at least one")
    try:
        if args.status:
            show_status()
            return 0
        preset = palaist.read_json(palaist.PRESETS)
        if args.plan:
            rounds = job_rounds(preset)
            print(f"12 cumulative active hours. Output: {OUT}")
            for job in next(rounds) + next(rounds):
                print(f"{job.name}  {job.steps:,} steps")
            print("Repeat the full round with incremented seeds while time and resources allow.")
            return 0
        use_private = (os.name == "nt" and os.environ.get("ZPD_PRIVATE_RUNTIME") == "1"
                       and Path(sys.prefix).resolve() != palaist.RUNTIME_ENV.resolve())
        if use_private or importlib.util.find_spec("torch") is None:
            python = palaist.managed_python(args.device, install=False)
            if python is None:
                raise ValueError("Prepare PyTorch with python geo-lm/scripts/palaist.py --setup.")
            selected = sys.argv[1:] if argv is None else argv
            return subprocess.run([str(python), str(Path(__file__).resolve()), *selected], check=False).returncode
        return run_queue(args, preset)
    except (OSError, EOFError, ValueError, RuntimeError, FloatingPointError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
