# Can an automatic proposer recover a proof after stock Yuclid saturates?

Among the 13 Latvian contest entries on which stock Yuclid had exhausted deduction, Geo-LM mid found a useful midpoint on two entries. The heuristic found a useful perpendicular foot on a third. Each added point gave a depth-zero transcript when supplied to the same engine. The three transcripts reproduced exactly. These entries come from a cohort selected for an earlier failure. [Study protocol](protocol.md) · [Inputs and configuration](inputs.json) · [All 39 outcomes and three replays](summary.json)

| Seed-zero policy on the same 13 entries | Transcripts | Other outcomes |
|---|---:|---|
| Deduction alone | 0 | 13 saturated |
| Heuristics | 1 | 12 ended at the one-level search limit |
| Geo-LM mid | 2 | 10 ended at the one-level search limit and one returned no usable proposals |

All three policies used the frozen problem text, stock Yuclid with algebraic reasoning, drawing seed 0, 60 seconds after loading and 2,048 MiB. The two searches each examined up to four offers in their original policy order. Each offer could contain several clauses. Earlier experiments had supplied constructions chosen from geometric solutions. Here the proposers saw only the problem through the usual solver interface. [Source cohort](../yuclid-followup/) · [Earlier supplied constructions](../yuclid-saturation-control/)

| Contest problem | Automatic construction | Calls to deduction including the root | Numbered proof steps |
|---|---|---:|---:|
| [National 2021–22, grade 11, problem 2](records/latvia/national/2021-22_72/grade11/p2/mid.json) | The model intersected line BO with the perpendicular bisector of BO, giving its midpoint G. | 3 | 69 |
| [Baltic Way selection 2021, problem 10](records/latvia/tst/2021_bw/p10/heuristics.json) | The heuristic dropped a perpendicular from A to the line MS of the diameter. | 3 | 154 |
| [Baltic Way selection 2022, problem 9](records/latvia/tst/2022_bw/p9/mid.json) | The model intersected line CQ with its perpendicular bisector, giving its midpoint E. | 2 | 100 |

## How the points relate to the problems

In the national problem, O denotes the common point of three perpendicular bisectors. The organizer's proof uses two pairs of equal sides and equal medians to show that triangles OAB and ODC are congruent. In the engine's transcript the new midpoint G fixes the half-length of BO and supports similarities involving the original side midpoints. The final ratio calculation gives AB = CD. An independent vector derivation covers both real branches of the encoded circle intersection. [Official problem 11.2 and solution, page 5](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2020-2030/VOL_72_uzd_atrisinajumi.pdf#page=5) · [Vector proof](../exact-coordinates/extra-proofs.md#national-202122-grade-11-problem-2)

In the 2021 selection problem the foot D supplies AD perpendicular to MS. The goal asks for AS perpendicular to AM. To see the distinction, take M as origin, the diameter as the horizontal axis, A = (u,v) and S = (s,0). Then D = (u,0), but tangency still requires us = u² + v². The official argument uses the reflection of A across the diameter and a harmonic quadruple. In the 2022 selection problem the target is collinearity of C, R and the midpoint of PQ. The learned construction bisects CQ instead. The earlier manually supplied parallelogram vertex also led to a transcript. These give two different sufficient constructions under the recorded settings. [Official 2021 problem 10 and solution, page 11](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/IMO/BW_2021_atlase_uzd_atr.pdf#page=11) · [Official 2022 problem 9, pages 9–10](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/IMO/BW_TST_2022_solutions.pdf#page=9) · [Parallelogram control](../yuclid-saturation-control/bw2022/)

## Rechecking the printed position conditions

The seed-zero national and 2022 selection transcripts draw ABCD with crossing sides. The 2021 selection drawing violates AX < AY. We therefore selected the first positive seed with the required positions in both the root drawing and the drawing with the winning point supplied. Selection used the geometry before running the new proof searches. The two quadrilaterals had to be strictly convex in the printed order. For the diameter problem we checked the inequality, the two open segments and the two specified minor arcs. The standard solver builder retains its numerical goal checks. [Selection protocol](source-drawings/protocol.md)

| Source-compatible drawing | Seed | Deduction alone | Automatic search and deduction with its point supplied |
|---|---:|---|---|
| [National 2021–22](source-drawings/latvia/national/2021-22_72/grade11/p2.json) | 1 | Saturated | Both returned the same transcript using the midpoint of BO |
| [Baltic Way 2021](source-drawings/latvia/tst/2021_bw/p10.json) | 8 | Saturated | Both returned the same transcript using the foot from A |
| [Baltic Way 2022](source-drawings/latvia/tst/2022_bw/p9.json) | 3 | Saturated | Both returned the same transcript using the midpoint of CQ |

These nine runs demonstrate recovery on one source-compatible drawing per problem. The transcripts contain numerical orientation premises. Replaying them checks reproducibility of the solver output. The published geometric arguments address the corresponding contest theorems.

## Reproduce

From the project root, activate the solver environment and put its Yuclid executable on PATH. Use the pinned software, model and solver hashes in the input manifest. Set the same one-thread environment and use CPU 11. Choose a fresh output location when repeating a run. The first check verifies the record identities, input texts, outcomes, replay hashes and transcript comparisons. The second check reconstructs the seed screens and compares the stored proof coordinates with the selected drawings.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
taskset -c 11 nice -n 10 python -m bench.latvia.yuclid_proposers "$out"
python -m bench.latvia.yuclid_proposers "$out" --check
taskset -c 11 nice -n 10 python -m bench.latvia.yuclid_source_drawings "$out/source-drawings" --source "$out"
python -m bench.latvia.yuclid_source_drawings "$out/source-drawings" --source "$out" --check
```

## What limited the remaining searches?

We repeated both policies at depths one and two on the ten cases where neither policy had returned a transcript. We allowed 21 calls at either depth, four branches per state and 60 seconds per search. None of the 40 searches timed out or produced a transcript. Heuristics reached the respective depth limit on every case. The model reached the depth limit on 9/10 at depth one and 8/10 at depth two. The remaining runs stopped with no usable proposals at a frontier. [Matched protocol](depth-two/protocol.md) · [40 measurements](depth-two/summary.json)

In the 1988–89 national problem, earlier work had shown that the midpoint of AC was sufficient. With all three construction families, the four searched offers were circumcenters. The literal AC midpoint ranked 33rd among 109 distinct heuristic offers. Restricting the same heuristic to midpoints put it first among 19, and the first child yielded a proof. Supplying this returned midpoint reproduced the transcript exactly. The recorded quadrilateral was strictly convex. This selected success identifies a candidate ordering that excluded a sufficient construction. [Ordered offers and matched solver returns](midpoint-priority.json) · [Selection rationale](midpoint-priority.md) · [Earlier supplied construction and mathematical proof](../yuclid-saturation-control/)

On the other twelve cases we then tested each candidate family separately with the same four-branch limit. The mixed heuristic and feet alone solved the 2021 Baltic Way problem. Midpoints alone solved none. Circumcenters alone solved a different entry, national 1992–93 additional round, grade 11, problem 1. The useful point was the circumcenter of ABI, with I the original triangle's incenter. Each winning search reproduced its transcript when its point was supplied directly. Running all three families separately gives each family its own 60-second budget. [48 family comparisons and three replays](families/summary.json) · [Protocol](family-protocol.md)

The seed-zero triangle for the 1992–93 winner has AB shorter than BC, while the source imposes AC > AB > BC. Seed 6 was the first positive seed with an acute triangle, the stated ordering and both side points strictly interior in both candidate inputs. On this drawing deduction alone saturated and the mixed heuristic exhausted depth one. Circumcenters alone found the same point, and its supplied-point replay returned an identical transcript. A separate geometric derivation relates the new circumcircle's radius in the problem statement to Euler's circumcenter–incenter identity. [Four source-position runs](families/source-position.json) · [Original goal and exact derivation](../exact-coordinates/extra-proofs.md#national-199293-additional-round-grade-11-problem-1)

To repeat these follow-ups, keep the environment settings used above and run from the project root. The archive checks compare record hashes; resumable new measurements also bind each row to the effective configuration, budget and primary input manifest.

```sh
taskset -c 11 nice -n 10 python -m bench.latvia.yuclid_depth_pairs "$out/depth-two" --source "$out"
python -m bench.latvia.yuclid_depth_pairs "$out/depth-two" --source "$out" --check
taskset -c 11 nice -n 10 python -m bench.latvia.midpoint_priority "$out/midpoint-priority.json" --source "$out"
taskset -c 11 nice -n 10 python -m bench.latvia.yuclid_family_search "$out/families" --source "$out"
python -m bench.latvia.yuclid_family_search "$out/families" --source "$out" --check
taskset -c 11 nice -n 10 python -m bench.latvia.yuclid_family_search "$out/families" --source "$out" --repeat-ordered-triangle
```

A subsequent [exhaustive single-midpoint study](../yuclid-midpoint-sweep/) measured all 603 filtered candidates, found 16 winning constructions on seven entries, and repeated each on a source-compatible drawing.
