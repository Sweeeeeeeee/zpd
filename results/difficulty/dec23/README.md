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

The [school manuscript](../../../zpd_darbs/README.md) includes the Small budget replication and its result on the zero-match band. Its cumulative miss chart uses the earlier frozen set of 63 checkpoints. The three-budget curves and the other receipt comparisons give additional evidence on compute and model selection.

The separate [scanner-budget study](scanner-budget-analysis.md) varies proof-search time, while the [IMO score study](imo-score-prediction.md) checks predictions of human group means across editions.

## Targeted follow-up

With the existing queues intact, eight Small microbatch-eight controls on o8 gain the missing 8,000-update arm between their audited 6,000- and 10,000-update runs. Four Medium GELU microbatch-four controls on o3 gain 6,000- and 10,000-update arms around their existing 8,000-update result. Each new train has a dependent held-out test. Seeds were chosen by ascending order among eligible audited controls with no duplicate recipe in that worker's history or queue. These are exploratory budget curves for recipe choice. [Queued settings and controls](targeted-budget-plan.json)

### Completed 6,000, 8,000 and 10,000-update comparison

All 16 additional training jobs and 16 dependent tests completed. The results below use the same three budgets for each seed. The audit verified every included checkpoint and output digest. [Targeted results](targeted-budget-results.json)

| Recipe | Matched seeds | Multi-point exact matching at 6,000 | At 8,000 | At 10,000 | 6,000 to 8,000, percentage points (95% interval) | 8,000 to 10,000, percentage points (95% interval) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Small, microbatch 8 | 8 | 15.58% | 19.99% | 24.06% | +4.41 (+1.21 to +7.93) | +4.07 (−0.07 to +7.95) |
| Medium GELU, microbatch 4 | 4 | 25.64% | 27.93% | 27.93% | +2.28 (−1.52 to +6.15) | 0.00 (−5.01 to +4.37) |

For Small, the 8,000 and 10,000-update runs took 1.31 and 1.65 times as long as the 6,000-update runs. The 8,000-update run captured about 52% of the observed multi-point gain from 6,000 to 10,000, while adding about 48% of the extra time. The interval for the second increment includes zero. The two Medium GELU averages at 8,000 and 10,000 coincide, and the interval permits meaningful gains or losses on resampling. Treat the four-seed test as exploratory.

Rates use the same 504 multi-point references and the top four proposals. The checkpoints were selected by validation loss. Each budget followed its corresponding learning-rate schedule. The samples differ by seed and worker, so these rows cannot attribute the difference solely to architecture. Proof completion was outside this train/test protocol.

## Replication on newly completed seeds

The second snapshot contains 73 matched pairs from the existing queues. Both held-out tests in each pair finished after 08:42 Riga time on December 23. The 18:42 snapshot contained all 73 eligible pairs with complete receipts, below the cap of 32 per worker, phase and recipe. The worker and seed keys are disjoint from the initial 255-pair audit. Both use the same frozen test split and checkpoint-selection checks. [Replication output](fresh-fleet-complete-pairs.json)

| Worker and matched change | Pairs | Multi-point exact matching, percentage-point change (95% interval) | Median training-time multiplier |
| --- | ---: | ---: | ---: |
| o8, Small, 6,000 to 10,000 updates at microbatch eight | 32 | +8.36 (+5.91 to +10.71) | 1.65× |
| o5, Small to Medium SwiGLU, 8,000 updates | 14 | +5.81 (+2.55 to +9.26) | 1.41× |
| o7, Medium SwiGLU, 8,000 to 10,000 updates | 11 | +0.92 (−2.66 to +4.43) | 1.24× |
| o3, Medium GELU to SwiGLU, 8,000 updates | 16 | −0.38 (−2.95 to +2.16) | 1.06× |

For Small at microbatch eight, the increase on the hardest 115 references, with three or more points, was 4.35 percentage points (+1.85 to +7.39). It was smaller than the gain across all 504 multi-point references. The o5 comparison changes architecture and activation together. The replication draws new training seeds and keeps the same evaluation figures, so it checks seed sensitivity on this data. It does not estimate transfer to a different dataset.

### Small gains by reference difficulty

The 16 fresh Medium GELU checkpoints on o3 defined difficulty bands by the frequency of exact top-four reference matching. The 32 fresh Small pairs on o8 then measured the 6,000-to-10,000 effect in those bands. Workers, seeds and model recipes for defining the bands were separate from the budget comparison. [Difficulty-band output](small-budget-difficulty.json) · [English figure](small-budget-difficulty-en.pdf) · [Latviešu attēls](small-budget-difficulty-lv.pdf)

| Medium reference matching frequency | Multi-point references | Small match at 6,000 | Small match at 10,000 | Change, percentage points (95% interval) |
| --- | ---: | ---: | ---: | ---: |
| Zero | 186 | 0.82% | 0.71% | −0.12 (−0.86 to +0.52) |
| Above zero, up to 1/3 | 153 | 10.19% | 15.18% | +4.98 (+1.41 to +8.38) |
| Above 1/3, up to 2/3 | 76 | 26.89% | 47.66% | +20.76 (+14.00 to +27.77) |
| Above 2/3 | 89 | 53.51% | 74.79% | +21.28 (+14.47 to +28.75) |

The 165 references in the upper two bands contributed 82% of the net new matching events. In the zero-match band, only 40 seed–reference outcomes gained a match and 47 lost one. These counts describe the fixed figures and the available reference checkpoints. They identify where extra updates helped on this split. A zero-match band does not establish that the construction is out of reach for another model or search procedure.

## Reproduction

The audit accepts the SS2 receipt snapshot with its plan summary and the same frozen GenesisGeo split used elsewhere. The report stores the SHA-256 digest of the test split and the receipt plan and the subset counts by phase. Audit output is aggregate and does not include credentials, model weights, machine usernames or checkpoint paths.

```sh
python -m bench.difficulty_fleet_snapshot "$RECEIPTS" "$FIGURE_SPLIT" /tmp/fleet-complete-pairs.json
python -m bench.difficulty_matched_budgets "$RECEIPTS" "$TARGETED" "$FIGURE_SPLIT" /tmp/targeted-budget-results.json
python -m bench.difficulty_fleet_snapshot "$FRESH_RECEIPTS" "$FIGURE_SPLIT" /tmp/small-budget-difficulty.json --small-difficulty
```

The targeted receipt folder contains the files from the same coordinator archives and a copy of the exact [targeted plan](targeted-budget-plan.json) under its published filename.
