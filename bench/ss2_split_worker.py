"""Run one low-priority lane of the host-labelled final-case comparison."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import fcntl
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline.solve import solve


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def save(path, row):
    path.parent.mkdir(parents=True, exist_ok=True)
    staging = path.with_suffix(".tmp")
    staging.write_text(json.dumps(row, ensure_ascii=False, indent=2) + "\n")
    staging.replace(path)


def measure(plan_path, manifest_path, out, lane):
    plan = json.loads(plan_path.read_text())
    manifest = json.loads(manifest_path.read_text())
    spec = plan["lanes"][lane]
    if digest(manifest_path) != plan["manifest_sha256"] or platform.machine() != spec["architecture"]:
        raise ValueError("Unexpected study manifest or architecture")
    if set(os.sched_getaffinity(0)) != {spec["cpu"]} or os.nice(0) != spec["nice"]:
        raise ValueError("Unexpected affinity or priority")
    hashes = manifest["files_sha256"]
    checked = set()

    def verify(path):
        if path not in checked:
            if digest(ROOT / path) != hashes[path]:
                raise ValueError(f"Changed input {path}")
            checked.add(path)

    for name in hashes:
        if name.startswith(("pipeline/", "ddar/", "geo-lm/geo_lm/")) or name in ("bench/compare_problems.txt","data/genesisgeo/train.txt"):
            verify(name)
    if lane == "x86":
        for name in hashes:
            if name.startswith(("third_party/alphageometry/", "models/ag1/")):
                verify(name)
    dataset = (ROOT / "bench/compare_problems.txt").read_text().splitlines()
    dataset = [s.strip() for s in dataset if s.strip()]
    texts = dict(zip(dataset[::2],dataset[1::2],strict=True))
    environment = dict(machine=platform.machine(), python=platform.python_version(), cpu=spec["cpu"],
                       nice=os.nice(0), packages={p:version(p) for p in ("torch","transformers","newclid","sympy","numpy","pydantic","safetensors")},
                       thread_env={k:os.environ.get(k) for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS")})
    if set(environment["thread_env"].values())!={"1"}:
        raise ValueError("Expected one numerical thread")
    if lane == "ss2":
        # Match the portable Newclid Python source and packaged resources to the local installation.
        import newclid
        installed = Path(newclid.__file__).parent
        for rel, expected in plan["newclid_files"].items():
            if digest(installed / rel) != expected:
                raise ValueError(f"Newclid source mismatch: {rel}")
    save(out/"environment.json",environment)
    for item in spec["items"]:
        domain,name,policy=item
        path=out/"records"/domain/policy/(name+".json")
        if path.exists():
            continue
        cfg=manifest["configs"][domain][policy]
        if policy not in ("ddar","ag1"):
            folder = cfg["tools"][policy]["options"]["model"]+"/"
            for model_file in (f for f in hashes if f.startswith(folder)):
                for _ in range(150):
                    if (ROOT/model_file).is_file():
                        break
                    time.sleep(2)
                verify(model_file)
        reserve=cfg["budget"]["memory_mb"]+spec["room_mib"]
        while int(next(l.split()[1] for l in Path("/proc/meminfo").read_text().splitlines() if l.startswith("MemAvailable:")))//1024 < reserve:
            time.sleep(4)
        result=asdict(solve(texts[name],cfg))
        failure=(result["failure_reason"] or "").lower()
        if any(s in failure for s in ("modulenotfound","no module named","importerror","cannot import","worker exited","not found","traceback","tool init","tool load","failed to load")):
            raise RuntimeError(f"Setup or worker error on {item}: {failure[:350]}")
        record=dict(lane=lane,domain=domain,name=name,policy=policy,manifest_sha256=plan["manifest_sha256"],
                    plan_sha256=digest(plan_path),worker_sha256=digest(Path(__file__)),environment_sha256=digest(out/"environment.json"),
                    saved_utc=datetime.now(timezone.utc).isoformat(),result=result)
        save(path,record)
        print(lane,domain,name,policy,result["failure_reason"] or "proved",flush=True)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lane",choices=("ss2","x86"));parser.add_argument("plan",type=Path)
    parser.add_argument("manifest",type=Path);parser.add_argument("output",type=Path)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    with (args.output/".run.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
        measure(args.plan,args.manifest,args.output,args.lane)
