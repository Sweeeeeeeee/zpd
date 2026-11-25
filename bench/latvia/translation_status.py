"""Checks, solver runs and the tracking table for the Latvian translations (task 7.5).

Layout (all under problems/latvia/geometry_translated/):
    _work/A/<rel>.txt, _work/B/<rel>.txt   the two independent translations
    _work/C/<rel>.<V>.txt                  back-translation of version V (agent C)
    _work/D/<rel>.<V>.txt                  first line `same` or `different: ...` (agent D)
    _work/checks/<rel>.<V>.json            check_figure + dof result (cached by file hash)
    _work/solve/<rel>.<V>.json             solver result in the full domain (cached by hash)
    status.csv                             one row per working-set problem
    <rel>.txt                              the accepted translation (A by default, or the selected version)

    python -m bench.latvia.translation_status checks   # run check_figure and dof where stale
    python -m bench.latvia.translation_status solve    # full domain, 60 s, where stale
    python -m bench.latvia.translation_status status   # write status.csv, copy accepted ones

<rel> is the problem's path under problems/latvia/geometry/ without .md.
Accepted automatically: both versions translated, both pass both checks, D says
`same` for both, and the solver gives the same solved/unsolved result for both.
Everything else is flagged with the reasons; a decision in decisions.csv
(id, reviewer, decision = `accept A` / `accept B` / `reject: ...` / `fix: ...`, reason)
overrides the automatic one.
"""

from __future__ import annotations

import argparse
import csv
import fcntl
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GT = ROOT / "problems/latvia/geometry_translated"
WORK = GT / "_work"
PY = sys.executable
VERSIONS = ("A", "B")
DEFAULT_CONFIG = "pipeline/configs/domains/full.json"


def working_set() -> list[dict]:
    with open(GT / "working_set.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        # The study ID identifies the frozen translation. The linked original
        # can move when an official source corrects a catalog attribution.
        r["rel"] = str(Path(r["id"]).relative_to("latvia"))
    return rows


def problem_line(path: Path) -> str | None:
    lines = [ln.strip() for ln in path.read_text().splitlines() if ln.strip() and not ln.startswith("#")]
    return lines[0] if len(lines) == 1 else None


def untranslatable(path: Path) -> str | None:
    for ln in path.read_text().splitlines():
        if ln.lower().startswith("# untranslatable"):
            return ln.split(":", 1)[-1].strip()
    return None


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def cached(out: Path, h: str) -> dict | None:
    if out.exists():
        d = json.loads(out.read_text())
        if d.get("hash") == h:
            return d
    return None


def cached_solve(out: Path, source_hash: str, config: str, time_s: float) -> dict | None:
    result = cached(out, source_hash)
    if result and result.get("config") == config and result.get("time_s") == time_s:
        if isinstance(result.get("solved"), bool) and "crash" not in str(result.get("failure")).lower():
            return result
    return None


def versions(rel: str):
    for v in VERSIONS:
        p = WORK / v / f"{rel}.txt"
        if p.exists():
            yield v, p


def enough_drawings(record: dict) -> bool:
    """Older successful caches counted any number of built figures as a pass."""
    if not record.get("figure_ok"):
        return True
    if "built" in record:
        return record["built"] >= 4
    count = re.search(r"goal holds in all (\d+) drawings?", record.get("figure", ""))
    return bool(count and int(count[1]) >= 4)


def cached_figure(path, source_hash):
    record = cached(path, source_hash)
    return record if record and enough_drawings(record) else None


def check_drawings(path):
    for seeds in (6, 12):
        fig = subprocess.run([PY, "-m", "pipeline.check_figure", "-f", str(path), "--seeds", str(seeds)],
                             cwd=ROOT, capture_output=True, text=True, timeout=600)
        lines = fig.stdout.strip().splitlines()
        last = lines[-1] if lines else "CHECK no numerical result"
        built = sum(bool(re.match(r"^seed \d+: min point distance ", line)) for line in lines)
        ok = fig.returncode == 0 and last.startswith("OK")
        if seeds == 6 and fig.returncode == 0 and built == 0 and "figure could not be built" in last:
            continue
        if not ok or built >= 4:
            return {"figure_ok": ok, "figure": last, "seeds": seeds, "built": built}
    return {"figure_ok": False, "figure": f"CHECK only {built} of {seeds} drawings built; four required",
            "seeds": seeds, "built": built}


def run_checks(rows: list[dict]) -> None:
    for r in rows:
        for v, p in versions(r["rel"]):
            out = WORK / "checks" / f"{r['rel']}.{v}.json"
            h = digest(p)
            if cached_figure(out, h) or problem_line(p) is None:
                continue
            drawing = check_drawings(p)
            dof = subprocess.run([PY, "-m", "pipeline.dof", str(p.relative_to(ROOT))],
                                 cwd=ROOT, capture_output=True, text=True)
            d = {"hash": h, **drawing, "dof_ok": dof.returncode == 0 and dof.stdout.startswith("OK"),
                 "dof": dof.stdout.strip()}
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(d, indent=1))
            print(f"{r['rel']} {v}: figure {'ok' if d['figure_ok'] else 'FAIL'}, dof {'ok' if d['dof_ok'] else 'FAIL'}", flush=True)


def run_solve(rows: list[dict], config: str, time_s: float) -> None:
    from pipeline.solve import Budget, solve

    for r in rows:
        for v, p in versions(r["rel"]):
            out = WORK / "solve" / f"{r['rel']}.{v}.json"
            h = digest(p)
            problem = problem_line(p)
            if cached_solve(out, h, config, time_s) or problem is None:
                continue
            try:
                res = solve(problem, config, Budget(time_s=time_s, memory_mb=2048))
                d = {"solved": res.solved, "wall_time": round(res.wall_time, 1), "depth": res.depth,
                     "failure": getattr(res, "failure_reason", None)}
            except Exception as e:  # noqa: BLE001 - record and go on
                d = {"solved": None, "error": repr(e)[:300]}
            d.update(hash=h, config=config, time_s=time_s)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(d, indent=1))
            print(f"{r['rel']} {v}: solved={d['solved']} {d.get('wall_time', '')}", flush=True)


def verdict(rel: str, v: str) -> str:
    p = WORK / "D" / f"{rel}.{v}.txt"
    return p.read_text().strip().splitlines()[0].strip() if p.exists() and p.read_text().strip() else ""


def write_status(rows: list[dict], config: str = DEFAULT_CONFIG, time_s: float = 60,
                 *, partial: bool = False) -> None:
    # Parallel reviewers can update disjoint IDs through --only.
    directory = os.open(GT, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX)
        _write_status(rows, config, time_s, partial)
    finally:
        os.close(directory)


def _write_status(rows, config, time_s, partial):
    out = GT / "status.csv"
    old = {}
    if out.exists():
        with open(out, newline="") as f:
            old = {r["id"]: r for r in csv.DictReader(f)}
    # decisions.csv (id, reviewer, decision, reason): settled disagreements and the user's
    # review; the last row for an id wins and overrides the automatic result
    dec = {}
    if (GT / "decisions.csv").exists():
        with open(GT / "decisions.csv", newline="") as f:
            dec = {r["id"]: r for r in csv.DictReader(f)}
    fields = ["id", "pilot", "stage", "auto", "flags", "dof_A", "dof_B", "solved_A", "solved_B",
              "D_A", "D_B", "reviewer", "decision"]
    table = []
    copies = []
    withdrawals = []
    for r in rows:
        rel, row = r["rel"], {"id": r["id"], "pilot": r["pilot"]}
        flags, have = [], dict(versions(rel))
        for v in VERSIONS:
            p = have.get(v)
            if p is None:
                flags.append(f"{v} missing")
                continue
            if (why := untranslatable(p)) is not None:
                flags.append(f"{v} untranslatable: {why}")
                continue
            c = cached_figure(WORK / "checks" / f"{rel}.{v}.json", digest(p)) or {}
            s = cached_solve(WORK / "solve" / f"{rel}.{v}.json", digest(p), config, time_s) or {}
            row[f"dof_{v}"] = c.get("dof", "").split(": ", 1)[-1]
            row[f"solved_{v}"] = s.get("solved", "")
            row[f"D_{v}"] = verdict(rel, v)
            if not c:
                flags.append(f"{v} not checked")
            elif not (c["figure_ok"] and c["dof_ok"]):
                flags.append(f"{v} check failed")
            if not s:
                flags.append(f"{v} not solved yet")
            if not row[f"D_{v}"]:
                flags.append(f"{v} no back-translation")
            elif not row[f"D_{v}"].lower().startswith("same"):
                flags.append(f"{v} back-translation differs")
        if not flags and row["solved_A"] != row["solved_B"]:
            flags.append("solver results differ")
        row["auto"] = "accept" if not flags else "review"
        row["flags"] = "; ".join(flags)
        prev = old.get(r["id"], {})
        d = dec.get(r["id"], prev)
        row["reviewer"], row["decision"] = d.get("reviewer", ""), d.get("decision", "")
        decision = row["decision"].strip().lower()
        if decision in ("accept", "accept a", "accept b") or (not decision and row["auto"] == "accept"):
            v = "B" if decision == "accept b" else "A"
            source = have.get(v)
            if source is None or untranslatable(source) is not None or problem_line(source) is None:
                raise ValueError(f"{r['id']}: cannot accept {v} without a construction")
            target = GT / f"{rel}.txt"
            previous_version = "B" if prev.get("decision", "").strip().lower() == "accept b" else "A"
            # The published file can have later source-audit notes than the A/B response.
            if (prev.get("stage") != "accepted" or previous_version != v or not target.exists()
                    or problem_line(target) != problem_line(source)):
                copies.append((source, target))
            row["stage"] = "accepted"
        elif decision == "reject" or decision.startswith("reject:"):
            row["stage"] = "rejected"
        elif decision == "fix" or decision.startswith("fix:"):
            row["stage"] = "review"
        elif decision:
            raise ValueError(f"{r['id']}: unknown translation decision {decision!r}")
        else:
            row["stage"] = "review" if have else "to translate"
        target = GT / f"{rel}.txt"
        if row["stage"] != "accepted" and target.is_file() and r["id"] in old:
            withdrawals.append((rel, target))
        table.append(row)
    # Validate all decisions before replacing accepted copies or the register.
    for source, target in copies:
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as temp:
            staged = Path(temp.name)
        try:
            shutil.copyfile(source, staged)
            staged.chmod(stat.S_IMODE((target if target.exists() else source).stat().st_mode))
            staged.replace(target)
        finally:
            staged.unlink(missing_ok=True)
    if partial:
        old.update((r["id"], r) for r in table)
        table = list(old.values())
    with tempfile.NamedTemporaryFile("w", dir=out.parent, newline="", delete=False) as f:
        temp_path = Path(f.name)
        try:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(table)
            f.flush()
            if out.exists():
                temp_path.chmod(stat.S_IMODE(out.stat().st_mode))
            temp_path.replace(out)
        finally:
            temp_path.unlink(missing_ok=True)
    # Keep annotated former acceptances recoverable, outside folders used for solving.
    # The register already excludes them. An interrupted withdrawal is retried on the next run.
    for rel, target in withdrawals:
        fingerprint = hashlib.sha256(target.read_bytes()).hexdigest()
        archive = WORK / "withdrawn" / fingerprint / f"{rel}.txt"
        archive.parent.mkdir(parents=True, exist_ok=True)
        target.replace(archive)
    n = {}
    for row in table:
        n[row["stage"]] = n.get(row["stage"], 0) + 1
    print(f"{out.relative_to(ROOT)}: " + ", ".join(f"{k} {v}" for k, v in sorted(n.items())))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["checks", "solve", "status"])
    ap.add_argument("--config", default=DEFAULT_CONFIG)
    ap.add_argument("--time", type=float, default=60.0)
    ap.add_argument("--only", help="ids containing this text")
    ap.add_argument("--shard", default="0/1", help="i/n: only every n-th problem, starting at i (parallel workers)")
    a = ap.parse_args()
    rows = [r for r in working_set() if not a.only or a.only in r["id"]]
    i, n = map(int, a.shard.split("/"))
    if a.what != "status":
        rows = rows[i::n]
    if a.what == "checks":
        run_checks(rows)
    elif a.what == "solve":
        run_solve(rows, a.config, a.time)
    else:
        partial = bool(a.only)
        if partial and not (GT / "status.csv").exists():
            rows = working_set()
        write_status(rows, a.config, a.time, partial=partial)


if __name__ == "__main__":
    main()
