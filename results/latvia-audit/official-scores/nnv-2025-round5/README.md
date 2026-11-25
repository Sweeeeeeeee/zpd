# NNV 2024–25 round 5

This exploratory comparison covers all eight geometry problems in the two homework booklets of the University of Latvia's Neklātienes nodarbības vidusskolēniem Round 5. The official archive labels the topic *Punkta pakāpe* (power of a point) and supplies accompanying theory. Each booklet orders its four problems by increasing difficulty. Each problem earns 0–7 points with partial credit. The statement page requires a compass-and-straightedge drawing alongside each solution and gives zero for failure to meet that requirement. The organizer allows students to participate selectively and send solutions to only some problems. These are scores on take-home training assignments completed by a self-selected group. [Archive and theory](https://www.nms.lu.lv/arhivs-un-materali/materiali/nnv-materiali/) · [Program rules](https://www.nms.lu.lv/konkursi/neklatienes-nodarbibas-vidusskoleniem/nolikums/) · [First booklet](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/NNV/NNV_2024-2025/NNV_5_md_1.pdf#page=1) · [Second booklet](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/NNV/NNV_2024-2025/NNV_5_md_2.pdf#page=1)

## Selection and planned comparison

The [selection and run protocol](protocol.json) lists every printed task before any proof run. Tasks 1–4 on the score sheet match the first booklet. Score columns 5–8 match problems 1–4 in the second booklet. Every item uses the same 15 published rows, including printed zeros, so the maximum per item is 105. Derived score files are aggregate only.

A formalization uses the official assumptions and the declared point order and branch. Center points can name circles that already occur in a statement. For each runnable candidate, the first nondegenerate geometry between seeds 0 and 255 that satisfies the declared source conditions is selected without goals. Once selected, the ordinary Newclid builder must accept the same first drawing with goals restored. Any failure at this step is recorded without replacing the seed. A candidate that cannot faithfully represent its scope stays in the accounting as an unrun item with a reason. No case is picked or removed using its mark or anticipated solver outcome.

The primary runs used the Python implementation with the full 70-rule deduction-only configuration and algebraic reasoning enabled. Only the preselected geometry seed varied by problem. Each run used one logical CPU, 60 seconds of search and 2,048 MiB. The two booklets used separate logical cores, 10 and 8 respectively.

## Published marks and solver outcomes

The official score table has eight task columns and 15 rows. Automated extraction validated the printed total for every row and reproduced all eight item sums. All eight drawings passed the source conditions and preserved their exact named coordinates when the goals were restored, including the check immediately before search. Every full-domain search reached the 60-second limit, with no proof, builder failure or engine error. Neither booklet contains a pair with different primary outcomes. The primary result does not discriminate between items with different mean marks under this protocol. [Checked aggregate marks](scores.json) · [Verified primary comparison](comparison.json)

| Score column | Booklet item | Points / 105 | Mean / 7 | Full rules with AR | Circle rules with AR |
|---:|---|---:|---:|---|---|
| 1 | 1.1 | 92 / 105 | 6.13 | 60 s limit | Deduction exhausted |
| 2 | 1.2 | 77 / 105 | 5.13 | 60 s limit | Deduction exhausted |
| 3 | 1.3 | 70 / 105 | 4.67 | 60 s limit | Deduction exhausted |
| 4 | 1.4 | 32 / 105 | 2.13 | 60 s limit | 60 s limit |
| 5 | 2.1 | 84 / 105 | 5.60 | 60 s limit | 60 s limit |
| 6 | 2.2 | 56 / 105 | 3.73 | 60 s limit | Deduction exhausted |
| 7 | 2.3 | 38 / 105 | 2.53 | 60 s limit | 60 s limit |
| 8 | 2.4 | 25 / 105 | 1.67 | 60 s limit | Deduction exhausted |

[Official score table, p. 1](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/NNV/NNV_2024-2025/NNV_5_rezultati.pdf#page=1)

The selected items cover one exercise topic in one group. Marks measure attempted task solutions, partial results and the required diagram. Printed zeros cannot distinguish unattempted work, unsuccessful work or missing diagrams. Proof coverage here measures one fixed search procedure on the selected valid geometry of each exercise.

## Supplementary circle-rule comparison

The circle-domain follow-up was specified after the eight primary timeouts and before any circle-domain result. It covers all eight fixed inputs with the existing 29 circle-domain rules, algebraic reasoning enabled, the same seeds, the same CPU for each booklet, and the same 60-second and 2,048 MiB limits. [Fixed supplementary protocol](secondary-protocol.json)

Circle deduction exhausted on five tasks and reached the time limit on three. It produced no proof, builder failure or engine error. This separates two ways the search ended while preserving the same proof coverage as the full rules. Neither setting produced a matched pair in which exactly one task was proved. [Paired comparison](comparison-circles.json)

## Reproduction status

The score parser verifies the eight numbered task labels and all 15 row totals before writing aggregate mark distributions and the official PDF fingerprint. Repeated extraction and both comparisons matched the preserved JSON byte for byte. The first homework includes an exact coincident-circle exception to the literal wording of problem 3. [First homework methods and outcomes](homework1/) · [Second homework methods and outcomes](homework2/)

With the official results PDF saved locally, use the following command to reproduce the aggregate score file.

```sh
nnv_output=results/latvia-audit/official-scores/nnv-2025-round5
python -m bench.latvia.nnv_scores scores /path/to/NNV_5_rezultati.pdf "$nnv_output/scores.json"
python -m bench.latvia.nnv_scores compare "$nnv_output" "$nnv_output/comparison.json"
python -m bench.latvia.nnv_scores compare-secondary "$nnv_output" "$nnv_output/comparison-circles.json"
```
