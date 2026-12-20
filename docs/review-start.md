# ZPD review guide

The updated research article covers the main experiments and their limitations. [English article](../zpd_darbs/darbs/zpd-en.pdf) · [Latvian article](../zpd_darbs/darbs/zpd-lv.pdf)

The [Latvian school manuscript](../zpd_darbs/darbs/zpd-review.pdf) has 16 main pages and one appendix page, with embedded Times New Roman on the title and abstract pages. The submission build uses a local title configuration and checks the embedded fonts. [Build instructions](../zpd_darbs/README.md#build) · [VIAA guidance](../zpd_darbs/vadlinijas/vadlinijas_zpd_2026_2027.pdf)

The December 19–20 follow-up includes matched Windows training runs, three-seed decoding experiments, and separate scanner verification results. The continuation experiment improved exact matching from 1.14% to 8.22% on 73 figures missed by every reference checkpoint. The paired solver tests recorded zero new verified proofs. [Follow-up report](../results/difficulty/dec19/) · [Difficulty analysis](../results/difficulty/dec19/fleet-routing-cross-seed.json)

## What is ready for review

| Area | Evidence and limits |
|---|---|
| Scanner | The deployed service reported ready on 17 December 2026. A short example returned a transcript and a more complex reviewed problem returned a bounded timeout. A six-step Latvian school proof remains a verified demonstration case. [Public scanner](https://zpd.aniwe.me/#atlase) · [Verified example](../results/difficulty/dec14/scanner-positive-control.json) |
| Scanner validation | The paired holdout covered 16 of 20 Latvian groups and eight of ten USAMO groups. With the revised checker, both policies verified three Latvian groups and zero USAMO groups. An end-to-end JGEXDiv rerun verified the same 27 of 83 accepted encodings with both policies. A later fixed-transcript check verified 29 of 37 saved deduction transcripts. [Cohort and outcomes](../results/scanner-evaluation/dec17-reviewed/) · [JGEXDiv follow-up](../results/difficulty/dec19/#independent-proof-verification) |
| Auxiliary-construction difficulty | All 63 Windows evaluations missed 49 of 1,479 one-point references and 132 of 504 multi-point references. Training-set lookup improved normalized multi-point matching from 30.02% to 44.75% across the 63 checkpoints. None of the 14 translatable recovered cases yielded a verified proof in the solver comparison. [Difficulty evidence](../results/difficulty/dec17-evening/) |
| Human difficulty | Problem position agreed with official score order in all 18 scored comparisons and six later within-day IMO comparisons. The scanner had insufficient verified coverage to rank the 18 scored geometry pairs. Across the 2020–2026 IMO editions, the last item had the weakest median association with other-day performance. [2026 score audit](../results/difficulty/dec15/imo-order-2026.json) · [Other-day correlation chart](../zpd_darbs/darbs/english-figures/imo-other-day-correlation.pdf) |

## Conference preparation

Lead with the verified hexagon, show the one-point versus multi-point result, and explain why the scanner left a scored pair unranked. This connects the three measured outcomes in the paper. [Hexagon drawing](../zpd_darbs/darbs/english-figures/convex-hexagon-demo.pdf) · [Construction difficulty chart](../zpd_darbs/darbs/english-figures/construction-difficulty.pdf)

In problem 9.3 of the 2022 Latvian Open, a convex hexagon has opposite sides parallel and `AB = DE`. When walking around its boundary, the directed edges `AB` and `DE` cancel. The remaining four edge vectors sum to zero. The sum of `BC` and `EF` lies along `BC`, while the sum of `CD` and `FA` lies along `CD`. Those directions are distinct, so each sum vanishes. This proves both required length equalities. [Official problem](https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/Olimpiades/AMO/2020-2030/_2022_AMO_uzdevumi.pdf#page=5)

The scanner used the parallel directions and equal diagonals `AE` and `BD` to relate triangles `AEF` and `DBC`. It verified both goals from the same convex drawing, using only the six given points. This is a development example. [Checked proof records](../results/difficulty/dec17-evening/convex-hexagon-demo.json)

The preliminary deck has ten main slides and eleven backup slides. Slide 9 can carry the stronger one-point versus multi-point figure. Slide 10 can state that the score comparison was carried out and the scanner abstained on all 18 pairs. Slides 8 and 19 can remain backup for questions about training and compute. [Preliminary deck](../zpd_darbs/prezentacija/prezentacija.pptx) · [Score comparison in the English source](../zpd_darbs/darbs/zpd-en.tex)

Prepare to answer three questions in your own words.

- What is verified when the scanner shows proof steps, and what remains uncertain when it reports a transcript or a timeout?
- Why does an exact auxiliary-construction match on a held-out figure measure a different outcome from a verified olympiad proof?
- What can the published scores establish about the selected contestants, and why is position a useful baseline?

Review the conclusions and AI-use disclosure before using either manuscript for assessment. The Latvian paper, the English article and the presentation should use the same headline claims and identify the same limits. [VIAA guidance on authorship and assessment](../zpd_darbs/vadlinijas/vadlinijas_zpd_2026_2027.pdf)
