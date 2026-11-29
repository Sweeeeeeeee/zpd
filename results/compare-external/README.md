# External proposers on local CPU

This diagnostic uses local checkpoints for all five Hugging Face models listed in the project registry and AlphaGeometry's separate Python 3.10 environment. Model processes ran one at a time on logical CPU 2 of the same Intel i7‑1355U. The full JGEX experiment ran concurrently on other cores. CPU timings include the effects of shared host resources and paging. The model inventory gives measured local file sizes and software versions. The separate provenance record binds the solver, adapters, rule file and Newclid sources. The raw run records include model weights, tokenizer, and input hashes. [Model inventory](inventory.json) · [Software provenance](provenance.json) · [Model registry](../../models/registry.json)

The 29 November follow-up completed four held-out examples apiece for SmolLM2-360M, Qwen3-0.6B Base and GenesisGeo. It also recorded where the six external policies stopped during a matched JGEX proof search. [Validation scores and solver traces](nov29/)

A subsequent four-problem JGEX run completed 12 local deduction controls and 72 external-policy runs across three rule sets. None yielded a proof under the configured limits. Of the 72 proposer runs, 48 timed out, 17 hit a memory limit, six returned no usable proposals and one exhausted depth one. [All measurements by policy](jgex-four/)

A matched budget test on one circle-rule problem allowed SmolLM2-360M to load and propose two constructions with 4 GiB. Raising only the Qwen3 search time to 180 seconds let it finish inference and return zero usable constructions. Both findings repeated twice. [Budget interventions and event traces](budget-controls/)

## Compared inputs and metrics

- The JGEX search uses the first case in the light pilot where the Circle Rules deduction baseline saturated. It repeats the deduction control in the external-model environment, then tests each requested proposer on the same case. A solution can be found during initial deduction or after one proposal level. The archived limits are 60 seconds after load, 120 seconds for load, and the per-policy memory limit. A watchdog-stopped worker supplies no final tool-call counters. Search results cannot show whether a missing counter conceals an attempted invocation. [Light comparison](../compare-light/)
- The offline study uses the first four validation rows containing an auxiliary marker, the archived order shared by the proposal evaluations. The four beams count as an exact reference match only when the point name and normalized predicates agree, keeping argument order and multiplicity. Matching allows predicate reordering. Each beam is checked separately by the actual Newclid construction translator. Translating a beam tests syntax and representability. Deduction determines whether it helps prove the target.
- The offline decoder uses the registry's original prompt formats. HF decoding is capped at 20 new tokens. AlphaGeometry uses its own prompt adapter and a 32-token cap. The smaller HF models use float32 and the Qwen-derived models use bfloat16. Differences in tokenization, prompts, precision and checkpoint training data remain part of this comparison. The validation split pertains to the project dataset. External training overlap is unknown.
- The launcher checks Linux `MemAvailable` against the planned process budget plus 768 MiB before loading. Offline measurements also monitor actual process-tree RSS and host headroom and stop the model when a cap is reached. The per-case offline limit is 180 seconds after model initialization (120 seconds for initialization). An absent result has a separate status from a measured unproved outcome. A selected model can be retried with an empty output file and `--models` once more memory is available.

## Matched JGEX proof search

The test used `complete_010_Other_gao_Y_yL182-1.gex` with the Circle Rules. The new control completed initial deduction without a proof. Of the six proposer policies, five started and none proved the case within its recorded limits. The 360M model reached the memory cap during load. AlphaGeometry completed load but reached the universal search limit. The larger Qwen2.5 job was deferred by preflight.

| Policy | Outcome | Proposer calls | Load s | Search s | Peak tree RSS MiB |
|---|---|---:|---:|---:|---:|
| Deduction | Deduction exhausted | — | 3.488 | 1.137 | 185.3 |
| SmolLM2-135M-Instruct | no usable proposals | 1 | 13.758 | 30.792 | 1218.4 |
| SmolLM2-360M-Instruct | memory limit (2048 MB) | unobserved | 20.094 | — | 2050.3 |
| Qwen3-0.6B-Base | time limit (60s) | unobserved | 17.009 | 60.197 | 783.5 |
| GenesisGeo | time limit (60s) | unobserved | 18.292 | 60.156 | 1447.6 |
| Qwen2.5-1.5B-Instruct | Not started, host memory reserve | — | — | — | — |
| AlphaGeometry | time limit (60s) | unobserved | 90.161 | 60.120 | 2627.3 |

When a process stops before loading finishes, the solver's load field is the elapsed time to termination. [Raw JGEX results](circles.json)

## Offline proposal measurements preserved at interruption

SmolLM2-135M-Instruct completed all four selected validation rows before the local run was stopped. Across 16 beams it gave zero strict matches and zero translations. Median inference time was 31.621 seconds per item. Initial load took 12.684 seconds and sampled peak process-tree RSS reached 1,250.2 MiB. The other five models have no saved offline rows from this run. The traced rerun did not start. The stopped dataset therefore provides no cross-model offline comparison. [Saved predictions and plan](first-aux-interrupted.json) · [Measured denominators and outcomes](summary.json)

## Reproduce

From the repository root, activate the project environment. Obtain the models through their listed sources and use the separate AG1 environment when testing AlphaGeometry. Use one available physical core or one logical CPU from it for the whole invocation. Choose a fresh output directory for a repeated experiment.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
python -m bench.compare_external inventory "$out/inventory.json"
python -m bench.compare_external provenance "$out/provenance.json"
taskset -c 2 python -m bench.compare_external jgex "$out/circles.json"
taskset -c 2 python -m bench.compare_external offline "$out/first-aux.json"
python -m bench.compare_external summary "$out"
```
