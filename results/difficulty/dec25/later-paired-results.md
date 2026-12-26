# Did longer training reach the hardest references?

Across 162 new Small seed pairs, the longer schedule increased exact matching on multi-point constructions from 16.51% to 24.56%. The change was +8.05 percentage points. The earlier 32-pair comparison gave +8.36 points. Both comparisons use the same test figures, so this is a replication across training seeds. [Earlier comparison](../dec23/small-budget-difficulty.json) · [New measurements](later-paired-results.json)

## Where the gain came from

The difficulty bands were fixed by 16 earlier Medium GELU checkpoints. For each of the 504 multi-point test references, count how many of those checkpoints reproduced the entire reference among their four candidates. The new Small checkpoints played no role in setting the bands.

| Matches among 16 reference models | Test rows | Starting figures | Small at 6,000 | Small at 10,000 | Change in points | 95% interval in points |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 186 | 131 | 0.80% | 0.73% | −0.08 | −0.52 to +0.32 |
| 1–5 | 153 | 101 | 9.79% | 14.52% | +4.73 | +2.15 to +7.20 |
| 6–10 | 76 | 52 | 27.04% | 44.07% | +17.03 | +11.87 to +22.31 |
| 11–16 | 89 | 60 | 51.91% | 74.99% | +23.08 | +17.67 to +28.66 |
| All | 504 | 319 | 16.51% | 24.56% | +8.05 | +6.24 to +9.92 |

There were 11,432 new matches and 4,858 lost matches across all 162 × 504 comparisons. The upper two bands contributed 5,425 of the 6,574 net gains (82.5%). In the zero band, 198 gains and 221 losses gave a net change of −23 out of 30,132 comparisons. The interval includes zero. A match can appear at either budget even in this band because the reference models used different seeds and a different architecture.

Across all multi-point rows, 158 seeds improved, three worsened and one tied. For references with at least three points, the change was +4.77 points (95% interval +2.61 to +7.32). These 115 rows overlap the frequency bands. The two ways of grouping difficulty answer different questions.

## Four within-worker comparisons

All 374 seed pairs had two completed training jobs and two completed held-out evaluations. Each row compares two recipes on the same worker. The time column is the median of the individual longer-to-shorter or second-to-first training-time ratios.

| First recipe → second recipe | Pairs | Multi-point change in points | 95% interval in points | Time ratio |
| --- | ---: | ---: | ---: | ---: |
| Small, 6,000 → 10,000 updates | 162 | +8.05 | +6.24 to +9.92 | 1.65 |
| Medium SwiGLU, 8,000 → 10,000 updates | 57 | +1.99 | +0.65 to +3.33 | 1.25 |
| Small → Medium SwiGLU, both at 8,000 updates | 74 | +5.60 | +3.78 to +7.41 | 1.42 |
| Medium GELU → Medium SwiGLU, both at 8,000 updates | 81 | −0.26 | −1.80 to +1.30 | 1.06 |

The Small-to-Medium comparison changes model size from 11.2 to 32.7 million parameters and changes the feed-forward layer. The last row holds the parameter count fixed and tests the feed-forward choice. Each budget uses its own learning-rate schedule. The four rows came from separate workers and seed ranges, so their time ratios are local to the respective comparisons.

The Medium SwiGLU budget comparison showed a small positive difference in the zero band (+0.72 points, interval +0.06 to +1.43). This exploratory subgroup result deserves a separate test. The intervals are marginal, with no adjustment for multiple subgroup comparisons. The measured outcome is a finished candidate matching a known construction. Neither proof success nor student difficulty follows from a matching rate.

## Reproduction

A [separate overnight check](../dec26/README.md) repeated all four comparisons on 81 additional pairs. The command `python3 results/difficulty/dec25/check-pairs.py --overnight` checks both snapshots in the complete repository or offline bundle.

The [paired outcomes](paired-outcomes.csv.gz) contain no problem text, private training logs or weights. Each row represents one of 1,983 test examples. The first four columns give its zero-based row number, starting-figure group, point band and the number of matches among the 16 reference models. Each other column is a seed. Its value is 0 for neither recipe matching, 1 for the first only, 2 for the second only and 3 for both. The [JSON report](later-paired-results.json) maps seeds to recipes.

Download those two files and [the recount script](check-pairs.py) to one directory. Run `python3 check-pairs.py` with standard Python. This checks every reported rate, gain, loss, seed direction and row and figure count. The raw-receipt audit below also checks provenance and recomputes intervals.

The coordinator cutoff was 25 December 2026 at 22:00 Riga time. The snapshot includes every complete d23q pair whose two tests finished after 23 December at 20:45 and by that cutoff. All eligible pairs had complete receipts. Unfinished runs were outside the snapshot. Session logs, test receipts and compressed predictions were checked against the frozen figure split, checkpoint selection, training configurations and hashes. The earlier and later seed sets were disjoint. The intervals use 3,000 paired resamples of seeds and starting figures, retaining all rows of a sampled figure together. A figure can occur in more than one band.

For the owner, extract the private archives under `geo-lm/runs/evidence/2026-12-23/fresh-paired-receipts.tar.gz` and `geo-lm/runs/evidence/2026-12-25/later-paired-receipts.tar.gz` into separate directories. The archived results contain predictions and run logs. The public JSON contains aggregate counts and prediction hashes for each pair.

```sh
python -m bench.difficulty_later_pairs "$EARLIER" "$LATER" "$FIGURE_SPLIT" /tmp/later.json --outcomes /tmp/paired.csv.gz
cmp /tmp/later.json results/difficulty/dec25/later-paired-results.json
cmp <(gzip -dc /tmp/paired.csv.gz) <(gzip -dc results/difficulty/dec25/paired-outcomes.csv.gz)
```

[Audit code](../../../bench/difficulty_later_pairs.py) · [Figure-split checks](../../../bench/difficulty_analysis.py) · [Paired uncertainty calculation](../../../bench/difficulty_fleet_replication.py)
