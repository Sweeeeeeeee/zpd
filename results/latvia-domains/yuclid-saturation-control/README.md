# Matched midpoint intervention on one Yuclid saturation

The predeclared trial selected national 1988–89 grade 8 problem 3 from the 13 cases where stock Yuclid saturated. The two runs used geometry seed 0, Python hash seed 0, the same native Yuclid executable with stock rules and algebraic reasoning, one logical CPU, and an 8-second search budget after loading. The second run appended only `z = midpoint z a c` to the frozen setup. Both runs used the goal `coll x a c` and deduction with no proposer. [Predeclared plan and input hashes](plan.json) · [Original problem](../../../problems/latvia/geometry/national/1988-89_39/grade08/p3.md) · [Frozen construction](../../../problems/latvia/geometry_translated/national/1988-89_39/grade08/p3.txt) · [Earlier saturation](../yuclid-followup/records/latvia/national/1988-89_39/grade08/p3.json)

| Condition | Outcome | Wall time (s) | Search time (s) |
| --- | --- | ---: | ---: |
| Frozen input | Deduction saturated | 2.226 | 0.333 |
| Midpoint of AC supplied | Proved at depth zero | 2.072 | 0.426 |

Both outcomes are single recorded executions at a 2,048 MiB memory limit and a 15-second load limit. The midpoint appears in the successful transcript as assumption C2. In step 023 the orthocenter rule derives MN ⟂ XZ. The engine then uses the given AC ⟂ BD and the directions of MN and BD to finish the collinearity proof. [Unaugmented record](unaugmented.json) · [Midpoint record and proof](midpoint_ac.json) · [Summary and record hashes](summary.json)

Let M and N be the given midpoints of AB and AD, and let Z be the supplied midpoint of AC. The midsegment theorem yields MZ ∥ BC, NZ ∥ CD, and MN ∥ BD. The given perpendiculars through M and N therefore meet at the orthocenter X of triangle MNZ. The altitude through Z is perpendicular to MN. Since AC is also perpendicular to MN and contains Z, it contains X.

The contest specifies a convex quadrilateral. Both runs keep the frozen construction, which also permits nonconvex drawings. The recorded contrast shows that supplying this point helped on the one case selected before the matched runs, under the fixed profile. Discovering the point automatically, finding other proof routes, and performance on the other saturated cases remain separate questions. [The 13 original stock-Yuclid saturations](../yuclid-followup/README.md#the-13-saturated-cases)

## Reproduce

Activate the original solver environment, put its Yuclid executable on `PATH`, and use the original CPU allocation. The runner checks the binary, software, source hashes and input hashes before calling the solver.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
out=$(mktemp -d)
taskset -c 11 nice -n 10 python -m bench.latvia.yuclid_saturation_control "$out"
python -m bench.latvia.yuclid_saturation_control "$out" --check
```
