# Does a longer search verify more proofs?

A 30-second search budget verified the same three Latvian problem groups and zero USAMO groups as the 15-second budget. This held for given-point deduction and for search allowing one auxiliary point. All three groups verified using the given points. [Paired counts and report fingerprints](scanner-budget-analysis.json) · [Frozen cohort and source review](../../scanner-evaluation/dec17-reviewed/)

| Cohort and policy | Verified groups, 15 / 30 seconds | Resource-limit outcomes, 15 / 30 seconds | Local p95 in seconds, 15 / 30 |
| --- | ---: | ---: | ---: |
| Latvian, deduction | 3 / 3 | 1 / 1 | 19.07 / 33.83 |
| Latvian, one point | 3 / 3 | 7 / 5 | 20.06 / 33.73 |
| USAMO, deduction | 0 / 0 | 5 / 5 | 20.16 / 35.75 |
| USAMO, one point | 0 / 0 | 7 / 7 | 20.07 / 35.33 |

Two Latvian one-point attempts moved from a resource limit to exhausting the configured search. Both still lacked verified proofs. Six Latvian goals reached a goal without a printable transcript in every condition. These outcomes distinguish the search budget from extracting and checking a proof. A prior opt-in traceback experiment targeted the latter and verified both goals of one additional Latvian group. [Earlier traceback comparison](../../scanner-evaluation/dec17-reviewed/exploratory-recovery-summary.json)

## What stays comparable

The study used the 24 source-reviewed groups, with 26 formal goals and 104 total attempts. The original denominators remain 20 Latvian and ten USAMO groups. All compared starting figures matched exactly between policies and budgets, and the recorded points passed their source placement checks. A group passed when every one of its goals produced an independently verified proof within the assigned budget.

The two schedules had 15 or 30 seconds after loading, with corresponding process CPU limits of 25 or 40 seconds. Both had 15 seconds for loading, 1,024 MiB for the process tree, one logical CPU and the same checker. Local p95 includes loading and independent checking. This rerun uses the previously reviewed cohort. It measures the effect of this budget increase under the fixed rule set and candidate policy.

## Reproduction

Use the reviewed plan from `results/scanner-evaluation/dec17-reviewed/plan`. In the project Python environment set `PYTHONHASHSEED=0`, `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1` and `OPENBLAS_NUM_THREADS=1`. Pin all searches to the same logical CPU. For each of `latvian-inputs.txt` and `usamo-inputs.txt`, run `python -m bench.scanner_solver` with `--reviewed-plan` set to `reviewed-inputs.json` in the same directory and `--policy deduction one_point`. Use `--search-seconds 15 --cpu-seconds 25` for the short budget and `--search-seconds 30 --cpu-seconds 40` for the long budget. Save the four outputs as `latvian-15.json`, `latvian-30.json`, `usamo-15.json` and `usamo-30.json`. Analyze them with `python -m bench.scanner_budget_audit REPORT_DIRECTORY PLAN_DIRECTORY OUTPUT.json`.
