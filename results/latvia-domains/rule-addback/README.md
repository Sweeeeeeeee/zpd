# Restoring similarity rules in three Latvian deductions

This follow-up uses the three formalizations for which the original full deduction proved the goal and the 59-rule deduction reached saturation. For each case, the revised solver reran the 59- and 70-rule controls and tested every nonempty subset of the removed rules cited in the original full proof. Algebraic reasoning remained on. This gives 13 runs on the same formalizations. [Original full deductions](../completed/full-deduction.jsonl) · [Original reduced deductions](../completed/no_similarity-deduction.jsonl) · [Selection, configurations and input hashes](plan.json)

## Measurements

There were five proofs, three saturated deductions and five search timeouts. The search column omits tool loading.

| Case | Rules | Outcome | Restored rules cited | Search (s) |
| --- | --- | --- | --- | ---: |
| National 2015–16, grade 9 P2 | Reduced (59) | time limit (60s) | — | 60.10 |
| National 2015–16, grade 9 P2 | Reduced + `r53` | time limit (60s) | — | 60.09 |
| National 2015–16, grade 9 P2 | Reduced + `r63` | time limit (60s) | — | 60.09 |
| National 2015–16, grade 9 P2 | Reduced + `r53`, `r63` | time limit (60s) | — | 60.07 |
| National 2015–16, grade 9 P2 | Full (70) | time limit (60s) | — | 60.09 |
| Regional 2015–16, grade 11 P3 | Reduced (59) | saturated | — | 5.35 |
| Regional 2015–16, grade 11 P3 | Reduced + `r34` | proved | `r34` | 3.64 |
| Regional 2015–16, grade 11 P3 | Full (70) | proved | `r34` | 3.70 |
| School 1987–88, grade 7 item 88.17 | Reduced (59) | saturated | — | 12.24 |
| School 1987–88, grade 7 item 88.17 | Reduced + `r53` | proved | `r53` | 8.13 |
| School 1987–88, grade 7 item 88.17 | Reduced + `r61` | saturated | — | 12.12 |
| School 1987–88, grade 7 item 88.17 | Reduced + `r53`, `r61` | proved | `r53`, `r61` | 8.48 |
| School 1987–88, grade 7 item 88.17 | Full (70) | proved | `r53`, `r61` | 8.42 |

The regional deduction saturated with the 59-rule control. Adding the direct angle-angle similarity rule `r34` reproduced the original eight-step proof byte for byte. The 70-rule control printed the same proof. [Frozen statement and formalization](../../../problems/latvia/geometry_translated/regional/2015-16_66/grade11/p3.txt) · [Run with r34](records/restore-r34/latvia/regional/2015-16_66/grade11/p3.json)

The school deduction saturated with the 59-rule control and with `r61` alone. Adding only `r53` produced a six-step proof. The retained rules `r67` and `r78` derived reverse triangle congruence and then reverse similarity, and `r53` supplied the angle equality used by algebraic reasoning. Adding both `r53` and `r61` reproduced the original five-step proof, as did the 70-rule control. A direct geometric argument uses the two equidistances. Both B and D are equidistant from A and C, so BD is the perpendicular bisector of AC. The run outcomes describe the routes available to this solver under the selected conditions. [Statement](../../../problems/latvia/geometry/school/1987-88_38/grade07/p2.md) · [Run with r53 alone](records/restore-r53/latvia/school/1987-88_38/grade07/p2.json) · [Rule catalogue](../../../docs/rules.md)

All five national runs timed out in this experiment, including the 70-rule control. The original full run proved the goal, and an earlier run with the same revised source and software fingerprint proved it in 32.704 seconds elapsed. The effect of restoring selected rules remains unresolved for this case at the tested budget. [Earlier revised run](../paired-ar/revised-full-deduction.jsonl) · [Current full control](records/full-deduction/latvia/national/2015-16_66/grade09/p2.json)

## Reproduction

From the repository root, activate the Python environment matching the revised scan manifest. Each solve used diagram seed 0, Python hash seed 0, one logical CPU, a 60-second search limit after loading, a separate 120-second load limit and a 2,048 MiB memory limit. The published run used logical CPU 9. When reproducing measurements on a different host, use one available CPU ID and a fresh output directory. Completed records are kept if the command is interrupted. [Revised environment fingerprint](../completed/revised-inputs.json) · [Solver budgets](../../../pipeline/solve.py)

```bash
python -m bench.latvia.rule_addback --check
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
taskset -c 9 python -m bench.latvia.rule_addback /tmp/zpd-rule-addback
python -m bench.latvia.rule_addback /tmp/zpd-rule-addback --check
```

Each result includes the complete solver record and the formalization and rule-configuration hashes. The summary verifies these against the saved plan and includes a SHA-256 hash of each raw record. [Summary and record hashes](summary.json) · [Per-run records](records/)
