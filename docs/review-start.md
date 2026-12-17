# ZPD review guide

The [English paper](../zpd_darbs/darbs/zpd-en.pdf) contains the latest experiments. The [Latvian reading copy](../zpd_darbs/darbs/zpd-review.pdf) is the school manuscript and has 16 main pages and one appendix page in TeX Gyre Termes. The private submission build requires the school's title details and licensed Times New Roman. [Build instructions](../zpd_darbs/README.md#build) · [VIAA guidance](../zpd_darbs/vadlinijas/vadlinijas_zpd_2026_2027.pdf)

## What is ready for review

| Area | Evidence and limits |
|---|---|
| Scanner | The deployed service reported ready on 17 December 2026. A short example returned a transcript and a more complex reviewed problem returned a bounded timeout. A six-step Latvian school proof remains a verified demonstration case. [Public scanner](https://zpd.aniwe.me/#atlase) · [Verified example](../results/difficulty/dec14/scanner-positive-control.json) |
| Scanner validation | The paired holdout covered 16 of 20 Latvian groups and eight of ten USAMO groups. The frozen verifier found zero gains from one-point search. The revised checker verified 19 of 37 identical JGEXDiv deduction transcripts. A separate extraction diagnostic verified four Latvian groups at each of four drawing seeds. [Cohort and outcomes](../results/scanner-evaluation/dec17-reviewed/) · [External coverage chart](../zpd_darbs/darbs/english-figures/scanner-coverage.pdf) |
| Auxiliary-construction difficulty | All 63 Windows evaluations missed 49 of 1,479 one-point references and 132 of 504 multi-point references. Normalizing auxiliary notation recovered one persistent multi-point miss. [Difficulty evidence](../results/difficulty/dec17-evening/) |
| Human difficulty | Problem position agreed with official score order in all 18 scored comparisons and six later within-day IMO comparisons. The scanner had insufficient verified coverage to rank the 18 scored geometry pairs. [Paper, human difficulty results](../zpd_darbs/darbs/zpd-en.tex#L292) · [2026 score audit](../results/difficulty/dec15/imo-order-2026.json) |

## Conference preparation

The strongest story is that a route's complexity, a model's construction accuracy and a contestant's difficulty are three measurable outcomes. Lead with the school problem that has a verified proof, show the one-point versus multi-point result, and explain where the scanner had to leave a pair unranked. The English draft contains enough secondary experiments to answer questions. One main chart and one scanner example are enough for the opening presentation. [Verified example](../results/difficulty/dec14/scanner-positive-control.json) · [Figure](../zpd_darbs/darbs/english-figures/construction-difficulty.pdf)

The preliminary deck has ten main slides and eleven backup slides. Slide 9 can carry the stronger one-point versus multi-point figure. Slide 10 can state that the score comparison was carried out and the scanner abstained on all 18 pairs. Slides 8 and 19 can remain backup for questions about training and compute. [Preliminary deck](../zpd_darbs/prezentacija/prezentacija.pptx) · [Score comparison](../zpd_darbs/darbs/zpd-en.tex#L292)

Prepare to answer three questions in your own words.

- What is verified when the scanner shows proof steps, and what remains uncertain when it reports a transcript or a timeout?
- Why does an exact auxiliary-construction match on a held-out figure measure a different outcome from a verified olympiad proof?
- What can the published scores establish about the selected contestants, and why is position a useful baseline?

Review the conclusions and AI-use disclosure before using either manuscript for assessment. The Latvian paper, the English article and the presentation should use the same headline claims and identify the same limits. [VIAA guidance on authorship and assessment](../zpd_darbs/vadlinijas/vadlinijas_zpd_2026_2027.pdf)
