# Which single midpoints can recover a proof?

A midpoint sufficed on **7 of 13** Latvian problems where stock Yuclid deduction had exhausted its rules. Of the 603 different literal midpoint constructions tested, 16 returned a proof and 587 exhausted deduction. All 13 fresh controls exhausted deduction. All 16 successful inputs returned the same complete transcript when repeated. Each input had its own 8-second post-load budget. No case reached its time limit. [Protocol](protocol.md) · [Recorded candidate lists](inputs.json) · [Summary with record hashes](summary.json)

For each seed-zero problem, the heuristic considered every unordered pair of existing named points. Its existing position filter removed candidates that coincided with a named point or an already retained midpoint. Of 644 pairs, 603 survived. Ranks are one-based within the filtered midpoint-only list. Each row links to the root, every candidate and all positive replays. The last column links results from the other studies on the same input.

| Contest entry | Pairs | Tested | Successful segment midpoints and ranks | Other recorded interventions |
| --- | ---: | ---: | --- | --- |
| [National 1984–85, extra, gr. 8–9, p4](records/latvia/national/1984-85_35/extra/grade08-09/p4/) | 78 | 71 | — | [Signed-area certificate](../yuclid-source-intersections/pentagon/) outside the native solver |
| [National 1988–89, gr. 8, p3](records/latvia/national/1988-89_39/grade08/p3/) | 21 | 19 | AC (1) | The restricted heuristic offered AC first |
| [National 1992–93, extra, gr. 11, p1](records/latvia/national/1992-93_43/extra/grade11/p1/) | 28 | 28 | — | [Circumcenter of ABI](../yuclid-proposers/families/source-position.json) |
| [National 2021–22, gr. 11, p2](records/latvia/national/2021-22_72/grade11/p2/) | 36 | 32 | AO (8), BO (13) | Geo-LM constructed the BO midpoint |
| [National 2022–23, gr. 11, p3](records/latvia/national/2022-23_73/grade11/p3/) | 21 | 20 | AB (7), AC (8), BD (11), CD (13) | — |
| [Open 2008–09, gr. 11, p4](records/latvia/open/2008-09_36/grade11/p4/) | 120 | 105 | — | [Three source midpoints together](../yuclid-saturation-control/open2009/) |
| [School 2007–08, gr. 11, p3](records/latvia/school/2007-08_58/grade11/p3/) | 21 | 21 | — | [CE intersected with AD](../yuclid-source-intersections/) |
| [Baltic Way selection 2021, p10](records/latvia/tst/2021_bw/p10/) | 45 | 42 | PQ (34) | Heuristic foot from A to MS |
| [Baltic Way selection 2022, p9](records/latvia/tst/2022_bw/p9/) | 45 | 44 | CP (12), CQ (13), PR (22), QR (23) | Geo-LM constructed the CQ midpoint; a [supplied parallelogram vertex](../yuclid-saturation-control/bw2022/) also worked |
| [Baltic Way selection 2023, p12](records/latvia/tst/2023_bw/p12/) | 55 | 50 | BW (41), CW (45) | — |
| [IMO selection 2023, day 3, p3](records/latvia/tst/2023_imo/day3/p3/) | 55 | 55 | — | [Two source-selected points together](../yuclid-source-intersections/) |
| [IMO selection 2024, day 2, p1](records/latvia/tst/2024_imo/day2/p1/) | 28 | 28 | — | [KF or LE intersected with BC](../yuclid-source-intersections/) |
| [Baltic Way selection 2025, day 2, p11](records/latvia/tst/2025_bw/day2/p11/) | 91 | 88 | OP (74), OQ (75) | — |


## What the ranks explain

Only the 1988–89 national problem had a winning midpoint in the first four midpoint-only offers. The first winning ranks on the other six were 7, 8, 12, 34, 41 and 74. The earlier learned policy found the midpoints of BO and CQ in its first two suggestions by using lines and perpendicular bisectors. Their literal midpoint clauses both won at rank 13 in this enumeration. A point's encoding and its position in a model's output differ from its position in the heuristic list. This exhaustive diagnostic spent a separate budget on every candidate. The earlier four-branch solver had one 60-second search budget per problem. [Automatic model and heuristic searches](../yuclid-proposers/)

Three additional cases had escaped the earlier four-branch searches even after changing the geometric family. In the 2022–23 trapezoid problem, four single midpoints worked. The official solution first takes the midpoint of BC and then adds a line intersection. BC alone was ranked first and saturated here. The 2023 Baltic Way problem has two congruence goals encoding tangency. Both appear as proved in the BW and CW midpoint transcripts. W is the reflection of B across the given tangent. In the 2025 Baltic Way case, O is the circumcenter and P and Q are intersections of the three given tangents. The midpoints of OP and OQ both gave the perpendicularity conclusion. The source's isosceles configuration makes HI undefined. The earlier exact calculation assumes distinct H and I. [Official trapezoid solution, p. 7](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/VOL/2020-2030/VOL_73_uzd_atr_2023.pdf#page=7) · [2023 frozen goals and geometric derivation](../exact-coordinates/tst-notes.md#2023-baltic-way-selection-problem-12) · [2025 source and nondegeneracy analysis](../exact-coordinates/tst-2025-bw.md)

None of the 105 individual midpoints in the 2008–09 open problem recovered a proof. Earlier measurements on the same input recovered one with all three source-suggested midpoints, and saturated on each of their seven proper subsets. In the 1992–93 national problem all 28 individual midpoints saturated, while a circumcenter-only heuristic recovered a proof. Across these separate studies, a sufficient construction is recorded for nine of the 13 original saturations. Four had no transcript at that stage. A [subsequent test of the published intersections](../yuclid-source-intersections/) recovered three of those four. These are observed results for this engine, formalization and search budget. [Three-midpoint study](../yuclid-saturation-control/open2009/) · [Circumcenter and source-drawing confirmation](../yuclid-proposers/families/source-position.json)

## Retest on source-compatible drawings

For each of the seven winning problems, we selected the first positive seed that satisfied the printed position conditions on the root and every winning augmented input. In the order of the seven positive rows above, the seeds were 6, 1, 1, 8, 3, 1 and 1. Each new unaugmented control saturated. Each of the 16 supplied points recovered a proof and reproduced the same transcript in its paired replay on that seed. All printed coordinates agreed with the screened drawing to the precision retained in the transcript. These 39 measurements test one further source-compatible drawing per selected problem. The two different drawings of a theorem may legitimately produce different proof steps. [Selection criteria](positions.md) · [2025 nondegeneracy checks](positions-2025.md) · [Results on all seven drawings](positions/summary.json)

## Reproduce

Use the solver, input and model versions in the [primary study](../yuclid-proposers/inputs.json), with the Yuclid executable on PATH. The check recomputes the candidate lists, verifies record hashes and checks that each positive transcript marks every requested goal as proved. Repeating a search uses the same source revisions and CPU allocation. Use a fresh output path to keep a replication separate from the archived measurements.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
taskset -c 11 nice -n 10 python -m bench.latvia.yuclid_midpoint_sweep "$out"
python -m bench.latvia.yuclid_midpoint_sweep "$out" --check
taskset -c 11 nice -n 10 python -m bench.latvia.yuclid_midpoint_positions "$out/positions" --sweep "$out"
python -m bench.latvia.yuclid_midpoint_positions "$out/positions" --sweep "$out" --check
```
