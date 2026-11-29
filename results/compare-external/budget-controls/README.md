# What changed when one model limit was raised?

On one JGEX circle-rule case, SmolLM2-360M reached inference when its process-tree memory limit increased from 2 to 4 GiB. Qwen3-0.6B completed inference when its post-load search limit increased from 60 to 180 seconds. Each change reproduced twice, with the two conditions tested in both orders. Deduction from the original figure saturated, and none of the eight model runs proved the goal. The model and case selection followed the stages observed in the earlier traces. [Predeclared protocol](protocol.md) · [Exact configurations and fingerprints](plan.json) · [All outcomes, traces and hashes](summary.json)

| Model and changed limit | Both original-budget repeats | Both raised-budget repeats |
| --- | --- | --- |
| SmolLM2-360M, 2,048 → 4,096 MiB RSS | Reached the cap during load, before a model invocation | Returned two usable proposals in each run. Deduction tried both and exhausted depth one. Inference took 23.16 s and 23.37 s. |
| Qwen3-0.6B Base, 60 → 180 s search | Started inference and reached the time limit before returning | Finished inference in 162.42 s and 161.33 s, with zero usable proposals in both runs. |

SmolLM2-360M's sampled peak RSS in the two raised-budget runs was approximately 2,522 MiB. Qwen3 retained its 3,072 MiB limit in all four runs. The event trace is written outside the solver process and survives watchdog termination. A missing final counter in a killed process provides no estimate of work completed. This experiment isolates budget effects on one CPU, one problem and one model per limit. The hosted T4 measurements stopped during loading under their own hardware and software environment. [Original six-policy trace](../nov29/circle-traces.json) · [Four local cases](../jgex-four/) · [Hosted model runs](../../compare-cloud/)

## Reproduce

Use the previous external study's solver environment and archived local weights. The runner verifies the original input, policy configuration, package versions, host CPU and asset fingerprints. Each measurement has its own process-tree budget. A fresh output directory preserves the archived results.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
out=$(mktemp -d)
taskset -c 2 nice -n 8 python -m bench.compare_external_budgets "$out"
python -m bench.compare_external_budgets "$out" --check
```
