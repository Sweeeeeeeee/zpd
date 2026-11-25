# Latvia’s delegation at six International Mathematical Olympiads

Latvia’s delegation scored higher on average on the proved problem in all three editions where the archived deduction baseline proved one item and exhausted its rules on the other. Across those three editions, 15 of 18 contestant-edition comparisons favored the proved item and three tied. Each participant’s two scores came from the same edition. [Official Latvia team history](https://www.imo-official.org/results/team/country/LVA/) · [Existing international comparison](../score-comparison.md)

| IMO edition | Contestants | First item mean / 7 and solver result | Second item mean / 7 and solver result | Second minus first, mean points | First higher / tie / second higher |
|---|---:|---|---|---:|---:|
| [2004](https://www.imo-official.org/results/team/year/2004/country/LVA/) | 6 | P1 · 4.83 · proved | P5 · 0.67 · proved | −4.17 | 5 / 1 / 0 |
| [2008](https://www.imo-official.org/results/team/year/2008/country/LVA/) | 6 | P1 · 2.50 · exhausted | P6 · 0.00 · exhausted | −2.50 | 5 / 1 / 0 |
| [2010](https://www.imo-official.org/results/team/year/2010/country/LVA/) | 6 | P2 · 0.17 · exhausted | P4 · 4.33 · proved | +4.17 | 0 / 0 / 6 |
| [2012](https://www.imo-official.org/results/team/year/2012/country/LVA/) | 6 | P1 · 6.50 · proved | P5 · 0.33 · exhausted | −6.17 | 6 / 0 / 0 |
| [2015](https://www.imo-official.org/results/team/year/2015/country/LVA/) | 6 | P3 · 0.00 · exhausted | P4 · 1.83 · proved | +1.83 | 0 / 3 / 3 |
| [2019](https://www.imo-official.org/results/team/year/2019/country/LVA/) | 6 | P2 · 0.17 · exhausted | P6 · 0.00 · exhausted | −0.17 | 1 / 5 / 0 |

The item means include zero scores. Mean differences use unrounded point totals. The same-outcome pairs also vary in score. In 2004 deduction proved both problems, and the delegation mean differed by 4.17 points. In 2008 deduction exhausted both formalizations of P1 and the single formalization of P6, with delegation means of 2.50 and 0.00. [Frozen solver records](../ddar_only.jsonl) · [International problem and encoding match](../score-comparison.md)

## Scope and verification

We used exactly the six edition–problem pairs selected by the earlier benchmark’s coverage. The solver outcomes come from its historical seed-0 Yuclid deduction baseline, with a 60-second search limit and a 2,048 MiB memory budget. An official problem counted as proved when every available formalization was proved. The Latvian pupils contribute to the international aggregate, so this comparison describes a delegation within the same benchmark sample. Each record represents one contestant in one edition. The same pupil can appear in multiple editions. The six pairs support descriptive comparisons within these delegations.

On 25 November 2026, we matched official country code `LVA` in each edition’s individual results. Each edition had six Latvian contestants with marks for all six items. All 36 individual total scores equalled the sum of the six item marks. All 36 edition–item totals agreed with Latvia’s official team table. Participant-level rows were used to count the signs of the paired differences. The saved file contains counts and totals by edition. An independent check from the six delegation pages reproduced the counts and totals. [Aggregate records and individual table links](official-scores.json) · [Official team totals](https://www.imo-official.org/results/team/country/LVA/)

## Reproduce

Run from the project root to validate the aggregate file and join it to the archived solver outcomes.

```sh
python -m bench.imo_latvian_delegation
```

For an independent source check, open the linked official individual or delegation page for one year. Export only the six Latvian contestants’ numeric columns, in the order total, P1, P2, P3, P4, P5, P6, as whitespace-separated rows without a header. Keep the temporary input outside the repository and pass its path to the checker.

```sh
python -m bench.imo_latvian_delegation --check-table 2010 /path/to/latvia-2010.tsv
```
