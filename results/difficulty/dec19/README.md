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

On three Small microbatch-eight seeds run on the same worker, the 6,000-, 8,000- and 10,000-update regimens matched 16.53%, 19.78% and 24.67% of multi-point references. Median training times were 346, 456 and 573 seconds. Moving from 8,000 to 10,000 updates gained 4.89 percentage points at 1.25 times the training time. The crossed interval was −2.85 to +12.84 points. The 8,000-update arm reused the same three 10,000-update controls used for the shorter regimen. [Prioritized training records](fleet-prioritized-runs.json)

## Which references stay difficult

The 72 Medium GELU checkpoints from the microbatch-four comparison missed 45 of 1,479 one-point references and 142 of 504 multi-point references in every saved four-rank beam. For 106 of those 142 multi-point misses, a checkpoint did produce a standalone and translatable match to the first reference clause. Among 102 Small checkpoints at microbatch eight, all missed 65 one-point and 165 multi-point references, and a model supplied the translatable reference opening on 118 of those 165 multi-point rows. [Persistence by recipe](fleet-persistence-initial.json)

Within the Medium GELU recipe, 155 multi-point references evaded the first 36 checkpoints. The next 36 recovered 13. The Spearman correlation of the two halves' per-row matching rates was 0.961 on multi-point rows. The comparison conditions on the same figures and checkpoint recipes. The curves in the figure give the exact expected miss fraction for uniform sampling of checkpoints without replacement within each observed recipe. [Seed-half and finite-sample records](fleet-persistence-initial.json)

In a leave-one-worker-out comparison, reference frequencies from the five other workers predicted multi-point success on the same figures with mean within-checkpoint AUC of 0.905 to 0.919 across the six held-out workers. The reference-size baseline reached 0.578 to 0.591 within the multi-point band. The checkpoint's calibration used separate figure folds, and AUC compared items within each held-out fold. Fitting an additive item-response model gave almost the same results as the empirical frequencies. This quantifies transfer across checkpoint families and devices for figures with prior evidence. [Item difficulty transfer](fleet-item-transfer.json)

We classified the 504 multi-point references using the matching frequencies of 72 standard Medium checkpoints from a worker outside each training comparison. Longer schedules concentrated their gains on references with previous matches. The 97 references matched more than two-thirds of the time contributed about 47% of the Medium SwiGLU gain and 60% of the Large gain. On the 142 references missed by all 72 standard Medium checkpoints, both longer regimens averaged a change of −0.08 percentage points. The intervals for that tier spanned zero. [Training gains by difficulty](fleet-horizon-difficulty.json)

A single nearest training reference recovered 20 of those 142 after notation normalization. All 20 had a different starting figure under the name, declaration-order and predicate-symmetry audit. This endpoint measures recovery of the archived reference. [Training-neighbor replay](fleet-horizon-difficulty.json)

| Prior matching frequency | Multi-point references | Medium SwiGLU 6k to 10k | Large 6k to 10k |
|---|---:|---:|---:|
| Zero | 142 | −0.08 pp | −0.08 pp |
| Above zero to one-third | 176 | +3.30 pp | +2.37 pp |
| Above one-third to two-thirds | 89 | +9.47 pp | +6.28 pp |
| Above two-thirds | 97 | +13.11 pp | +14.86 pp |

## Dividing a fixed proposal budget

One single-checkpoint recipe was selected from the first half of each matched Medium seed series by overall exact matching. The single-checkpoint policy then competed with the two checkpoint variants on the remaining seeds. At four supplied proposals, interleaving the two Medium variants and filling vacant slots with distinct finished proposals improved multi-point exact matching from 29.49% to 36.08% at microbatch four and from 30.19% to 36.51% at microbatch eight. The crossed intervals for the gains were +5.32 to +7.98 and +4.73 to +8.02 percentage points. The held-out phase uses new seeds and the same input figures. [Saved proposal comparisons](fleet-ensembles-initial.json)

In a separate comparison, consecutive seeds formed disjoint blocks. Two 6,000-update checkpoints supplied four proposals together. The benchmark was one 10,000-update checkpoint, averaged across both seed choices in the block. The two shorter trainings took roughly 1.20 times as long in total. The observed gains from interleaving were 1.77 percentage points for Large and 1.17 points for Medium SwiGLU, with both crossed intervals spanning zero. These policies replay existing beams. Their training cost and retained proposal budget are measured separately from the cost of generating the beams. [Training budget and proposal outcomes](fleet-ensembles-initial.json)

Repeating the four-slot comparison on the two archived Kaggle seeds also improved multi-point matching. The single Medium recipe and the mixed policy matched 29.56% and 36.31% at seed 2, and 33.33% and 39.98% at seed 11. The two pairs provide a separate implementation and training environment on the same benchmark. [Kaggle replay records](fleet-ensembles-initial.json)

A separate decode generated width-two and width-four beams from the same retrieved checkpoints on a frozen sample of 512 distinct figures. The row selection used a digest order and retained one reference per normalized figure, with 256 references in each band. At seed 32203, the two newly generated width-two beams jointly matched 98 multi-point references. Truncating the two generated width-four lists to their first two ranks matched 89, and one GELU width-four beam matched 85. The generated pair took 537.0 seconds of serial CPU decoding versus 308.4 seconds for that single beam. Its 5.08-percentage-point gain had a figure interval of −1.17 to +11.33 points. Filling four distinct slots from both width-four beams also matched 98 references. [Actual beam-width comparison](fleet-beam-width-s32203.json)

In the same pair, a separate continuation pass started from each checkpoint's first translatable opening. Interleaving the ordinary and continuation beams into four supplied slots raised GELU from 83 to 115 matches and SwiGLU from 77 to 118 on the 251 figures with multiple reference clauses. When the known reference opening was supplied, the models matched 187 and 183. The reference-opening results diagnose the cost of choosing the opening. [Predicted and reference opening runs](fleet-continuation-s32203.json)

Continuing from the nearest training reference's opening produced a comparable improvement on the 249 multi-point figures with a distinct retrieved starting figure. At four retained slots, GELU went from 82 ordinary matches to 114 with its own opening and 113 with the retrieved opening. SwiGLU went from 73 to 115 and 108, respectively. These are three allocation policies on the same pair and figures. [GELU retrieval](fleet-retrieved-continuation-gelu32203.json) · [SwiGLU retrieval](fleet-retrieved-continuation-swiglu32203.json)

A routing pilot learned from the other model and held out each figure fold. It allocated continuation to 207 of the 512 figures per model. The mean multi-point matching rate reached 43.55%, compared with 38.67% under the same allocation by a fixed digest and 31.64% with no continuation. The figure-bootstrap interval for the gain over the digest baseline was +1.95 to +8.20 percentage points. The two measured checkpoints share a training seed. [Continuation routing](fleet-routing-s32203.json)

A bounded solver diagnostic used 33 distinct figures from the frozen synthetic split. Selection required different translated proposals between GELU and the mix and included five multi-point references recovered by the mix alone. The given-only policy allowed 20 seconds for initial deduction. Each proposal policy reserved an initial six-second deduction slice and could use up to four proposals within the same 24-second outer search allowance. The saved starting drawings matched across arms, and three failed numerical preflight in every arm. Deduction alone returned 16 transcripts. Each proposal policy returned seven, all from the given points. Each reached candidate deduction on 22 figures. The same nine-step given-point proof passed the revised checker in all four arms. The midpoint positive control passed. [Frozen diagnostic design](fleet-solver-design.json) · [Solver and independent recheck](fleet-solver-summary.json)

Checking the nine-step proof required establishing distinct endpoints from a noncollinear affine basis. The checker verifies each nonzero displacement as a constant rational combination of the basis directions. It also checks length ratios of similar triangles using corresponding sides. Orientation remains required for deductions involving directed angles.

## Independent proof verification

The revised checker rechecked all 37 previously recorded JGEXDiv deduction transcripts with identical starting figures and proof text. It approved 27, up from 19. Four additional transcripts use checked deductions for a parallel-cut similarity, equal tangent lengths, reflected equilateral similarity, and a length-ratio goal. The other four establish triangle relations directly from the specified construction. They are reported separately from derived proof steps. The new checker verifies corresponding lengths and exact orientation when the requested result is triangle similarity or congruence. [Fixed-transcript recheck](scanner-trace-audit.json) · [JGEXDiv archive](https://github.com/fieldsmodelorg/JGEXDiv/blob/main/data/dataset)

An independent end-to-end rerun of both policies with that checker reproduced the same 27 verified encodings in both arms. All 83 accepted encodings shared their starting figures across the two arms. Deduction returned 37 transcripts and one-point search returned 38, with zero verified proofs using an auxiliary. A falsification check on the verified inputs generated 25 proposed goals with a numerical counterexample on the saved drawing. The certificate verified zero such goals. The mutation procedure found no eligible control on two inputs. [Paired end-to-end run](scanner-jgexdiv-paired.json) · [False-goal controls](scanner-jgexdiv-negative.json)

A subsequent check verified the algebra in two more of the frozen proofs, bringing the fixed-transcript count to 29 of 37. In both, the cited relations make twice the target angle zero modulo a half turn. The two candidate directions are parallel and perpendicular. A separate exact noncollinearity certificate for the lines' three endpoints excludes parallel directions. The checker still requires a cited implication for the doubled angle. Eleven of the 29 verified transcripts have checked deduction steps and 18 certify the goal directly from the construction. [Expanded fixed-transcript check](scanner-trace-audit-expanded.json)

With the end-to-end records, input length predicted resource limits with grouped AUC 0.967 in JGEXDiv and 0.783 when transferred to the 26 reviewed contest goals. The structural model predicted verification with AUC 0.969 in JGEXDiv and 0.565 in the reviewed sample, which contains three verified deduction goals. Predicting a timeout transferred better than ranking proof verification. [Difficulty transfer](scanner-jgexdiv-transfer.json)

A separate diagnostic took all ten eligible encodings with helpers supplied in the published JGEXDiv records. Three other helper-bearing encodings had goals outside the scanner's one-goal input format. One of the ten failed numerical preflight. The given-only, first-helper and full-helper policies returned zero transcripts under a 24-second outer search budget. The helper arms allowed up to 16 seconds for one supplied branch. [Reference-helper diagnostic](scanner-jgexdiv-oracle.json)

On the 30 synthetic figures that passed the earlier numerical preflight, given-point deduction returned seven transcripts with a six-second slice and eleven with a twelve-second slice. With a twenty-second deduction slice and a three-second allowance to recover a cyclic traceback, it returned 15 transcripts and independently verified two. The original twenty-second run had 16 transcripts, one of which passed the same verifier on recheck. The added verified proof has four steps. It uses two midpoints to prove parallelism and then transfers a perpendicular direction along the parallel lines. The targeted repeat again recovered and verified this proof from the same starting figure. [Slice and recovery comparison](fleet-solver-budget.json) · [Recovered four-step proof](fleet-solver-recovery-example.json)

Under the source-reviewed contest protocol, both search policies verified the same three Latvian groups and no USAMO groups. The result repeated after the right-angle and similarity replay changes. Starting figures matched in all 26 submitted goals, and each policy recorded zero engine errors. [Latvian comparison](latvian-policy-final-summary.json) · [USAMO comparison](usamo-policy-final-summary.json)

## Translation of directed angles

When a directed angle equality mentions the new point once, its unknown segment determines a line through one existing vertex. The translator now uses that native line construction, with equality sides and the two angle directions rearranged as needed. This admitted 66 additional starting figures on the 1,983-row split, from 625 to 691. The same saved Medium GELU, Medium SwiGLU and Small beams yielded only two additional translated candidates on figures both translators already accepted. The separate numerical preflight passed the original goals on 944 of 1,056 drawings of the 66 newly admitted figures. Of the 66 original inputs, 63 passed at seed zero. [Translation coverage](angle-translation-coverage.json) · [Numerical preflight](angle-translation-preflight.json)

Deduction on 24 distinct newly translated figures with valid seed-zero drawings returned two unchecked transcripts and reached four goals without a transcript. Sixteen attempts reached the resource limit and two saturated. None returned a verified proof within the fixed search allowance. The new translation widens the usable input syntax, while proof coverage remains limited in this diagnostic. [Deduction results](angle-translation-search.json)

## Reproducibility

Use the frozen GenesisGeo figure split and the private copy of the complete Windows receipts. The evidence folder contains the queue manifests and per-job files under `pc*/artifacts/`. Both recipe comparisons and proposal replays validate the prediction digests against the saved test receipts. [Earlier archive layout](../dec17-evening/README.md#reproduce-the-comparisons)

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONHASHSEED=0
python -m bench.difficulty_fleet_replication "$ZPD_FLEET_RECEIPTS" /tmp/zpd-fleet.json
python -m bench.difficulty_fleet_persistence "$ZPD_FLEET_RECEIPTS" /tmp/zpd-persistence.json
python -m bench.difficulty_fleet_ensemble "$ZPD_FLEET_RECEIPTS" /tmp/zpd-ensemble.json
python -m bench.difficulty_fleet_transfer "$ZPD_FLEET_RECEIPTS" /tmp/zpd-transfer.json
python -m bench.render_fleet_replication /tmp/zpd-fleet.json /tmp/zpd-persistence.json /tmp/zpd-fleet.pdf
```
