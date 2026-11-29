"""Generate the small cloud handoff from an explicit list of benchmark sources."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
from textwrap import dedent

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "kaggle/remote_benchmark.ipynb"
PUBLIC_REPO = "https://github.com/Sweeeeeeeee/zpd.git"
PUBLIC_REVISION = "678137aebd488782e04ba09b98388022bbe6f333"
OVERLAY_FILES = (
    "bench/measurement_cache.py",
    "kaggle/compare.sh",
    "kaggle/setup_benchmark.sh",
    "kaggle/zpd_accel/__init__.py",
    "kaggle/zpd_accel/comparison.py",
    "kaggle/zpd_accel/devices.py",
)
PUBLIC_PATHS = (
    "/bench/__init__.py", "/bench/store.py", "/bench/compare_configs.py", "/bench/compare_problems.txt",
    "/bench/dataset.py", "/bench/latvia/__init__.py", "/bench/latvia/scan.py", "/bench/latvia/scan_plan.py",
    "/bench/latvia/translation_status.py", "/pipeline/*.py", "/pipeline/configs/compare/",
    "/ddar/*.py", "/ddar/configs/domains/", "/models/registry.json", "/data/genesisgeo/train.txt.gz",
    "/geo-lm/pyproject.toml", "/geo-lm/geo_lm/", "/geo-lm/runs/mini/best.pt", "/geo-lm/runs/mini_long/best.pt",
    "/geo-lm/runs/mid/best.pt",
)


def cell(kind, name, content):
    body = {"cell_type": kind, "id": name, "metadata": {}, "source": dedent(content).lstrip("\n").splitlines(keepends=True)}
    if kind == "code":
        body.update(execution_count=None, outputs=[])
    return body


def overlay_cell():
    statements = ["# Reviewable source overlay from the local checkout.\n", "OVERLAY = {}\n"]
    manifest = {}
    for name in OVERLAY_FILES:
        path = ROOT / name
        if path != path.resolve(strict=True) or path.stat().st_size > 80 * 1024:
            raise ValueError(f"Unexpected overlay path or size for {name}")
        content = path.read_bytes().decode("utf-8")
        if "\x00" in content or "\r" in content or not content.endswith("\n"):
            raise ValueError(f"Expected UTF-8 text with LF endings at {name}")
        digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
        manifest[name] = digest
        source_literal = repr(content) if "'''" in content else f"r'''{content}'''"
        statements.append(f"\nOVERLAY[{name!r}] = ({digest!r}, {source_literal})\n")
    return cell("code", "overlay-source", "".join(statements)), manifest


def notebook():
    overlay, manifest = overlay_cell()
    overlay_id = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()[:12]
    manifest_lines = "\n".join(f"- `{name}` · `{digest}`" for name, digest in manifest.items())
    cells = [
        cell("markdown", "overview", f"""
        # ZPD geometry proposer benchmark

        Import this notebook into a private Kaggle or Google Colab notebook with Internet access. Choose a CPU runtime or an available NVIDIA GPU. Run through **Smoke comparison** first, then run **Continue comparison** in batches. All dependency installation, public artifact downloads, and benchmark computation happen on the hosted runtime.

        The source checkout is pinned to [`{PUBLIC_REVISION[:12]}` on GitHub]({PUBLIC_REPO.removesuffix('.git')}/tree/{PUBLIC_REVISION}). Only the six text files listed below are overlaid. The corpus and Geo-LM checkpoints come from the pinned public checkout. [Kaggle notebook documentation](https://www.kaggle.com/docs/notebooks) · [Colab FAQ](https://research.google.com/colaboratory/faq.html)
        """),
        cell("code", "options", '''
        from pathlib import Path
        import hashlib
        import json
        import os
        import re
        import shutil
        import subprocess
        import sys
        from textwrap import dedent

        # Use "cpu" on a CPU runtime, or "cuda" after choosing an NVIDIA accelerator.
        DEVICE = "cpu"
        DOMAINS = ["full", "circles", "no_similarity"]
        MODELS = ["heuristics", "mini", "mini_long", "mid"]
        HF_DTYPE = "float16"  # Applies to optional HF models on a CUDA run.
        HF_REVISIONS = {}  # Optional mapping from policy to a 40-character public Hugging Face commit SHA.
        BATCH_CELLS = 12
        ONLY_IDS = []  # An empty list selects all 60 JGEX problems. Else use exact IDs from bench/compare_problems.txt.

        KAGGLE = Path("/kaggle/working").is_dir()
        try:
            import google.colab
            COLAB = Path("/content").is_dir()
        except ImportError:
            COLAB = False
        if not KAGGLE and not COLAB:
            raise RuntimeError("Run this notebook in a hosted Kaggle or Colab runtime")
        WORKSPACE = Path("/kaggle/working" if KAGGLE else "/content").resolve()
        RESULTS = WORKSPACE / f"zpd-results-{DEVICE}"
        RESTORE_FROM = None  # Optional path to a saved zpd-results-* directory, e.g. from Kaggle Input or mounted Drive.
        BACKUP_TO = None  # Optional durable directory for a copy after each batch. Keep active results on the Linux workspace.
        if DEVICE not in ("cpu", "cuda"):
            raise ValueError("DEVICE must be cpu or cuda")
        if not 0 < BATCH_CELLS:
            raise ValueError("BATCH_CELLS must be positive")
        '''),
        cell("markdown", "overlay-manifest", "## Local benchmark overlay\n\nEach file is shown below as text and checked against this SHA-256 manifest.\n\n" + manifest_lines + "\n"),
        overlay,
        cell("code", "fetch-and-verify", f'''
        PUBLIC_REPO = {PUBLIC_REPO!r}
        PUBLIC_REVISION = {PUBLIC_REVISION!r}
        PUBLIC_PATHS = {PUBLIC_PATHS!r}
        OVERLAY_MANIFEST = {manifest!r}
        SOURCE = WORKSPACE / "zpd-source-{PUBLIC_REVISION[:12]}-{overlay_id}"
        if set(OVERLAY) != set(OVERLAY_MANIFEST):
            raise ValueError("The overlay includes unexpected or missing files")
        for name, (digest, source_text) in OVERLAY.items():
            if digest != OVERLAY_MANIFEST[name] or hashlib.sha256(source_text.encode("utf-8")).hexdigest() != digest:
                raise ValueError(f"Overlay checksum mismatch: {{name}}")

        def git(*args, **kwargs):
            return subprocess.run(["git", "-C", str(SOURCE), *args], check=True, text=True,
                                  env={{**os.environ, "GIT_TERMINAL_PROMPT": "0"}}, **kwargs)

        if not SOURCE.exists():
            SOURCE.mkdir()
            git("init", "-q")
            git("remote", "add", "origin", PUBLIC_REPO)
            git("config", "remote.origin.promisor", "true")
            git("config", "remote.origin.partialclonefilter", "blob:none")
        elif not (SOURCE / ".git").is_dir():
            raise ValueError(f"Existing source path is not the expected checkout: {{SOURCE}}")
        if git("remote", "get-url", "origin", capture_output=True).stdout.strip() != PUBLIC_REPO:
            raise ValueError("Existing source checkout has a different origin")
        current = subprocess.run(["git", "-C", str(SOURCE), "rev-parse", "--verify", "HEAD"],
                                 capture_output=True, text=True)
        if current.returncode != 0:
            git("fetch", "--depth=1", "--filter=blob:none", "origin", PUBLIC_REVISION)
            git("sparse-checkout", "set", "--no-cone", "--stdin", input="\\n".join(PUBLIC_PATHS) + "\\n")
            git("checkout", "--detach", PUBLIC_REVISION)
        if git("rev-parse", "HEAD", capture_output=True).stdout.strip() != PUBLIC_REVISION:
            raise ValueError("Expected the pinned published source commit")
        if git("status", "--porcelain", "--untracked-files=no", capture_output=True).stdout:
            raise ValueError("The public source checkout contains modified tracked files")
        for name, (digest, source_text) in OVERLAY.items():
            target = SOURCE / name
            if target.resolve() != target:
                raise ValueError(f"Unexpected symlink in overlay target {{target}}")
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                target.write_bytes(source_text.encode("utf-8"))
            if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
                raise ValueError(f"Overlay target differs from the notebook: {{target}}")
        print(f"Verified public checkout {{PUBLIC_REVISION}} with {{len(OVERLAY)}} local files")
        '''),
        cell("markdown", "prepare", "## Prepare the hosted solver\n\nThe runtime must provide PyTorch. A CUDA selection must pass the actual device probe in the smoke step. Enable Internet access for setup and any optional public model downloads.\n"),
        cell("code", "dependencies", '''
        SOLVER_PY = SOURCE / ".venv-newclid/bin/python"
        setup_env = {**os.environ, "PYTHON": sys.executable, "ZPD_VENV": str(SOLVER_PY.parent.parent),
                     "ZPD_USE_HOST_PIP": "1"}
        subprocess.run(["bash", "kaggle/setup_benchmark.sh"], cwd=SOURCE, env=setup_env, check=True)
        RUN_ENV = {**os.environ, "PYTHON": str(SOLVER_PY), "PYTHONPATH": str(SOURCE / "kaggle"),
                   "PYTHONHASHSEED": "0", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}
        '''),
        cell("code", "optional-hf", '''
        # Skip public downloads unless you explicitly filled HF_REVISIONS in the configuration cell.
        if HF_REVISIONS:
            fetch_code = """
            import json
            import sys
            from huggingface_hub import snapshot_download

            result = snapshot_download(repo_id=sys.argv[1], revision=sys.argv[2], token=False,
                                       allow_patterns=['*.json', '*.safetensors', '*.txt', '*.model', '*.jinja'])
            print(json.dumps(result))
            """
            registry = json.loads((SOURCE / "models/registry.json").read_text())
            for policy, revision in HF_REVISIONS.items():
                if policy not in MODELS or registry.get(policy, {}).get("kind") != "hf" or not re.fullmatch(r"[0-9a-f]{40}", revision):
                    raise ValueError(f"Choose a selected public HF policy and an exact commit for {policy}")
                spec = registry[policy]
                response = subprocess.run([str(SOLVER_PY), "-c", dedent(fetch_code), spec["source"], revision],
                                          cwd=SOURCE, env=RUN_ENV, stdout=subprocess.PIPE, text=True, check=True)
                snapshot = Path(json.loads(response.stdout))
                target = SOURCE / spec["path"]
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.exists() or target.is_symlink():
                    if target.resolve() != snapshot.resolve():
                        raise ValueError(f"An existing snapshot at {target} uses different weights")
                else:
                    target.symlink_to(snapshot, target_is_directory=True)
        '''),
        cell("markdown", "restore-guide", '''
        ## Restore or back up results

        Set `RESTORE_FROM` to a previous results directory and run the next cell before the benchmark. This copies saved JSON reports and partial checkpoints into the writable workspace. On Kaggle, files saved with a notebook version can be attached to a later notebook. Save & Run All starts a fresh session. On Colab, download the results or mount Drive and set `BACKUP_TO` to your chosen directory before running the notebook. For example, use `from google.colab import drive; drive.mount('/content/drive')` in a separate cell. Use a new output path if the runtime type, package versions, source or assets change. [Kaggle outputs](https://www.kaggle.com/docs/notebooks) · [Colab runtime and Drive](https://research.google.com/colaboratory/faq.html)
        '''),
        cell("code", "restore", '''
        def result_files(folder):
            for part in ("smoke", "comparison"):
                for item in sorted((folder / part).glob("*.json")):
                    if not re.fullmatch(r"(full|circles|no_similarity)(\\.partial)?\\.json", item.name):
                        continue
                    if item.name.endswith(".partial.json") and item.with_name(item.name.replace(".partial", "")).is_file():
                        continue
                    if item.is_file() and not item.is_symlink():
                        yield item

        def transfer_results(source, destination, overwrite=False):
            src, dst = Path(source), Path(destination)
            if not src.is_dir():
                raise FileNotFoundError(src)
            for item in result_files(src):
                target = dst / item.relative_to(src)
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.exists() and not overwrite and target.read_bytes() != item.read_bytes():
                    raise ValueError(f"Restore would overwrite different data at {target}")
                temporary = target.with_suffix(".tmp")
                shutil.copyfile(item, temporary)
                temporary.replace(target)

        def backup_results():
            if BACKUP_TO is not None:
                transfer_results(RESULTS, BACKUP_TO, overwrite=True)
                print(f"Copied results to {BACKUP_TO}")

        RESULTS.mkdir(parents=True, exist_ok=True)
        if RESTORE_FROM is not None:
            transfer_results(RESTORE_FROM, RESULTS)
        '''),
        cell("markdown", "smoke-guide", "## Smoke comparison\n\nFirst the bundled mid model decodes two tokens on the selected device. A one-problem circle-domain benchmark then saves the deduction result and, if the baseline leaves it unproved, the mid result. A proof is optional. Tool crashes and load limits make the smoke step fail.\n"),
        cell("code", "smoke", r'''
        def compare(*args):
            subprocess.run(["bash", "kaggle/compare.sh", "--device", DEVICE, *args], cwd=SOURCE, env=RUN_ENV, check=True)

        compare("--check", "--domains", "circles", "--models", "mid")
        probe_code = """
        import sys
        from pipeline.transformer_tool import TransformerTool
        from zpd_accel.devices import CUDATransformerTool
        device = sys.argv[1]
        tool = (CUDATransformerTool if device == 'cuda' else TransformerTool)(checkpoint='geo-lm/runs/mid/best.pt')
        if tool.model.device.type != device:
            raise RuntimeError(f'Unexpected device: {tool.model.device}')
        prompt = tool.tokenizer.encode_prompt('a :; b :; c : perp a b b c ? perp a b b c')
        beams = tool.model.beam_search(prompt, beam_size=2, max_new_tokens=2, eos_id=tool.tokenizer.eos_id)
        if not beams:
            raise RuntimeError('Inference smoke test produced no beams')
        print(f'Mid inference smoke passed on {tool.model.device}: {len(beams)} beams')
        """
        subprocess.run([str(SOLVER_PY), "-c", dedent(probe_code), DEVICE], cwd=SOURCE, env=RUN_ENV, check=True)
        smoke_id = "examples/complete2/unsolved1/complete_010_Other_gao_Y_yL182-1.gex"
        smoke_filter = RESULTS / "smoke-id.txt"
        smoke_filter.write_text(smoke_id + "\n")
        compare("--output", str(RESULTS / "smoke"), "--domains", "circles", "--models", "mid",
                "--only", str(smoke_filter), "--search-seconds", "15", "--load-seconds", "90", "--memory-mib", "4096")
        smoke_report = json.loads((RESULTS / "smoke/circles.json").read_text())
        for row in smoke_report["measurements"]:
            reason = row["failure_reason"] or ""
            if reason.startswith(("crashed:", "load limit", "memory limit", "CPU limit", "problem could not be built", "deduction engine failed")):
                raise RuntimeError(f"{row['policy']} failed the smoke check: {reason}")
        print(json.dumps(smoke_report["summary"], indent=2))
        backup_results()
        '''),
        cell("markdown", "run-guide", "## Continue comparison\n\nRerun this cell to add at most `BATCH_CELLS` new measurements. CPU and CUDA results belong in distinct directories. Restore a previous checkpoint only with compatible hardware, packages, selection, and configuration. The 60-second search limit starts after loading, and DD–AR runs on CPU in both modes.\n"),
        cell("code", "run", r'''
        choices = ["--domains", *DOMAINS, "--models", *MODELS]
        if DEVICE == "cuda" and HF_REVISIONS:
            choices += ["--hf-dtype", HF_DTYPE]
        if ONLY_IDS:
            selection = RESULTS / "selected-ids.txt"
            selection.write_text("\n".join(ONLY_IDS) + "\n")
            choices += ["--only", str(selection)]
        compare("--check", *choices)
        try:
            compare("--output", str(RESULTS / "comparison"), *choices, "--max-new-cells", str(BATCH_CELLS))
        finally:
            backup_results()
        print(f"Final and partial JSON results are under {RESULTS}")
        '''),
        cell("code", "download", '''
        # Archive only comparison outputs for download or later restoration.
        from IPython.display import FileLink, display
        from zipfile import ZIP_DEFLATED, ZipFile

        selected_outputs = list(result_files(RESULTS))
        if not selected_outputs:
            raise FileNotFoundError(f"No benchmark JSON files under {RESULTS}")
        archive = WORKSPACE / f"{RESULTS.name}.zip"
        with ZipFile(archive, "w", compression=ZIP_DEFLATED) as zipped:
            for item in selected_outputs:
                zipped.write(item, str(Path(RESULTS.name) / item.relative_to(RESULTS)))
        print(archive)
        if COLAB:
            from google.colab import files
            files.download(str(archive))
        else:
            display(FileLink(str(Path(archive).relative_to(WORKSPACE))))
        '''),
    ]
    return {"nbformat": 4, "nbformat_minor": 5,
            "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                         "language_info": {"name": "python"}, "zpd": {"public_revision": PUBLIC_REVISION,
                                                                       "overlay_sha256": manifest}},
            "cells": cells}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    book = notebook()
    for entry in book["cells"]:
        if entry["cell_type"] == "code":
            ast.parse("".join(entry["source"]), filename=entry["id"])
    content = (json.dumps(book, ensure_ascii=False, indent=2) + "\n").encode()
    if len(content) > 200 * 1024:
        parser.error("The text-only handoff exceeds 200 KiB")
    if args.check:
        if OUTPUT.read_bytes() != content:
            parser.error("Notebook differs from the generated source overlay")
        print(f"Verified {OUTPUT.name}: {len(content)} bytes, {len(OVERLAY_FILES)} overlay files")
    else:
        OUTPUT.write_bytes(content)


if __name__ == "__main__":
    main()
