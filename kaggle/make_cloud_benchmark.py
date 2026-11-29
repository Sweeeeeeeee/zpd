"""Generate an unattended cloud benchmark notebook from the checked-in plan."""
import argparse
import ast
import json
from pathlib import Path
from textwrap import dedent

from make_remote_notebook import PUBLIC_REVISION, notebook

PLAN = Path(__file__).with_name("cloud_benchmark_plan.json")


def source(entry, code):
    entry["source"] = dedent(code).lstrip("\n").splitlines(keepends=True)


def unattended_notebook(plan_path=PLAN):
    plan = json.loads(plan_path.read_text())
    if plan["public_revision"] != PUBLIC_REVISION or plan["archive"] != "zpd-results-cuda.zip":
        raise ValueError("The unattended plan differs from the pinned hosted source or output contract")
    assets = {name: values["revision"] for name, values in plan["external_models"].items()}
    dtypes = {values["dtype"] for values in plan["external_models"].values()}
    if len(dtypes) != 1 or plan["device"] != "cuda" or plan["deduction_device"] != "cpu":
        raise ValueError("This plan requires one consistent HF CUDA data type and CPU deduction")
    book = notebook()
    by_id = {entry["id"]: entry for entry in book["cells"]}
    source(by_id["overview"], f"""
        # Automatic ZPD proposer benchmark

        The pinned JGEX selection has {plan['expected_problem_ids']} cases. It compares {', '.join(plan['proposers'])} with deduction in three geometric domains. Deduction uses CPU. Proposers use CUDA. The notebook starts automatically, saves every measured cell, and exits before the hosted time limit to export complete and partial results.
        """)
    source(by_id["options"], "".join(by_id["options"]["source"]).replace('DEVICE = "cpu"', 'DEVICE = "cuda"')
           .replace('DOMAINS = ["full", "circles", "no_similarity"]', f'DOMAINS = {plan["domains"]!r}')
           .replace('MODELS = ["heuristics", "mini", "mini_long", "mid"]', f'MODELS = {plan["proposers"]!r}')
           .replace('HF_DTYPE = "float16"', f'HF_DTYPE = {dtypes.pop()!r}')
           .replace('HF_REVISIONS = {}', f'HF_REVISIONS = {assets!r}') + f"\nPLAN = {plan!r}\n"
           "import time\nSESSION_STARTED = time.monotonic()\n")
    source(by_id["fetch-and-verify"], "".join(by_id["fetch-and-verify"]["source"])
           .replace('SOURCE = WORKSPACE / ', 'SOURCE = Path("/tmp") / '))
    source(by_id["dependencies"], "".join(by_id["dependencies"]["source"]) + """
subprocess.run([sys.executable, '-m', 'pip', '--python', str(SOLVER_PY), 'install', 'accelerate==1.8.1'],
               cwd=SOURCE, env=RUN_ENV, check=True)
""")
    source(by_id["run-guide"], "## Automatic comparison\n\nThe hosted runtime processes batches and publishes the saved JSON reports or partial checkpoint files in the output ZIP.\n")
    source(by_id["run"], '''
        from zipfile import ZIP_DEFLATED, ZipFile

        def compare_status(*args):
            return subprocess.run(["bash", "kaggle/compare.sh", "--device", DEVICE, *args],
                                  cwd=SOURCE, env=RUN_ENV).returncode

        def cell_counts(folder):
            counts = {"deduction": 0, **{name: 0 for name in MODELS}}
            finished = []
            for domain in DOMAINS:
                complete = folder / f"{domain}.json"
                partial = folder / f"{domain}.partial.json"
                if complete.is_file():
                    finished.append(domain)
                    policies = [row["policy"] for row in json.loads(complete.read_text())["measurements"]]
                elif partial.is_file():
                    policies = [json.loads(key)[1] for key in json.loads(partial.read_text())["rows"]]
                else:
                    continue
                for policy in policies:
                    counts["deduction" if policy == "ddar" else policy] += 1
            return counts, finished

        folder = RESULTS / "comparison"
        folder.mkdir(parents=True, exist_ok=True)
        choices = ["--domains", *DOMAINS, "--models", *MODELS, "--hf-dtype", HF_DTYPE,
                   "--search-seconds", str(PLAN["search_seconds"]), "--load-seconds", str(PLAN["load_seconds"])]
        if PLAN.get("problem_ids"):
            selection = Path("/tmp") / f"{SOURCE.name}-selection.txt"
            selection.write_text("\\n".join(PLAN["problem_ids"]) + "\\n")
            choices += ["--only", str(selection)]
        deadline = SESSION_STARTED + PLAN["session_seconds"] - PLAN["save_margin_seconds"]
        # Allow an extra 120 s for startup and asset hashing and 10 s of overhead per cell.
        worst_case = PLAN["search_seconds"] + PLAN["load_seconds"] + 10
        if compare_status("--check", *choices):
            raise RuntimeError("The benchmark requires the pinned models and a working CUDA device")
        status = "time_limit_paused"
        counts, complete = cell_counts(folder)
        while len(complete) < len(DOMAINS):
            remaining = int((deadline - time.monotonic() - 120) // worst_case)
            batch = min(PLAN["batch_size"], remaining)
            if batch <= 0:
                break
            before = counts.copy()
            code = compare_status("--output", str(folder), *choices, "--max-new-cells", str(batch))
            counts, complete = cell_counts(folder)
            print(json.dumps({"measured_cells": counts, "completed_domains": complete}), flush=True)
            if code or (before == counts and len(complete) < len(DOMAINS)):
                status = "interrupted_or_failed"
                break
        if len(complete) == len(DOMAINS):
            status = "complete"
        payload = {"plan": PLAN, "status": status, "measured_cells": counts, "completed_domains": complete}
        manifest = RESULTS / "benchmark-manifest.json"
        manifest.write_text(json.dumps(payload, indent=2) + "\\n")
        archive = WORKSPACE / PLAN["archive"]
        with ZipFile(archive, "w", compression=ZIP_DEFLATED) as zipped:
            for item in (manifest, *result_files(RESULTS)):
                zipped.write(item, str(Path(RESULTS.name) / item.relative_to(RESULTS)))
        print(json.dumps(payload), flush=True)
        print(f"Exported {archive}", flush=True)
        if not any(counts.values()):
            raise RuntimeError("The benchmark saved no measurements")
        ''')
    book["cells"] = [entry for entry in book["cells"] if entry["id"] not in ("smoke-guide", "smoke", "download")]
    book["metadata"]["zpd"]["benchmark_plan"] = plan
    for entry in book["cells"]:
        if entry["cell_type"] == "code":
            ast.parse("".join(entry["source"]), filename=entry["id"])
    return book


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--plan", type=Path, default=PLAN)
    args = parser.parse_args()
    args.output.write_text(json.dumps(unattended_notebook(args.plan), ensure_ascii=False, indent=2) + "\n")
