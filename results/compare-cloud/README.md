# Hosted proposer benchmark

The first private Kaggle run used the [60-case plan](../../kaggle/cloud_benchmark_plan.json) for Geo-LM mid and SmolLM2-135M-Instruct. Kaggle reported `ERROR` and listed zero output files. Its saved log shows successful verification of the pinned source checkout followed by a Python 3.13 `ensurepip` failure during virtual environment creation. The run stopped before benchmark measurement.

The notebook now uses host pip to install into a virtual environment created without `ensurepip`. A local isolated installation test verified this path. The generated notebook carries an explicit source overlay and a public Git revision. [Runtime setup](../../kaggle/README.md#set-up-the-solver) · [pip interpreter selection](https://pip.pypa.io/en/stable/topics/python-option/)

On 29 November 2026 Kaggle accepted the [four-case external pilot](../../kaggle/cloud_external_pilot_plan.json) as a new version of the same private notebook. The saved code cells and plan matched the local notebook. The pilot tests SmolLM2-360M-Instruct, Qwen3-0.6B-Base, Qwen2.5-1.5B-Instruct and GenesisGeo on four preselected JGEX cases across three rule sets. Each domain measures CPU deduction and then CUDA proposals for cases its deduction control leaves unproved. The 90-minute runtime cap applies after allocation.

Kaggle reported `RUNNING` by 13:02 Riga time and `COMPLETE` by 13:24. The live log verified the public source checkout and completed dependency setup. The recovered archive contains all 60 eligible cells. It records Python 3.13.16, PyTorch 2.11.0+cu130, and a Tesla T4 with 14,911 MiB of device memory. The policies use float16 on CUDA device 0, with a 120-second load limit, a 60-second search limit after loading, and policy-specific host memory limits. [Pilot manifest](nov29-t4/benchmark-manifest.json) · [Runtime and checksum verification](nov29-t4/verification.json)

| Rule set | Deduction controls | 60-second timeouts | Deduction saturations | Proposer attempts stopped at the host memory limit |
| --- | ---: | ---: | ---: | ---: |
| Full | 4 | 2 | 2 | 16 / 16 |
| Circles | 4 | 2 | 2 | 16 / 16 |
| Without selected similarity rules | 4 | 2 | 2 | 16 / 16 |
| **Total** | **12** | **6** | **6** | **48 / 48** |

Every proposer attempt stopped during loading. The solver charged the entire elapsed time to loading and returned no tool-call counters. The watchdog measured host process-tree RSS. No trial returned a proof transcript. Model comparisons beyond the load stage require measurements under conditions where the tools finish loading. [Full rules](nov29-t4/full.json) · [Circle rules](nov29-t4/circles.json) · [Without selected similarity rules](nov29-t4/no_similarity.json)

| Proposer | Measured attempts | Host RSS limit (MiB) | Sampled peak range (MiB) | Median seconds to termination |
| --- | ---: | ---: | ---: | ---: |
| SmolLM2-360M-Instruct | 12 | 2,048 | 2,049.5–2,128.6 | 10.396 |
| Qwen3-0.6B-Base | 12 | 3,072 | 3,076.8–3,117.1 | 11.204 |
| Qwen2.5-1.5B-Instruct | 12 | 4,096 | 4,098.7–4,168.6 | 11.887 |
| GenesisGeo | 12 | 3,072 | 3,078.7–3,144.7 | 11.305 |

The archived JSON members preserve the downloaded bytes. The checks reconciled the 60 measured cells with the plan, recomputed the three domain summaries, and matched the input hashes to the pinned public source, the benchmark overlay, and 16 files from the four pinned model revisions. The [local first-auxiliary experiment](../compare-external/nov29/) used four validation examples and recorded generations for three of the four Hugging Face policies.

## Recover the pilot

```sh
.kaggle/sdk/bin/python kaggle/recover_job.py --pilot --download
```

The recovery utility selects the saved pilot version from its private local receipt. It validates the archive against the exact pilot plan and case IDs, checks each ZIP member's CRC, and reconciles the declared cell counts with the complete or partial domain records. [Recovery setup](../../kaggle/README.md#recover-a-hosted-benchmark-after-reboot)

## AlphaGeometry CPU comparison and sixty-case extensions

A separate private CPU run completed all four problems in all three domains with AlphaGeometry. Its 12 deduction controls agreed with the local stop reasons. All model attempts finished loading, eleven reached the search time limit and one exceeded its host memory cap. [AlphaGeometry CPU measurements](ag1-cpu/)

The subsequent hosted CPU studies use all 60 fixed JGEX cases. One runs the two SmolLM2 models, the other runs GenesisGeo followed by the two Qwen models. Each measures its own initial deduction controls. Each can save a partial archive when its time window ends. Hardware, engine and per-process limits are recorded for each host. [SmolLM2 plan](../../kaggle/cloud_cpu_sixty_plan.json) · [GenesisGeo and Qwen plan](../../kaggle/cloud_cpu_large_sixty_plan.json) · [Local six-model comparison](../compare-external/jgex-sixty/)

The SmolLM2 archive contains 180 deduction controls and 265 model attempts. Its recorded status is `interrupted_or_failed`. An auxiliary point produced a proof in 0 measured attempts. [Model and domain outcomes](cpu-sixty/)

The second archive contains 180 deduction controls and 88 GenesisGeo attempts. Eighty-four reached the time limit and four exhausted the allowed search depth. Both Qwen models had zero hosted attempts before cutoff. Its recorded status is `interrupted_or_failed`. An auxiliary point produced a proof in 0 measured attempts. [Model and domain outcomes](cpu-large-sixty/)

The higher-host-memory GPU repeat was still queued after its latest permissible start. Its submitted code contains the verified late-start exit. It adds zero measurements. [Allocation and plan](memory-pilot/)
