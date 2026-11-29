# Single-point constructions on the four residual Yuclid cases

The heuristic generated 497 circumcenter and 1,123 perpendicular-foot constructions on four frozen seed-zero drawings. Each candidate was supplied on its own, with the original goal and an eight-second post-load deduction budget. The preceding midpoint experiment had tested all 175 retained midpoint candidates on these four drawings. The corresponding midpoint, center and foot constructions total 1,795 tested candidates across both experiments. [Frozen protocol](protocol.md) · [Ordered lists](inputs.json) · [Record hashes and outcomes by family](summary.json)

**All 1,620 new candidate runs exhausted deduction.** Together with the earlier 175 midpoint trials, none of the 1,795 tested single constructions proved one of these four goals under this protocol. Each candidate had its own budget, and no trial timed out.

| Problem | Earlier midpoints | Circumcenters | Feet | Candidate runs | Winning centers or feet |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2007–08 school, grade 11, P3 | 21 | 31 | 58 | 110 | 0 |
| 2024 IMO selection, day 2, P1 | 28 | 53 | 129 | 210 | 0 |
| 2023 IMO selection, day 3, P3 | 55 | 143 | 376 | 574 | 0 |
| 1984–85 national, additional round, grades 8–9, pentagon | 71 | 270 | 560 | 901 | 0 |

All four fresh unaugmented controls exhausted deduction. The three families enumerate the candidates retained by the production geometric filters on each root drawing. A point that coincides across different families can have two distinct construction spellings. The controls are separate from the candidate-run counts. Published intersections supplied singly or in combination gave three proofs on these same four problems, and the fourth problem has an independent signed-area certificate. [Earlier midpoint study](../yuclid-midpoint-sweep/) · [Source-guided trials](../yuclid-source-intersections/) · [Pentagon certificate](../yuclid-source-intersections/pentagon/)

## Reproduce

Use the recorded native solver environment and a fresh output directory. The archive check reconstructs both candidate families and verifies the individual results and their hashes.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
taskset -c 11 nice -n 10 python -m bench.latvia.yuclid_remaining_families "$out"
python -m bench.latvia.yuclid_remaining_families "$out" --check
```
