# ZPD difficulty follow-up, 19 December 2026

## Training recipes on the workers

The initial snapshot contained 738 held-out test receipts and 360 complete matched pairs. Both arms of a pair shared the worker, random seed, figure split, four-rank decoder and BF16 training. The audit verifies the completed training logs, validation-selected checkpoint steps and exact prediction digests. An additional 18 test receipts do not enter the complete pairs. The comparison uses the same held-out figures as the earlier study and new model checkpoints trained on additional seeds. [Paired records](fleet-replication-initial.json)

| Change | Complete pairs | Multi-point exact matching change | 95% interval | Median paired training time |
|---|---:|---:|---:|---:|
| Large, 6,000 to 10,000 updates | 17 | +4.77 pp | +2.02 to +7.58 pp | 1.66× |
| Medium SwiGLU, 6,000 to 10,000 updates | 68 | +5.33 pp | +3.63 to +7.18 pp | 1.66× |
| Medium GELU to SwiGLU, microbatch 4 | 72 | −1.18 pp | −2.61 to +0.25 pp | 1.06× |
| Medium GELU to SwiGLU, microbatch 8 | 36 | −1.61 pp | −3.32 to +0.09 pp | 1.05× |
| Small to Medium SwiGLU, microbatch 4 | 65 | +3.44 pp | +1.64 to +5.41 pp | 1.41× |
| Small, microbatch 4 to 8 | 102 | −0.10 pp | −1.13 to +0.91 pp | 0.52× |

The intervals independently resample matched seed pairs and normalized figures. The timing ratios come from uninterrupted pairs on the same worker. Changing the training horizon also changes the learning-rate schedule. The longer runs first matched the best short-run validation loss at a median of 6,750 updates for Large and 7,000 for Medium SwiGLU. The correlation between a checkpoint's best validation loss and multi-point matching varied within recipes. [Comparison and persistence figure](fleet-difficulty.pdf) · [Timing and checkpoint records](fleet-replication-initial.json)

Normalizing auxiliary names and supported predicate symmetries preserved the main effects. The gains for longer Large and Medium SwiGLU runs were 4.98 and 5.53 percentage points. The Small microbatch difference was −0.11 points, with an interval spanning zero. The normalization is conservative and preserves the order of construction declarations. [Notation replay](fleet-notation-initial.json)

## Which references stay difficult

The 72 Medium GELU checkpoints from the microbatch-four comparison missed 45 of 1,479 one-point references and 142 of 504 multi-point references in every saved four-rank beam. For 106 of those 142 multi-point misses, a checkpoint did produce a standalone and translatable match to the first reference clause. Among 102 Small checkpoints at microbatch eight, all missed 65 one-point and 165 multi-point references, and a model supplied the translatable reference opening on 118 of those 165 multi-point rows. [Persistence by recipe](fleet-persistence-initial.json)

Within the Medium GELU recipe, 155 multi-point references evaded the first 36 checkpoints. The next 36 recovered 13. The Spearman correlation of the two halves' per-row matching rates was 0.961 on multi-point rows. The comparison conditions on the same figures and checkpoint recipes. The curves in the figure give the exact expected miss fraction for uniform sampling of checkpoints without replacement within each observed recipe. [Seed-half and finite-sample records](fleet-persistence-initial.json)

In a leave-one-worker-out comparison, reference frequencies from the five other workers predicted multi-point success on the same figures with mean within-checkpoint AUC of 0.905 to 0.919 across the six held-out workers. The reference-size baseline reached 0.578 to 0.591 within the multi-point band. The checkpoint's calibration used separate figure folds, and AUC compared items within each held-out fold. Fitting an additive item-response model gave almost the same results as the empirical frequencies. This quantifies transfer across checkpoint families and devices for figures with prior evidence. [Item difficulty transfer](fleet-item-transfer.json)

## Dividing a fixed proposal budget

One single-checkpoint recipe was selected from the first half of each matched Medium seed series by overall exact matching. The single-checkpoint policy then competed with the two checkpoint variants on the remaining seeds. At four supplied proposals, interleaving the two Medium variants and filling vacant slots with distinct finished proposals improved multi-point exact matching from 29.49% to 36.08% at microbatch four and from 30.19% to 36.51% at microbatch eight. The crossed intervals for the gains were +5.32 to +7.98 and +4.73 to +8.02 percentage points. The held-out phase uses new seeds and the same input figures. [Saved proposal comparisons](fleet-ensembles-initial.json)

In a separate comparison, consecutive seeds formed disjoint blocks. Two 6,000-update checkpoints supplied four proposals together. The benchmark was one 10,000-update checkpoint, averaged across both seed choices in the block. The two shorter trainings took roughly 1.20 times as long in total. The observed gains from interleaving were 1.77 percentage points for Large and 1.17 points for Medium SwiGLU, with both crossed intervals spanning zero. These policies replay existing beams. Their training cost and retained proposal budget are measured separately from the cost of generating the beams. [Training budget and proposal outcomes](fleet-ensembles-initial.json)

Repeating the four-slot comparison on the two archived Kaggle seeds also improved multi-point matching. The single Medium recipe and the mixed policy matched 29.56% and 36.31% at seed 2, and 33.33% and 39.98% at seed 11. The two pairs provide a separate implementation and training environment on the same benchmark. [Kaggle replay records](fleet-ensembles-initial.json)

## Independent proof verification

The revised checker rechecked all 37 previously recorded JGEXDiv deduction transcripts with identical starting figures and proof text. It approved 27, up from 19. Four additional transcripts use checked deductions for a parallel-cut similarity, equal tangent lengths, reflected equilateral similarity, and a length-ratio goal. The other four establish triangle relations directly from the specified construction. They are reported separately from derived proof steps. The new checker verifies corresponding lengths and exact orientation when the requested result is triangle similarity or congruence. [Fixed-transcript recheck](scanner-trace-audit.json) · [JGEXDiv archive](https://github.com/fieldsmodelorg/JGEXDiv/blob/main/data/dataset)

Under the same source-reviewed starting figures, both search policies verified the same three Latvian groups and no USAMO groups. Their net gain was zero. This repeat used the revised triangle and tangent checker before the separate angle-translation experiment. [Latvian comparison](latvian-policy-summary.json) · [USAMO comparison](usamo-policy-summary.json)

## Translation of directed angles

When a directed angle equality mentions the new point once, its unknown segment determines a line through one existing vertex. The translator now uses that native line construction, with equality sides and the two angle directions rearranged as needed. This admitted 66 additional starting figures on the 1,983-row split, from 625 to 691. The same saved Medium GELU, Medium SwiGLU and Small beams yielded only two additional translated candidates on figures both translators already accepted. The separate numerical preflight passed the original goals on 944 of 1,056 drawings of the 66 newly admitted figures. Of the 66 original inputs, 63 passed at seed zero. [Translation coverage](angle-translation-coverage.json) · [Numerical preflight](angle-translation-preflight.json)

Deduction on 24 distinct newly translated figures with valid seed-zero drawings returned two unchecked transcripts and reached four goals without a transcript. Sixteen attempts reached the resource limit and two saturated. None returned a verified proof within the fixed search allowance. The new translation widens the usable input syntax, while proof coverage remains limited in this diagnostic. [Deduction results](angle-translation-search.json)

## Reproducibility

Use the frozen GenesisGeo figure split and the private copy of the complete Windows receipts. The evidence folder contains the three queue manifests and per-job files under `pc*/artifacts/`. Both recipe comparisons and proposal replays validate the prediction digests against the saved test receipts. [Earlier archive layout](../dec17-evening/README.md#reproduce-the-comparisons)

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
python -m bench.difficulty_fleet_replication "$ZPD_FLEET_RECEIPTS" /tmp/zpd-fleet.json
python -m bench.difficulty_fleet_persistence "$ZPD_FLEET_RECEIPTS" /tmp/zpd-persistence.json
python -m bench.difficulty_fleet_ensemble "$ZPD_FLEET_RECEIPTS" /tmp/zpd-ensemble.json
python -m bench.difficulty_fleet_transfer "$ZPD_FLEET_RECEIPTS" /tmp/zpd-transfer.json
python -m bench.render_fleet_replication /tmp/zpd-fleet.json /tmp/zpd-persistence.json /tmp/zpd-fleet.pdf
```
