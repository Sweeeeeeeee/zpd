# First homework formalizations

The four candidate lines are in `FORMALIZATIONS`. The preparation command selects a seed using only the source conditions and the geometry builder. Conditions on the choice and order of intersections are checked numerically rather than supplied to the symbolic prover. The selected drawing must also pass Newclid's goal-aware builder on its first attempt with the same seed. [Candidate lines and runner](../../../../../bench/latvia/nnv_scores.py) · [Official statement, p. 1](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/NNV/NNV_2024-2025/NNV_5_md_1.pdf#page=1)

| Item | Newclid construction |
|---|---|
| 1.1 | D is the A-angle-bisector intersection with side BC. E and F are the second intersections of AC and AB with the specified circles. Validate that E is strictly inside AC. The goal is segment congruence CE = BF. |
| 1.2 | Construct incenter I, intersect the line through I perpendicular to AI with line BC at M, and project I onto AM at D. The generic figure requires M to exist as a finite intersection. The goal is cyclicity of A, B, C and D. |
| 1.3 | Put the center O of ω on the line through M perpendicular to BC and the perpendicular bisector of AM. Use the second intersections with AB and AC for D and E. Check that both lie strictly on the named sides. Construct the two midpoints and name the center W of MXY. The conclusion M, O, W collinear expresses tangency for distinct circles sharing M. The drawing check enforces distinct centers. |
| 1.4 | Sample one intersection of the perpendicular bisector of BC with the circumcircle and construct the other. Choose a circle center along the perpendicular bisector of LM. Take its two distinct intersections with AK. Require K opposite A across BC and P strictly between A and Q. R is the second intersection of LQ with the circumcircle of KMQ. The goal is cyclicity of B, P, C and R. |

## Coincident-circle exception in item 1.3

The printed hypothesis does not explicitly exclude the two named circles coinciding. Take B = (−1, 0), C = (1, 0), M = (0, 0) and A = (0, *v*) with *v* = 1/√2. The circle ω has center O = (0, *v*/2) and passes through M and A. Its second intersection D with AB is (−*v*²/(1 + *v*²), *v*/(1 + *v*²)), strictly between A and B. E is the reflected point, strictly between A and C. The midpoint X of BE is (−1/(2(1 + *v*²)), *v*/(2(1 + *v*²))), and Y is its reflection. The circumcenter W of MXY is (0, 1/(4*v*)). For *v*² = 1/2, O = W, so the circles coincide. The generic tangency comparison therefore applies to the noncoincident case under the ordinary distinct-circle interpretation.

## Measured outcomes

The goal-blind seeds selected for items 1.1–1.4 were 0, 0, 0 and 2. For item 1.4 the builder rejected seeds 0 and 1. In all four cases the goal-aware first draw matched the selected geometry, including on the replay immediately before proof search. All four full-rule runs reached the 60-second limit. With circle rules and algebraic reasoning, deduction exhausted items 1.1–1.3 and reached the limit on item 1.4. Neither setting recorded a proof. [Frozen inputs](inputs.json) · [Full-rule runs](results.json) · [Circle-rule runs](results-circles.json)

The statement of item 1.1 also admits a short coordinate proof. Put A at the origin and take the horizontal axis along AD. Write AB = *b*, AC = *c*, AD = *d*, and let each side make angle θ with AD. The circle through A, D and B intersects the AC ray at signed distance 2*d* cos θ − *b*. To see this, write the circle through the origin as **x**·**x** = 2**o**·**x**, where **o** is the center. Intersection with AD gives 2*o*ₓ = *d*. Since the two side unit vectors sum to (2 cos θ, 0), the projections of 2**o** onto those rays sum to 2*d* cos θ. The A, D, C circle gives signed AF = 2*d* cos θ − *c* by the same argument. Thus *c* − AE = *b* − AF. Because E is inside AC, this common expression is positive and equals both CE and BF.

## Reproduce when computation is resumed

Run from the repository root in the project environment. Keep the official originals locally. Replace `CPU` with a single available logical CPU.

```sh
work=results/latvia-audit/official-scores/nnv-2025-round5
PYTHONHASHSEED=0 python -m bench.latvia.nnv_scores prepare /path/to/NNV_5_md_1.pdf "$work/homework1/inputs.json"
PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 taskset -c CPU python -m bench.latvia.nnv_scores solve "$work/homework1/inputs.json" "$work/homework1/results.json"
PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 taskset -c CPU python -m bench.latvia.nnv_scores solve --secondary-plan "$work/secondary-protocol.json" "$work/homework1/inputs.json" "$work/homework1/results-circles.json"
```

Preparation stores the selected input and source fingerprints before solving. It compares the complete named-coordinate fingerprint with DDARTool's normalized-text builder on its first goal-aware attempt, and repeats that check immediately before each proof run. It keeps one result after each completed case and resumes the same prepared inputs on the same CPU.
