# Overnight replication of construction difficulty

The 81 additional pairs reproduced the Small model's overall gain. They did not resolve the earlier small improvement for Medium SwiGLU on the 186 least frequently matched references. This is supplementary evidence from a later window on the same test split. [Prior 374 pairs](../dec25/later-paired-results.md) · [New measurements](overnight-pairs.json)

## What changed on new seeds?

The comparison covers two completed training jobs and their two held-out tests per seed. The two arms use the same worker. The top four finished candidates are checked for exact agreement with a known construction. The 504 multi-point rows contain 319 starting figures. The 186-row subset contains 131 figures and was fixed by the 16 earlier Medium GELU checkpoints that missed all those rows.

| Matched change | New pairs | All 504 rows, change in percentage points | 95% interval | Zero-match band, change in points | 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| Small, 6,000 → 10,000 updates | 35 | +8.77 | +6.58 to +11.12 | −0.11 | −0.73 to +0.45 |
| Medium SwiGLU, 8,000 → 10,000 updates | 12 | +0.15 | −2.31 to +2.72 | +0.22 | −1.08 to +1.56 |
| Small → Medium SwiGLU at 8,000 updates | 16 | +5.98 | +3.19 to +8.85 | +0.44 | −0.40 to +1.39 |
| Medium GELU → Medium SwiGLU at 8,000 updates | 18 | −1.40 | −4.08 to +1.16 | −0.30 | −1.13 to +0.52 |

For Small, all 35 pairs improved across the 504 rows. The longer schedule recovered 2,539 matches and lost 992, a net gain of 1,547 out of 17,640 comparisons. In the zero-match band it gained 44 and lost 51. The median paired training-time ratio was 1.65. The 32- and 162-pair studies reported gains of 8.36 and 8.05 points, respectively, on the same 504 rows. These studies measure stability across training seeds. The test figures are shared.

The earlier 57 Medium SwiGLU pairs showed an exploratory gain of +0.72 points in the zero-match band. In the 12 overnight pairs the difference was +0.22 points, with 33 gains and 28 losses. Four seeds improved on this band, five worsened and three tied. The interval spans zero and includes the earlier estimate. The new data leave open both a small benefit and no material change. All four comparisons were inconclusive for that subset.

The Small-to-Medium comparison also changes model size and the feed-forward layer. The GELU-to-SwiGLU comparison holds parameter count fixed. Each training budget has its own learning-rate schedule. The results address reference matching. They do not establish that the models find more proofs or that students find the corresponding problems harder.

## Final follow-up on 63 additional pairs

The last audit covered complete pairs whose two tests ended after 08:45 and by 17:15 Riga time on 26 December. It used the same reference bands and test split. All 63 seeds were distinct from the 455 in the two previous snapshots. The SS2 check validated the prediction hashes, test targets, beam settings and match counts. The public table records each paired outcome. [Final summary](final-pairs.json) · [Outcomes](final-outcomes.csv.gz)

| Matched change | Pairs | Change on 504 rows | Change on 186 zero-band rows |
| --- | ---: | ---: | ---: |
| Small, 6,000 → 10,000 updates | 27 | +8.16 points | +0.34 points |
| Medium SwiGLU, 8,000 → 10,000 updates | 9 | +1.46 points | +0.54 points |
| Small → Medium SwiGLU at 8,000 updates | 13 | +5.42 points | −0.08 points |
| Medium GELU → Medium SwiGLU at 8,000 updates | 14 | −0.28 points | +0.42 points |

All 27 Small pairs improved on the 504 rows. The 95% interval was +5.77 to +10.70 points. For the zero band it was −0.36 to +1.08. The Medium SwiGLU budget comparison had an interval of −0.45 to +1.73 for the same band. These intervals use 3,000 joint resamples of paired seeds and figures. The last two comparisons are descriptive. A change of sign in the Small zero band across snapshots is consistent with the uncertainty of each estimate.

Run `python3 results/difficulty/dec25/check-pairs.py --all` to verify all 518 pairs. This check recounts the rates from the published tables, including the two bands reported for the last snapshot. The separate coverage analysis below deliberately uses the first two snapshots.

## How much does another checkpoint add?

The two snapshots contain 197 distinct Small pairs at microbatch eight. A different question is how many **distinct** references appeared at least once. At 6,000 updates, the union covered 320 of 504 multi-point rows. At 10,000 it covered 363. Both sets covered 314 rows, with six found only by the shorter schedule and 49 only by the longer schedule. The remaining 135 had no match in either. Of the 186 zero-band rows, 129 remained unmatched at both budgets. [Coverage calculation](coverage.json)

| Checkpoints per budget | Expected distinct matches out of 504, short / long | Expected distinct matches out of 186, short / long |
| ---: | ---: | ---: |
| 1 | 83.3 / 124.5 | 1.5 / 1.3 |
| 4 | 168.0 / 220.5 | 5.2 / 5.0 |
| 16 | 244.0 / 293.1 | 13.6 / 15.9 |
| 64 | 293.8 / 339.4 | 25.4 / 35.8 |
| 128 | 310.8 / 354.8 | 31.5 / 45.8 |
| 197 | 320 / 363 | 35 / 51 |

For a row matched by h of the 197 checkpoints, a uniformly selected set of k distinct checkpoints misses it with probability C(197 − h, k) / C(197, k). Here C is the binomial coefficient. Summing one minus that probability over the rows gives the expected distinct count. The table uses exact counts over the observed checkpoints. It makes no prediction about future seeds. The union can grow even when the average match rate per checkpoint is unchanged. For example, among the 186 rows the longer budget covered 16 more distinct rows across all 197 checkpoints, despite a slightly lower average per checkpoint. This is a retrospective upper bound for a pool with known references. A practical search would still need to choose which proposals to test.

The full table can be regenerated with `python3 results/difficulty/dec26/coverage.py`. [Source code](coverage.py)

## Checking the evidence

The window includes every complete d23q pair whose two tests finished after 22:00 on 25 December and by 08:45 on 26 December 2026, Riga time. All 81 eligible pairs had complete receipts. The 162 prediction hashes and all 321,246 binary arm outcomes agreed with the independent SS2 audit. The 374 earlier pairs and the new 81 use disjoint seeds and identical row, figure and reference-band assignments. The intervals in the table are from 3,000 joint resamples of seed pairs and starting figures, with rows from the same figure kept together. The separate SS2 check used a different random generator and reached the same qualitative conclusions for both budget comparisons.

Run the following command at the root of the offline bundle or repository. It uses standard Python, verifies the compressed tables against their contents and recounts the rates and gains, losses and ties for every band.

```sh
python3 results/difficulty/dec25/check-pairs.py --overnight
```

[Paired outcomes](overnight-outcomes.csv.gz) · [Recount script](../dec25/check-pairs.py) · [Column definitions](../dec25/later-paired-results.md#reproduction)

To repeat the full audit, use the earlier 16-model reference snapshot and the new receipts from the private `geo-lm/runs/evidence/2026-12-26/overnight-paired-receipts.tar.gz` archive. The original source includes private logs and is kept separately from the public summary. Extract the two snapshots into separate directories. The frozen split and the reference archive are the same as in the December 25 study.

```sh
python -m bench.difficulty_later_pairs "$EARLIER" "$OVERNIGHT" "$FIGURE_SPLIT" /tmp/overnight.json --outcomes /tmp/overnight.csv.gz
cmp /tmp/overnight.json results/difficulty/dec26/overnight-pairs.json
cmp <(gzip -dc /tmp/overnight.csv.gz) <(gzip -dc results/difficulty/dec26/overnight-outcomes.csv.gz)
```

[Full receipt audit](../../../bench/difficulty_later_pairs.py) · [Fixed reference bands](../dec23/small-budget-difficulty.json)
