"""Save each completed follow-up measurement while keeping the published report atomic."""
import fcntl
import json
import os
from contextlib import contextmanager

from bench.latvia.scan import write_json


def require_single_thread():
    for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        if os.environ.get(key) != "1":
            raise ValueError(f"Run this experiment with {key}=1")
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise ValueError("Run this experiment with PYTHONHASHSEED=0")


@contextmanager
def measurements(output, inputs):
    """Resume only when the sample, solver configuration and runtime still match."""
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(".partial.json")
    lock_path = output.with_suffix(".lock")
    with lock_path.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if output.exists():
            raise FileExistsError(f"Completed report exists at {output}; choose a new path to repeat the experiment")
        cache = json.loads(temporary.read_text()) if temporary.exists() else {"inputs": inputs, "rows": {}}
        if cache["inputs"] != inputs:
            raise ValueError(f"The saved inputs for {output} changed; use a new output path")

        def get(name, condition, measure):
            key = json.dumps([name, condition])
            if key not in cache["rows"]:
                cache["rows"][key] = measure()
                write_json(temporary, cache)
            return cache["rows"][key]

        yield get
        if output.is_file():
            temporary.unlink(missing_ok=True)
