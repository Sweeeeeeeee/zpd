# December 23 Windows receipt snapshot

This audit adds a new frozen sample of completed Windows training and held-out test pairs. The SS2 export admitted 537 complete pairs whose later evaluation finished on or after December 20, 00:00 in Riga. From each worker, queue phase and recipe contrast, it selected up to 24 by ascending seed. The 255 selected pairs all passed the existing configuration, split, checkpoint-selection and prediction-digest checks. The figures come from the same 1,983-row test split used previously. [Audit output](fleet-complete-pairs.json)

## Effects by construction difficulty

The results describe conditional performance on finished runs under the queue recipes. They are useful for choosing where to spend the next GPU hour. They do not measure verified proof coverage or the chance an arbitrary scheduled run finishes.

| Worker and matched change | Pairs | Multi-point exact matching, percentage-point change (95% interval) | Median training-time multiplier |
| --- | ---: | ---: | ---: |
| o7, Medium SwiGLU, 6,000 to 10,000 updates | 24 | +5.26 (+2.92 to +7.63) | 1.66× |
| o7, Medium SwiGLU, 8,000 to 10,000 updates | 40 | +1.04 (−0.41 to +2.43) | 1.25× |
| o8, Small, 6,000 to 10,000 updates at microbatch eight | 48 | +7.71 (+5.64 to +9.90) | 1.65× |
| o8, Small, microbatch four to eight at 10,000 updates | 24 | −0.58 (−2.82 to +1.51) | 0.52× |
| o5, Small to Medium SwiGLU, 8,000 updates | 43 | +5.78 (+3.73 to +7.91) | 1.41× |
| o3, Medium GELU to SwiGLU, 8,000 updates | 40 | −0.61 (−2.30 to +1.08) | 1.06× |

Intervals resample seed pairs and normalized figures together. They describe this sample and do not account for selecting comparisons after seeing their results. Comparisons across workers or training budgets differ in hardware and recipes. The longer runs also use a different learning-rate schedule. Architecture and activation change together in the Small to Medium SwiGLU comparison.

The Small 6,000 to 10,000 comparison also improved exact matching by 3.93 percentage points on the 115 references with at least three points (95% interval +1.67 to +6.36). For Medium SwiGLU, the corresponding change from 8,000 to 10,000 updates was 0.02 points (−2.09 to +2.20). This is a distinction between the recipes and budgets measured here. Neither result establishes improved proof completion.

## Use in the paper

The school manuscript can cite one of these comparisons as a concrete training-budget example if space remains after the main scanner comparison. The existing cumulative miss chart uses a different, earlier frozen set of 63 checkpoints. Preserve that denominator when using the chart. Retain the additional results here and in the technical report for questions about compute and model selection.

## Targeted follow-up

With the existing queues intact, eight Small microbatch-eight controls on o8 gain the missing 8,000-update arm between their audited 6,000- and 10,000-update runs. Four Medium GELU microbatch-four controls on o3 gain 6,000- and 10,000-update arms around their existing 8,000-update result. Each new train has a dependent held-out test. Seeds were chosen by ascending order among eligible audited controls with no duplicate recipe in that worker's history or queue. These are exploratory budget curves for recipe choice. [Queued settings and controls](targeted-budget-plan.json)

## Reproduction

The audit accepts the SS2 receipt snapshot with its plan summary and the same frozen GenesisGeo split used elsewhere. The report stores the SHA-256 digest of the test split and the receipt plan and the subset counts by phase. Audit output is aggregate and does not include credentials, model weights, machine usernames or checkpoint paths.

```sh
python -m bench.difficulty_fleet_snapshot "$RECEIPTS" "$FIGURE_SPLIT" /tmp/fleet-complete-pairs.json
```
