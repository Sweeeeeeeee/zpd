# Four-problem external-model proof search on CPU

Use the four JGEX IDs already selected for the [light pilot](../../compare-light/) and the [private accelerator plan](../../../kaggle/cloud_external_pilot_plan.json), in the three original rule domains. The four cases were selected by hash rank within two historical deduction strata. This separate local experiment uses the current Python solver and fixed local weights. Run deduction anew in each domain and then test each of the six external policies only where that local control fails. All policies use one logical CPU (2) with a 60-second post-load search budget, 120 seconds to load and the original policy-specific RSS caps. The runner fingerprints model files, solver files, configuration and runtime in each domain report. The device and precision differ from the CUDA plan.

Use the existing comparison runner. Retain failed starts and watchdog results in the denominator of measured cells. Report missing cells separately, distinguish proof at depth zero from a proof after a construction, and leave model invocation unknown when the watchdog supplies no counters. Separate event traces for one circle-rule problem were collected in a different run. The overall work window stops new batches by 12:08 UTC on 29 November. Guard launch against insufficient host memory using the largest configured policy budget plus the existing external-study reserve of 768 MiB. The script checkpoints every completed measurement.

From the repository root with the solver Python and its dependencies available:

```sh
export PYTHON=/path/to/solver/bin/python
out=$(mktemp -d)
taskset -c 2 nice -n 8 bash kaggle/compare.sh --device cpu \
    --only results/compare-external/jgex-four/problems.txt --output "$out" \
    --domains circles full no_similarity \
    --models smollm2_135m smollm2_360m qwen3_0_6b_base qwen25_1_5b genesisgeo ag1 \
    --search-seconds 60 --load-seconds 120
```

The sample IDs, order of domains, policies and stopping rules were recorded before launching this four-problem run. The earlier four-case and single-case measurements informed its design.
