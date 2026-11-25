# Additional cohort from the 2025 Latvian IMO team selection

The organizer published 31 coded result rows. Twelve contain all twelve item marks across all three days. Among those same twelve participants, the mean was **4/12 = 0.33 points out of 7** for day 1 P4 and **14/12 = 1.17 out of 7** for day 3 P3. The second item received more points from two participants and the same points from ten. This comparison describes participants with complete three-day score records. The organizer's result sheet contains fewer score columns for the other 19 participants. [All-round scores, p. 1](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Dazadi/IMO_atlase_2025_rezultati_publicet.pdf) · [Aggregate data](scores.json)

The search of the available 2015–16 and 2024–25 ordinary olympiad sources found zero contest–grade score tables with two comparable planar point-geometry proof items. We used the 2025 team selection as a separate availability-selected extension. We screened all twelve statements before the solver runs and retained the two that ask for fixed geometric assertions. Day 2 P1 asks for a fixed point as a parameter varies and an exceptional parameter value. [Ordinary source screen](ordinary-source-screen.md) · [Item selection and solver settings](design.json) · [Official tasks, solutions and grading criteria](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/IMO/IMO_TST_2025_solutions__1_.pdf)

| Official item | Matched mean points / 7 | Goal-blind drawing audit | Full-rule deduction |
|---|---:|---|---|
| Day 1 P4, concurrency in a pentagon | 0.33 | 30 of 256 drawings satisfied the source conditions with the organizer solution’s directed-angle choices. All 30 satisfied the goal. | 60-second limit on the directed-angle interpretation |
| Day 3 P3, intersection on a circumcircle | 1.17 | 3 of 256 drawings satisfied every checked source condition. All three satisfied the goal. | 60-second limit |

The numerical checks sampled seed numbers 0 through 255 before introducing goals. For day 1, the sampler built 200 drawings, most with a nonconvex pentagon or another source-condition violation. For day 3, it built 252, of which 249 violated the checked order, distance, acute-angle or side conditions. The preflight selects the first source-valid seed before evaluating the goal and records every numerical goal failure. A goal failure keeps the case out of deduction and preserves the drawing audit. Day 1 ran on one logical CPU at seed 7. The day 3 continuation ran on another at seed 137. Both used the frozen revised full-deduction configuration with only their drawing seeds changed. Deduction’s default figure builder reproduced the saved goal-blind coordinates exactly for day 3 before its run and for day 1 in a post hoc check. [Archived measurements and coordinates](measurements.json)

## Angle choices on day 1

The printed statement places P and Q on the line EC and gives equal angles around D. The ordinary unsigned reading allows choices with a different outcome from the organizer's proof. The following exact counterexample uses a convex pentagon and a circle with center O and radius 1 through C, M and E. The radius OM is perpendicular to AB. The circles through A, M, E and B, M, C both contain D. [Day 1 P4 statement and solution, pp. 6–7](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/IMO/IMO_TST_2025_solutions__1_.pdf#page=6)

| Point | Coordinates | Point | Coordinates |
|---|---|---|---|
| A | \((-1/4,0)\) | B | \((1/4,0)\) |
| C | \((3/5,1/5)\) | D | \((0,5/4)\) |
| E | \((-3/5,1/5)\) | M | \((0,0)\) |
| O | \((0,1)\) | K | \((-15/64,5/64)\) |
| L | \((15/64,5/64)\) | P | \((1743/1280,1/5)\) |
| Q | \((-21/160,1/5)\) | \(KP\cap LQ\) | \((875/5952,1915/17856)\) |

The dot products of the angle rays are positive, and each pair gives cosine \(12/13\). The line MD is vertical through \(x=0\). Since the two other lines meet at a point with nonzero abscissa, all three lines fail to concur. The experimental day 1 encoding supplies the directed-angle choices used by the published solution. It therefore measures a specified interpretation of the question. The matched participants scored higher on day 3 on average, while both tested constructions reached the same search limit. [Exact verification](../../../../bench/latvia/score_selection.py) · [Day 3 task, p. 18](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/IMO/IMO_TST_2025_solutions__1_.pdf#page=18)

## Reproduce

Download the organizer's score PDF and pass it to the score extractor. Only aggregate results are printed. The check uses the published item columns and verifies every complete row against its three subtotals and the overall total.

```sh
python -m bench.latvia.score_selection --scores-pdf /path/to/official-selection-scores.pdf
```

With the project environment active, choose an available logical CPU and a fresh output path for a repeat of the solver experiment. Rerunning with an existing compatible output file resumes only missing cases.

```sh
taskset -c 5 env PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  python -m bench.latvia.score_selection --run /tmp/zpd-selection-2025.json
```
