# Matched parallelogram intervention on Baltic Way 2022 problem 9

This separately predeclared trial used the frozen Baltic Way selection problem 9. It added only `e = parallelogram e p c q` to the treatment input and kept the original goal `coll c r k`. Both conditions used stock native Yuclid with algebraic reasoning, geometry and Python hash seeds 0, one thread on CPU 11, a 15-second load limit, an eight-second search limit after loading, and a 2,048 MiB host memory limit. The plan fingerprints the installed JGEX definition, the geometric argument, the source statement and both inputs. [Predeclared plan](plan.json) · [Earlier saturation](../../yuclid-followup/records/latvia/tst/2022_bw/p9.json) · [Frozen formalization](../../../../problems/latvia/geometry_translated/tst/2022_bw/p9.txt)

| Condition | Outcome | Wall time (s) | Search time (s) |
| --- | --- | ---: | ---: |
| Frozen input | Deduction saturated | 2.223 | 0.443 |
| Parallelogram vertex E supplied | Proved at depth zero | 2.577 | 0.712 |

The 52-step treatment transcript cites the supplied facts EP ∥ CQ and EQ ∥ PC. It derives C, E, K collinear at step 009 and C, E, R collinear at step 048. These facts lead to the original goal at step 051. Both observations are single executions, including their respective tool load times. [Unaugmented record](unaugmented.json) · [Treatment record and transcript](parallelogram_pcq.json) · [Summary and hashes](summary.json)

## Why this point works

The Newclid syntax `x = parallelogram x a b c` takes A, B, C in vertex order. Its sketches intersect the line through A parallel to BC and the line through C parallel to AB. For the ordered arguments P, C, Q, the resulting E satisfies E − P = Q − C and E − Q = P − C, so its vector is P + Q − C and CPEQ is a parallelogram. The constructor uses only P, C and Q. R and K appear in the frozen problem, and their required collinearity with C remains to be proved. [JGEX convention](../../../../docs/translation_guide.md) · [Case-specific proof notes](../../exact-coordinates/tst-notes.md#2022-baltic-way-selection-problem-9)

Use directed angles between lines modulo 180 degrees. Since EP ∥ CQ and EQ ∥ CP, the angle from EP to EQ equals the angle from CB to CD. That equals the angle from AB to AD by the inscribed-angle theorem for the original circle. The angle from AB to AD is the angle from AP to AQ. This puts E on the circle through A, P and Q. When E and R are distinct, the angle from RE to RA equals the angle from QE to QA on this circle. By the parallelism and the original circle, that equals the angle from DC to DA and hence the angle from RC to RA. Thus RE and RC coincide. The case E = R gives the same collinearity directly. Since C + E = P + Q, K is the midpoint of CE as well as of PQ and lies on CR. The official second solution introduces E using line CR. This experiment constructs E first from the parallelogram instead. [Official statement and solution, pp. 9–10](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/IMO/BW_TST_2022_solutions.pdf#page=9)

The argument uses finite P and Q, the nondegenerate circles with a second intersection R, and R ≠ C so that line CR is defined. Distinct source points on the original circle give distinct lines CP and CQ. The frozen input does not impose source convexity. The supplied point proved useful for this input and these settings. The trial measured neither automatic discovery of the construction nor broader coverage. [Branch and distinctness details](../../exact-coordinates/tst-notes.md#2022-baltic-way-selection-problem-9)

## Reproduce

Activate the original solver environment and make its Yuclid executable available on `PATH`. Choose a new output directory. The fingerprint checks require the original JGEX definition, software, binary and CPU allocation.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
out=$(mktemp -d)
plan=results/latvia-domains/yuclid-saturation-control/bw2022/plan.json
taskset -c 11 nice -n 10 python -m bench.latvia.yuclid_saturation_control "$out" --plan "$plan"
python -m bench.latvia.yuclid_saturation_control "$out" --plan "$plan" --check
```
