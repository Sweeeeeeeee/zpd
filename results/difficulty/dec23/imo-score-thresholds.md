# When the score scale hides differences

This describes all 42 scored problems from the 2020–2026 International Mathematical Olympiads. Position means first, middle or last within one day, across all topics. For each of the 14 contest days, contestants were grouped by the sum of their marks on the other day. Neither the problem being compared nor the two other problems on its day enters that group definition. The source is the existing reconciliation of the official score lists. [Source moments and counts](../dec17-evening/imo-other-day-correlation.json) · [Threshold audit](imo-score-thresholds.json) · [Official results](https://www.imo-official.org/results/)

## Median contest-day rates

Each cell shows the median share of contestants receiving **zero points / full points**, calculated across the 14 contest days. A day receives equal weight regardless of contestant count. The JSON also includes rates pooled over contestant-days and every numerator and denominator.

| Other-day marks | First item | Middle item | Last item |
| --- | ---: | ---: | ---: |
| 0–7 | 27.3% / 34.7% | 66.1% / 9.8% | 95.3% / 0.0% |
| 8–14 | 2.2% / 81.2% | 26.0% / 34.9% | 74.3% / 1.8% |
| 15–21 | 0.0% / 94.0% | 7.5% / 62.8% | 36.6% / 15.8% |

For the lowest other-day band, the last item left almost everyone at zero on the typical contest day. For the highest band, the first item often left contestants at the ceiling. The middle item retained more room for differences on both ends. The figures describe how the score scale was used. They do not measure a contestant's permanent ability or show that changing position would cause a different result.

This makes the [earlier correlation result](../dec17-evening/imo-other-day-correlation.json) easier to explain. The last item had the weakest median association with other-day performance. The probability of any credit still differed by prior performance band. Within a band, equal marks cannot rank contestants further. A low average score and useful discrimination are separate observations.

## Optional use

For a defense question about difficulty, give the contrast between the 95.3% zero rate on last items in the lowest band and the 94.0% full-credit rate on first items in the highest band. The two percentages refer to different bands and outcomes. Explain why this observation supports reporting a distribution alongside the average. Keep the 18 scored ZPD pairs and this seven-edition comparison labelled as separate cohorts.

Reproduce the table from the saved item and band counts:

```sh
python3 -m bench.imo_score_thresholds \
  results/difficulty/dec17-evening/imo-other-day-correlation.json \
  /tmp/imo-score-thresholds.json
```
