# Offline external proposer follow-up

On 29 November 2026, five external proposer policies attempted the four validation examples from the [25 November study](../README.md#offline-proposal-measurements-preserved-at-interruption). The archived example hashes, original reference constructions, four-beam limit, and model-specific inference settings define the comparison. Each worker ran on logical CPU 2 of the same Intel i7-1355U host, with a 120-second load limit, a 180-second limit per example, and a 768 MiB host memory reserve.

| Policy | Completed / planned rows | Strict top 1 | Strict top 4 | Translated / emitted beams | Median seconds per completed row | Outcome |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| SmolLM2-360M-Instruct | 4 / 4 | 0 | 0 | 6 / 16 | 20.843 | Finished |
| Qwen3-0.6B-Base | 4 / 4 | 0 | 0 | 2 / 16 | 137.354 | Finished |
| GenesisGeo | 4 / 4 | 0 | 1 | 11 / 16 | 34.811 | Finished |
| Qwen2.5-1.5B-Instruct | 0 / 4 | — | — | — | — | First example reached the 180-second limit |
| AlphaGeometry 1 | 0 / 4 | — | — | — | — | First example crossed the 4,096 MiB process-tree RSS limit |

Matching requires the same point name and normalized predicates as the reference, with predicate reordering allowed. The translation count measures how many individual beams Newclid can express as construction clauses. Proof search was outside the scope of this trial. The four examples provide descriptive counts for this sample, with each policy's original prompts and precision.

The third example, stored as index 2, has an empty reference construction and cannot earn a strict match under this scoring rule. Among the three examples with scoreable references, strict top-four matches were 1/3 for GenesisGeo and 0/3 for SmolLM2-360M and Qwen3. The archived SmolLM2-135M run also scored 0/3. The table retains the count of all completed inference rows.

GenesisGeo's matching beam ranked fourth on the fourth example. Its 11 translated beams gave seven distinct example–construction pairs after deduplication by Newclid clause tuple. SmolLM2-360M and Qwen3 gave six and two distinct pairs, respectively. [Per-example beams and clauses](first-aux.json)

Qwen2.5 and AlphaGeometry completed model load in 4.072 and 20.595 seconds, respectively. AlphaGeometry's sampled peak process-tree RSS reached 4,098.8 MiB. The 25 November SmolLM2-135M run completed four rows with zero strict matches and zero translations across 16 beams. Its archived timing is reported with its own session. [Hugging Face records](first-aux.json) · [AlphaGeometry records](first-aux-ag1.json) · [25 November records](../first-aux-interrupted.json)

The two new runs match 27 archived input hashes and the recorded runtime configuration, including Python, package versions, CPU affinity, and the separate AlphaGeometry environment. All strict matches and translations were recomputed for the 16 measured rows across both dates, covering 64 beams. The four Hugging Face weights, model configurations, tokenizer files, and tokenizer configurations also match the pinned public revisions. [Summary and verification counts](summary.json) · [Runtime inventory](inventory.json) · [Source provenance](provenance.json) · [Public revision checks](model-revisions.json)

## Reproduce

From the repository root, activate the project environment and provide the model files and separate AlphaGeometry environment described in the [original protocol](../README.md#reproduce). Use a fresh output directory and an available logical CPU.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
taskset -c 2 python -m bench.compare_external offline "$out/first-aux.json" \
  --models smollm2_360m qwen3_0_6b_base genesisgeo qwen25_1_5b
taskset -c 2 python -m bench.compare_external offline "$out/first-aux-ag1.json" --models ag1
```

The worker saves a stopping reason when it reaches a limit. The sample and recorded beam outputs can be rescored with `bench.compare_external.score` and summarized with `bench.compare_external.offline_metrics`.


## External models inside proof search

A separate run repeated the 25 November Circle Rules case, `complete_010_Other_gao_Y_yL182-1.gex`, with a fresh deduction control and the six external policies. All seven runs completed with recorded stopping reasons. The input hash, policy configuration hashes, weights, software versions, CPU and affinity match the earlier archive. Each model wrote progress events outside the solver process. This preserved evidence of an invocation when a watchdog terminated the process before its final counters were saved. The deduction control saturated, and no policy produced a proof. [Seven runs with event traces](circle-traces.json) · [Earlier measurements](../circles.json)

| Policy | Last observed event | Solver outcome |
| --- | --- | --- |
| SmolLM2-135M | Returned zero usable proposals | Search stopped |
| SmolLM2-360M | Started loading | Reached the 2,048 MiB limit |
| Qwen3-0.6B Base | Started inference | Reached the 60-second search limit |
| Qwen2.5-1.5B | Started inference | Reached the 60-second search limit |
| GenesisGeo | Returned three usable proposals | Deduction tried all three children and exhausted depth one |
| AlphaGeometry 1 | Started inference | Reached the 3,584 MiB limit |

Five policies reached inference. Two returned a result, and one supplied a construction that the deduction engine tried. These counts describe one fixed case. The same source checkout is required to repeat the instrumentation because the benchmark adds external event markers to the ordinary model adapters.

```sh
taskset -c 2 python -m bench.compare_external trace "$out/circle-traces.json"
```
