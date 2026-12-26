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
