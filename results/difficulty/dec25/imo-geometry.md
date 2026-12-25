# Do the IMO score baselines transfer to geometry?

The seven-edition comparison used all 42 problems from 2020 through 2026. A separate evaluation kept the same predictors but scored them only on nine problems about fixed plane figures. On these nine problems, adding the other day's score band to the problem's position reduced mean absolute error from 1.31 to 0.54 points out of seven. The improvement held in every edition. [All-topic baseline](../dec23/imo-score-prediction.md) · [Geometry results by edition](imo-geometry.json)

## Selection by problem statement

The primary subset includes a fixed Euclidean figure with a geometric conclusion, such as a length, angle, parallelism, tangency or incidence. The broader subset also includes a line-covering question and a game on a changing triangle. The classification is a retrospective reading of the problem statements. It is independent of the scanner's success on those statements.

| Edition | Fixed figures, problem numbers | Additional problems in broader selection |
| --- | --- | --- |
| [2020](https://www.imo-official.org/problems/2020/) | 1 | — |
| [2021](https://www.imo-official.org/problems/2021/) | 3, 4 | — |
| [2022](https://www.imo-official.org/problems/2022/) | 4 | — |
| [2023](https://www.imo-official.org/problems/2023/) | 2, 6 | — |
| [2024](https://www.imo-official.org/problems/2024/) | 4 | — |
| [2025](https://www.imo-official.org/problems/2025/) | 2 | 1, line covering |
| [2026](https://www.imo-official.org/problems/2026/) | 2 | 4, triangle game |

## Comparison

The unit of prediction is a problem's mean mark for a group of contestants with 0–7, 8–14 or 15–21 points on the other day. The first predictor pools the training marks by position within a day. The second also separates the three groups. Both use all topics in the training years. Within each held-out edition, errors are weighted by the number of people in each group. Each edition has equal weight in the final mean.

| Evaluation | Problems | Position only | Position and band |
| --- | ---: | ---: | ---: |
| All topics, leave one year out | 42 | 1.212 | 0.506 |
| Fixed figures, leave one year out | 9 | 1.314 | 0.544 |
| Broader selection, leave one year out | 11 | 1.285 | 0.439 |
| Fixed figures, earlier years only | 5 | 1.415 | 0.657 |
| Broader selection, earlier years only | 7 | 1.364 | 0.484 |

The first three rows hold out each year in turn and use the other six. The last two evaluate 2023 through 2026 using only earlier years, starting with 2020–2022 for the first prediction. On fixed figures, the combined predictor improved on position alone in each of these four chronological folds. Its largest remaining error was 1.02 points in 2026. These are small, overlapping retrospective evaluations. The groups require the other day's marks, so the results address group averages after both days. They do not measure performance on individual students or establish that a scanner can rank the tasks.

## Reproduction

The input contains group counts and awarded point totals. No names or individual score records are needed. The script checks that each problem has three disjoint bands whose contestant counts and point totals reconcile with the edition.

```sh
python3 -m bench.imo_geometry_transfer results/difficulty/dec17-evening/imo-other-day-correlation.json /tmp/imo-geometry.json
cmp /tmp/imo-geometry.json results/difficulty/dec25/imo-geometry.json
```

[Audit code](../../../bench/imo_geometry_transfer.py) · [Source counts](../dec17-evening/imo-other-day-correlation.json) · [Official results](https://www.imo-official.org/results/)
