# Round 5 geometry homework, second booklet

The four exercises in the second booklet map in order to score columns 5–8. Each is a fixed-goal geometry proof worth up to seven points. The organizer requires a compass-and-straightedge drawing with each submitted solution and awards zero when that submission condition is unmet. The paired score study therefore measures points earned under the homework rules. [Official second booklet, p. 1](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/NNV/NNV_2024-2025/NNV_5_md_2.pdf#page=1) · [Official round results](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/NNV/NNV_2024-2025/NNV_5_rezultati.pdf)

The transcriptions and source checks below were specified before drawing or solver measurements. They cover nondegenerate constructions. Strict segment-interior checks exclude boundary configurations that would identify separately named points. The protocol selects the first complete goal-blind drawing satisfying the source checks among seeds 0–255 and then evaluates its encoded goal on that seed. Before proof search, restoring the goal must preserve the selected coordinates. Proof search uses the existing full rules with algebraic reasoning, deduction alone, a 60-second search budget after loading and 2,048 MiB memory. [Formalizations and hypothesis checks](../../../../../bench/latvia/nnv_second.py) · [Frozen protocol](../protocol.json)

| Score column | Booklet item | Construction and target |
| --- | --- | --- |
| 5 | 1 | Draw a square and mark the diagonal intersection S. Place the two circle centers on perpendicular bisectors of AC and BD. Build P and the other circle intersection Q. The target is collinearity of S, P and Q. |
| 6 | 2 | Construct midpoints M of BC and N of AM. The first center is on the normal to AC at A and on the perpendicular bisector of AN. P is the other intersection with AB and must lie in the segment. The circle through B, P and M already contains M, so the target is perpendicularity of its radius at M to AM. |
| 7 | 3 | Choose two distinct points B and C on one circle and intersect their tangents at A. Choose K and L inside their respective tangent segments. Intersect KL with the circle at P and Q and construct S and T on BC using the stated parallels. The target is concyclicity of P, Q, S and T. |
| 8 | 4 | Construct midpoint F of BC. The circle through A tangent at F has its center at the intersection of the normal to BC at F and the perpendicular bisector of AF. Take M and N as its second intersections with the respective segments and build X at the intersection of CM and BN. The two circumcircles already share X. P is the other intersection, and the target is collinearity of A, F and P. |

For items 1 and 4, the native second-intersection constructor specifies that the returned point lies on both circles. It adds their required incidences to the initial construction. For item 2, the center of the final circumcircle is a construction helper fixed by the three source points. The target tests its radius direction. The guards check the hypotheses before target evaluation. [Translation notation](../../../../../docs/translation_guide.md) · [Draft guard tests](../../../../../tests/test_nnv_second.py)

The official booklet used for transcription has SHA-256 `8b2e870e59e675714825c1753449ac6680238adb364a232e73a892072f053ce5`.

## Recorded run

All four items built a source-valid diagram whose first goal-aware build matched the selected coordinates. Each primary full-rule run reached the 60-second search limit. The exploratory follow-up was specified after the primary results and used circle-rule deduction with algebraic reasoning and the same four root geometries. Both groups ran on logical CPU 8 with `nice -n 10` and one OpenMP and BLAS thread. The circle-rule runs exhausted deduction on two cases and reached the time limit on two. No proof, builder error or deduction engine error was recorded in either group. [Input and geometry fingerprints](inputs.json) · [Primary full-rule runs](results.json) · [Exploratory protocol](../secondary-protocol.json) · [Circle-rule runs](results-circles.json)

| Score column | Selected seed | Earlier draw rejection | Full-rule deduction | Circle-rule deduction |
| --- | ---: | --- | --- | --- |
| 5 | 0 | — | 60-second search limit | 60-second search limit |
| 6 | 1 | Seed 0 failed a source condition | 60-second search limit | Deduction exhausted after 6.025 s of search |
| 7 | 1 | Seed 0 did not build | 60-second search limit | 60-second search limit |
| 8 | 0 | — | 60-second search limit | Deduction exhausted after 43.425 s of search |
