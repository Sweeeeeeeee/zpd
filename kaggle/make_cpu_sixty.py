"""Prepare a private time-bounded CPU comparison on the 60 public JGEX inputs."""
import ast
import json
from pathlib import Path
import sys

from make_cloud_benchmark import source, unattended_notebook
from make_remote_notebook import notebook

PLAN = Path(__file__).with_name("cloud_cpu_sixty_plan.json")


def build(plan_path=PLAN):
    plan = json.loads(plan_path.read_text())
    template = unattended_notebook(PLAN.with_name("cloud_external_pilot_plan.json"))
    cells = {c["id"]: c for c in template["cells"]}
    base = {c["id"]: c for c in notebook()["cells"]}
    source(cells["overview"], "# Two CPU proposers on sixty JGEX problems\n\nThree independent domain runs use the pinned public dataset. Each evaluates a contemporary deduction control before testing the two proposers on eligible problems.")
    if plan["proposers"] != ["smollm2_360m", "smollm2_135m"]:
        source(cells["overview"], "# GenesisGeo and Qwen on sixty JGEX problems\n\nThree independent CPU lanes run the deduction controls and then test the three pinned public models on unsuccessful controls, preserving partial records before the study deadline.")
    options = "".join(base["options"]["source"])
    guard = ("from datetime import datetime, timezone\nimport time\nSESSION_STARTED=time.monotonic()\n"
             f"PLAN = {plan!r}\n"
             "if datetime.now(timezone.utc) >= datetime.fromisoformat(PLAN['latest_start_utc']):\n"
             "    raise SystemExit('Study window closed before allocation')\n")
    options += "\nMODELS = PLAN['proposers']\nHF_REVISIONS = {k: v['revision'] for k, v in PLAN['external_models'].items()}\n"
    source(cells["options"], guard + options)
    source(cells["dependencies"], "".join(base["dependencies"]["source"]))
    # The restore cell's result_files function selects complete or partial domain JSON.
    source(cells["run"], '''
        import signal
        from zipfile import ZIP_DEFLATED, ZipFile
        folder = RESULTS / "comparison"
        folder.mkdir(parents=True, exist_ok=True)
        selection = Path("/tmp") / "zpd-fixed-sixty.txt"
        selection.write_text("\\n".join(PLAN["problem_ids"]) + "\\n")
        allowed = sorted(os.sched_getaffinity(0))
        start = time.monotonic()
        deadline = min(SESSION_STARTED + PLAN["session_seconds"], start + max(0.0,
                    (datetime.fromisoformat(PLAN["absolute_stop_utc"]) - datetime.now(timezone.utc)).total_seconds()))
        stop_launching = deadline - PLAN["save_margin_seconds"]
        processes = {}
        for index, domain in enumerate(DOMAINS):
            cpu = allowed[index % len(allowed)]
            command = ["taskset", "-c", str(cpu), "bash", "kaggle/compare.sh", "--device", DEVICE,
                       "--domains", domain, "--models", *MODELS, "--only", str(selection),
                       "--output", str(folder), "--load-seconds", str(PLAN["load_seconds"]),
                       "--search-seconds", str(PLAN["search_seconds"])]
            processes[domain] = subprocess.Popen(command, cwd=SOURCE, env=RUN_ENV)
        while time.monotonic() < stop_launching and any(p.poll() is None for p in processes.values()):
            time.sleep(5)
        for proc in processes.values():
            if proc.poll() is None:
                proc.send_signal(signal.SIGTERM)
        for proc in processes.values():
            proc.wait(timeout=max(1,deadline-time.monotonic()-15))
        counts = {"deduction": 0, **dict.fromkeys(MODELS, 0)}
        completed = []
        for domain in DOMAINS:
            path = folder / f"{domain}.json"
            partial = folder / f"{domain}.partial.json"
            if path.is_file():
                completed.append(domain)
                rows = [r["policy"] for r in json.loads(path.read_text())["measurements"]]
            elif partial.is_file():
                rows = [json.loads(k)[1] for k in json.loads(partial.read_text())["rows"]]
            else:
                rows = []
            for policy in rows:
                counts["deduction" if policy=="ddar" else policy] += 1
        status = "complete" if completed == DOMAINS else "time_limit_paused"
        if status != "complete" and any(p.returncode not in (0, 75) for p in processes.values()):
            status = "interrupted_or_failed"
        manifest = RESULTS / "benchmark-manifest.json"
        payload = dict(plan=PLAN,status=status,measured_cells=counts,completed_domains=completed)
        manifest.write_text(json.dumps(payload, indent=2) + "\\n")
        with ZipFile(WORKSPACE / PLAN["archive"], "w", compression=ZIP_DEFLATED) as archive:
            for item in (manifest, *result_files(RESULTS)):
                archive.write(item, str(Path(RESULTS.name) / item.relative_to(RESULTS)))
        print("Measurement counts", counts, status, flush=True)
        if not sum(counts.values()):
            raise RuntimeError("No measurements were saved")
    ''')
    template["metadata"]["zpd"]["benchmark_plan"] = plan
    for c in template["cells"]:
        if c["cell_type"] == "code":
            ast.parse("".join(c["source"]), filename=c["id"])
    return template


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(build(Path(sys.argv[2]) if len(sys.argv) > 2 else PLAN), ensure_ascii=False, indent=2) + "\n")
