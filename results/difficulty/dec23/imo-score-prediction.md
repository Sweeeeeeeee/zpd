# How well do IMO score baselines transfer across years?

Across seven IMO editions, position and the other-day score band together estimated group means with 0.51 points of average absolute error on the 0–7 scale. Position alone yielded 1.21 points of error. The prediction used only the other six editions' group marks for training. [Fold-level results](imo-score-prediction.json) · [Audited source counts](../dec17-evening/imo-other-day-correlation.json) · [Official results](https://www.imo-official.org/results/)

## What was measured

The target is the mean awarded mark for one problem within one other-day score band (0–7, 8–14 or 15–21 total on the other day). The study uses all six problems per edition from 2020 through 2026, across mathematical topics. Each of the seven folds holds out a full edition, including its six problems and all their scores. Each predictor pools marks per contestant from the other six editions within the grouping shown in the table.

| Training grouping | Absolute error weighted by band size | Absolute error with equal band weight |
| --- | ---: | ---: |
| All items and all bands | 2.048 | 2.198 |
| Position within one day | 1.212 | 1.421 |
| Other-day score band | 1.724 | 1.778 |
| Position and other-day score band | 0.506 | 0.601 |

Each error measures the difference between a predicted group mean and an actual group mean. Both averages first aggregate over the 18 held-out cells within each edition, then give each edition equal weight. The combined grouping reduced the weighted error relative to position alone on all seven held-out editions. Its per-edition error ranged from 0.401 to 0.713 points.

The analysis estimates differences between groups when their other-day marks are known. It does not forecast a first-day score before the contest or rank individual contestants. Task order and the range of scores in a group are properties of the observed competition. The two predictors rely on them and do not estimate the effect of reordering tasks. The 42 tasks and their band cells remain one seven-edition sample. This result does not validate scanner-based difficulty ratings.

## Reproduction

```sh
python3 -m bench.imo_score_prediction \
  results/difficulty/dec17-evening/imo-other-day-correlation.json \
  /tmp/imo-score-prediction.json
```
