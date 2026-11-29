# Proposer benchmark on Kaggle or a local Linux GPU host

The runner uses the fixed 60-problem JGEX comparison and the repository’s full,
no-similarity, and circle configurations. Each domain runs DD–AR first on
every selected problem. The selected proposers then run on that domain’s
unproved problems. The default proposers are heuristics, mini, mini_long,
and mid. The runner also accepts the external models from `models/registry.json`.

## Import a private cloud notebook

Upload [remote_benchmark.ipynb](remote_benchmark.ipynb) into a private Kaggle
or Google Colab notebook through the notebook import or upload menu. Enable
Internet access. For a GPU run, choose an available NVIDIA GPU before setting
`DEVICE = "cuda"` in the options cell. `DEVICE = "cpu"` is the initial setting.
Both modes run inside the hosted session. [Kaggle notebooks](https://www.kaggle.com/docs/notebooks) · [Colab FAQ](https://research.google.com/colaboratory/faq.html)

The notebook fetches the benchmark inputs remotely from public commit
`678137aebd488782e04ba09b98388022bbe6f333`. Its inline overlay has six UTF-8
benchmark files and a SHA-256 manifest. The training prompts and model weights
are fetched by the hosted sparse checkout. The notebook is small enough to
upload by itself. [Pinned public source](https://github.com/Sweeeeeeeee/zpd/tree/678137aebd488782e04ba09b98388022bbe6f333)

Run through **Smoke comparison** to verify two-token inference on the selected
device and save a one-problem benchmark. Then rerun **Continue comparison** to
add up to `BATCH_CELLS` new measurements at a time. Use the last cell to download
the JSON outputs as a ZIP. On Kaggle, saved outputs can be mounted in a later
notebook. On Colab, `BACKUP_TO` can point to a directory on mounted Drive. Set
`RESTORE_FROM` to a saved results directory before continuing with compatible
packages, hardware, inputs and settings. [Kaggle version and output behavior](https://www.kaggle.com/docs/notebooks) · [Colab runtime and Drive behavior](https://research.google.com/colaboratory/faq.html)

To update the notebook after changing the overlay sources, regenerate it in the
checkout and verify that it matches its allowlist. Both commands only process
text files.

```sh
python kaggle/make_remote_notebook.py
python kaggle/make_remote_notebook.py --check
```

### Unattended comparison

The [cloud benchmark plan](cloud_benchmark_plan.json) defines the 60-case,
three-domain comparison of Geo-LM mid and revision-pinned SmolLM2-135M-Instruct.
It starts deduction on the CPU and evaluates both CUDA proposers on each
unproved baseline case. To generate the unattended notebook, run:

```sh
python kaggle/make_cloud_benchmark.py /tmp/zpd-proposer-benchmark.ipynb
```

Submit it to a private Internet-enabled Kaggle GPU session with a six-hour
limit. The notebook runs batches automatically, records completed measurements
after each cell, and exits with time reserved to save complete and partial
reports as `zpd-results-cuda.zip`. The ZIP includes a manifest that lists how
many cells were measured for each policy. [Kaggle notebook metadata](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels_metadata.md)

The [external-model pilot plan](cloud_external_pilot_plan.json) uses the
preselected four-case JGEX sample from the light comparison. It repeats
deduction in each domain and compares the pinned SmolLM2-360M, Qwen3-0.6B
Base, Qwen2.5-1.5B Instruct, and GenesisGeo proposals in FP16. Generate that
separate notebook with `--plan kaggle/cloud_external_pilot_plan.json` and
use a 90-minute cap. Its sample and model set differ from the 60-case run.

## Set up the solver

From the root of either a checkout or the extracted benchmark bundle, use
Python 3.11–3.13. On Kaggle, first select a GPU accelerator and use the
runtime Python that already has CUDA-enabled PyTorch. The script inherits
that PyTorch in a virtual environment and unpacks the few-shot prompt data.
The hosted notebooks use the runtime's pip to install into that environment
without invoking `ensurepip`. [pip interpreter selection](https://pip.pypa.io/en/stable/topics/python-option/)

```sh
PYTHON="$(command -v python)" bash kaggle/setup_benchmark.sh
source .venv-newclid/bin/activate
```

`ZPD_VENV` selects a different environment path. The benchmark requires the
full project’s dependencies only for the tools it runs. TeX and the Latvian
source archive are outside the proposer benchmark.

```sh
bash kaggle/compare.sh --check --domains circles --models heuristics mid
bash kaggle/compare.sh --domains full circles no_similarity --models heuristics mid
```

The default output is `/kaggle/working/zpd-artifacts/proposer-comparison` when
the Kaggle workspace exists. Elsewhere, pass `--output /path/to/experiment`.
To run a small subset, pass `--only FILE` with one exact benchmark ID per line
as listed on alternating lines of `bench/compare_problems.txt`. A proof by
baseline deduction skips the corresponding proposer measurements.

## Device and resource limits

| Policy | `--device cuda` | `--device cpu` | Inputs |
| --- | --- | --- | --- |
| Deduction | CPU | CPU | Domain rule configuration |
| Heuristics | CPU | CPU | Canonical construction policy |
| Geo-LM mini, mini_long, mid | CUDA model and generation | CPU | Repository checkpoints |
| Hugging Face models | CUDA model and prompt tensors | CPU | A local safetensors snapshot for each selected model |
| AlphaGeometry 1 | CPU | CPU | A separate Python 3.10 environment, source and published checkpoint |

The CUDA entry point uses the first visible NVIDIA device. Set
`CUDA_VISIBLE_DEVICES` before launching to select a GPU. Deduction runs on CPU
even with a CUDA proposer. The CUDA preflight reports the device, compute
capability and native bfloat16 support from PyTorch. If the device lacks native
bfloat16, use `--hf-dtype float16` or `--hf-dtype float32` for a separate run.
Without an override the external models use the data types in their archived
configuration. [PyTorch bfloat16 capability check](https://docs.pytorch.org/docs/stable/generated/torch.cuda.is_bf16_supported.html)

Each canonical configuration gives the solver 60 seconds after tool loading
and up to 120 seconds to load the tools. The host-memory watchdog limits total
process-tree RSS to 2,048–4,096 MiB, depending on the policy. The GPU allocates
from its own memory. The runner records device capacity and host RSS, and a
CUDA allocation failure is recorded as a failed tool or solver run. Set
`--search-seconds`, `--load-seconds`, or `--memory-mib` for an experiment with
different budgets. Such changes require a distinct output directory.

## Prepare external models

Use `--check` with the desired `--models` list to see the source, device,
expected limits, and missing files. The benchmark loads existing local
weights and uses offline mode throughout each measured solve.

| Policy | Public source | Local folder |
| --- | --- | --- |
| `genesisgeo` | `ZJUVAI/GenesisGeo` | `models/hf/GenesisGeo` |
| `smollm2_135m` | `HuggingFaceTB/SmolLM2-135M-Instruct` | `models/hf/SmolLM2-135M-Instruct` |
| `smollm2_360m` | `HuggingFaceTB/SmolLM2-360M-Instruct` | `models/hf/SmolLM2-360M-Instruct` |
| `qwen3_0_6b_base` | `Qwen/Qwen3-0.6B-Base` | `models/hf/Qwen3-0.6B-Base` |
| `qwen25_1_5b` | `Qwen/Qwen2.5-1.5B-Instruct` | `models/hf/Qwen2.5-1.5B-Instruct` |

To prepare a snapshot, choose and record a public model commit, then run the
download separately with networking enabled. A mounted snapshot can also be
linked into the expected `models/hf` path. The runner checks the local
tokenizer and all weight shards, then records exact file hashes.
[Hugging Face CLI](https://huggingface.co/docs/huggingface_hub/guides/cli)

```sh
hf download ZJUVAI/GenesisGeo --revision <commit-sha> --local-dir models/hf/GenesisGeo \
    --include '*.json' '*.safetensors' '*.txt' '*.model' '*.jinja'
bash kaggle/compare.sh --check --domains circles --models mid genesisgeo --hf-dtype float16
bash kaggle/compare.sh --domains circles --models mid genesisgeo --hf-dtype float16
```

The optional `ag1` policy uses the existing CPU-only AlphaGeometry adapter.
Provide its separate executable `.venv-ag1/bin/python` with the pinned JAX and
TensorFlow dependencies, the source at `third_party/alphageometry` with meliad
at `meliad_lib/meliad`, and the vocabulary and checkpoint in
`models/ag1/ag_ckpt_vocab`. The check reports missing assets as a readiness
failure. The benchmark bundle excludes this separate environment and these
weights. [Project’s AlphaGeometry setup notes](https://github.com/Sweeeeeeeee/zpd/blob/main/docs/models.md)

## Pause and restore an experiment

The runner saves each completed problem and policy cell in a domain’s
`*.partial.json` file. SIGINT or SIGTERM requests a stop after the current
solve. A forced stop can lose the in-flight cell. `--max-new-cells N` also pauses after at most N new measurements,
so a notebook can export its work before the session ends. To continue,
rerun with the same selected domains, cases, policies, budgets and output path.
Use a runtime with the same package versions and hardware type. The input
checks reject changed assets, and a completed domain report is reused after
verifying its full measurement set and summary.

Each completed `DOMAIN.json` includes per-problem proofs, failure reasons,
rule and tool counts, runtime, effective configs, measured settings, and
model and dataset hashes. Use distinct output directories for CPU and GPU runs.

The live `/kaggle/working` directory is useful within a session. Preserve a
downloaded copy or a saved notebook output before ending the session. A
saved notebook version can be attached to a later notebook. Kaggle’s
**Save & Run All** executes the notebook in a fresh session, so explicitly
restore saved files before the resume command in that notebook.
[Kaggle notebook versions and outputs](https://www.kaggle.com/docs/notebooks)

For example, create an archive after the runner returns and download it with
the benchmark outputs. Extract it into a new writable results location next
time, then point `--output` at the restored directory.

```sh
tar -C /kaggle/working/zpd-artifacts -czf /kaggle/working/zpd-results.tar.gz proposer-comparison

mkdir -p /kaggle/working/zpd-restored
tar -xzf /path/to/saved/zpd-results.tar.gz -C /kaggle/working/zpd-restored
bash kaggle/compare.sh --output /kaggle/working/zpd-restored/proposer-comparison \
    --domains full circles no_similarity --models heuristics mid
```

## Package a checkout

To reproduce the portable handoff from a local checkout, run the commands
below. The allowlist includes only the solver, benchmark, compressed training
prompts, and the three repository Geo-LM checkpoints. Its checksum manifest
covers the archive contents. The bundle has no Git metadata, local
environment, third-party weights, or author information.

```sh
python kaggle/pack_comparison.py /tmp/zpd-kaggle-comparison.tar.gz
python kaggle/pack_comparison.py --verify /tmp/zpd-kaggle-comparison.tar.gz
tar -xzf /tmp/zpd-kaggle-comparison.tar.gz -C /path/to/workspace
cd /path/to/workspace/zpd-kaggle-comparison
```

## Recover a hosted benchmark after reboot

The hosted Kaggle notebook runs independently of the local client. From this repository, use the ignored `.kaggle/jobs.json` receipt to check its exact saved version and retrieve its benchmark output.

```sh
.kaggle/sdk/bin/python kaggle/recover_job.py
.kaggle/sdk/bin/python kaggle/recover_job.py --download
.kaggle/sdk/bin/python kaggle/recover_job.py --pilot --download
```

If the local SDK environment needs to be recreated, install the pinned [official Kaggle SDK](https://pypi.org/project/kagglesdk/0.1.38/) with Python 3.11 or newer.

```sh
python -m venv .kaggle/sdk
.kaggle/sdk/bin/python -m pip install 'kagglesdk==0.1.38'
```

The receipt has the fields `job` (an `owner/notebook` slug), `version` (a positive integer) and `archive` (`zpd-results-cuda.zip`). The external pilot uses its own ignored `.kaggle/external-pilot-job.json` receipt and checks the four exact case IDs. To supply the reference on the command line, pass `owner/notebook --version 1`. The utility reads authentication from this repository's ignored `.kaggle/access_token` file. Once the version is complete, `--download` saves the ZIP under `.kaggle/outputs/<owner>/<notebook>/v<version>/`. The utility verifies each member's checksum and reconciles the manifest with the completed or partial measurements before saving the ZIP.

The CPU AlphaGeometry pilot, higher-memory GPU repeat and both sixty-problem CPU notebooks each have a separate plan and exact-version private receipt. Select the run with `--ag1-pilot`, `--memory-pilot`, `--cpu-sixty` or `--cpu-large-sixty` in `recover_job.py`. After downloading a completed archive, run `python -m bench.verify_hosted_comparison TAG --publish-local` to copy its validated public measurements to `results/compare-cloud/TAG/`. The corresponding tags are `ag1-cpu`, `memory-pilot`, `cpu-sixty` and `cpu-large-sixty`. Repeating the verifier without the write flag compares the existing files against the archive. [Plans and measurement results](../results/compare-cloud/)

With only the public-data checkout, `python -m bench.verify_hosted_comparison TAG --published-only` checks the individual member hashes, eligibility and paired measurements. Verifying the original ZIP fingerprint additionally requires the downloaded archive.
