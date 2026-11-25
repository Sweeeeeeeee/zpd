# Python DDAR replay of the midpoint intervention

National olympiad 1988–89, grade 8, problem 3. The replay uses the two exact problem lines from the native Yuclid midpoint trial. The augmented line supplies the midpoint of AC as `z = midpoint z a c`, and both lines ask for `coll x a c`. The contest specifies a convex quadrilateral. The archived construction also admits nonconvex drawings. The same geometry seed was used for both lines. [Organizer’s archived statement transcription](../../../problems/latvia/geometry/national/1988-89_39/grade08/p3.md) · [Native trial](../yuclid-saturation-control/README.md) · [Frozen Python plan and input hashes](plan.json)

| Solver | Frozen input | Midpoint of AC supplied |
| --- | --- | --- |
| Stock native Yuclid, 8 s search limit | Deduction saturated (2.226 s wall) | Proved at depth zero (2.072 s wall) |
| Reviewed Python DDAR, 60 s search limit | Time limit, no proof (62.430 s wall) | Time limit, no proof (64.044 s wall) |
| Original-source Python DDAR, 60 s search limit | Deduction saturated (36.405 s wall) | Deduction engine error (53.402 s wall) |

The midpoint yielded a proof in the predeclared stock native run. Together with the two given midpoints it forms a triangle whose altitudes meet at the sought point. Both reviewed Python runs reached their search limit without a proof. The original-source control reproduced the saturation status and exact rule-firing counts of the archived run. With the midpoint supplied it stopped on `TypeError: unhashable type: 'LineMerge'`. The native and Python runs use different engines and resource profiles. Each condition was run once at one seed. [Native proof](../yuclid-saturation-control/midpoint_ac.json) · [Reviewed Python control](revised/unaugmented.json) · [Reviewed Python midpoint](revised/midpoint_ac.json) · [Original-source control](original/unaugmented.json) · [Original-source midpoint](original/midpoint_ac.json) · [Verified record hashes](summary.json)

All four Python runs execute the frozen full-deduction profile with algebraic reasoning, seed 0, no proposer, depth 0, a 60-second search limit and 2,048 MiB memory limit. They run sequentially on logical CPU 9 at niceness 10. The runner verifies the selected archived solver source hashes, package and interpreter versions, profile hash, rules hash and input hashes. Wall times include loading. [Runner](../../../bench/latvia/python_midpoint_control.py) · [Reviewed solver manifest](../completed/revised-inputs.json) · [Original solver manifest](../completed/original-inputs.json)

## Reproduce

Use a disposable repository copy with this experiment's generated result directory absent. The runner preserves any matching result records already present. Activate the interpreter that matches the archived manifests, then give the runner each matching source checkout in turn.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
nice -n 10 taskset -c 9 python bench/latvia/python_midpoint_control.py revised /path/to/reviewed/checkout
nice -n 10 taskset -c 9 python bench/latvia/python_midpoint_control.py original /path/to/original/checkout
python bench/latvia/python_midpoint_control.py verify
```
