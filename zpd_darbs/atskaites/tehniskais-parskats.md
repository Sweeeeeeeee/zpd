# Geometry scanner technical report

## System

The scanner runs a formal encoding through a symbolic geometry engine with a configured catalogue of rules, optional angle and ratio algebra, and an optional auxiliary construction policy. It records the attempt even when no proof is returned. The browser filters saved attempts by search configuration, by any selected method in the route, or by whether the entire route fits the permitted methods. Filtering a stored trace is a different operation from rerunning search with a smaller rule set. [Scanner entry points](../../docs/README.md) · [Rule catalogue](../../docs/domains.md)

The route profile separates theorem-topic coverage, algebra modes, added points and the longest dependency chain. A Pareto comparison retains alternatives when one route has fewer topics and another has a shorter chain. If the engine returns no trace, there is no route to profile. Results depend on the encoding, allowed rules, seed drawing, budgets and proof verifier. [Formal input guide](../../docs/translation_guide.md) · [Implementation](../../bench/scanner_certificate.py)

## Input and verification

Treat these transitions as separate outcomes when reproducing a result.

| Transition | Evidence needed |
| --- | --- |
| Source statement to encoding | Match the given and auxiliary points, conditions, orientation and goal to the archived statement. A dropped condition can change validity. |
| Encoding to starting drawing | Check that the selected drawing satisfies the original geometric predicates. Keep the same seed and figure across paired policies. |
| Starting drawing to transcript | Record exact solver, rule set and algebra modes, policy, budget, outcome and saved step text. |
| Transcript to certificate | Replay referenced premises and implications. Report a verified construction fact separately when the initial construction already implies the goal. |

For the source-reviewed contest comparison, admission excluded four Latvian groups and two USAMO groups before search. Two policies ran on 26 formal goals. A group counts as verified only when all required goals pass; verification covered the same three Latvian groups in both policies. An end-to-end rerun on JGEXDiv checked the same 27 of 83 admitted encodings in both arms. A different experiment rechecked 37 frozen deduction transcripts and obtained 29 checks, including 11 with checked deduction steps and 18 direct construction certificates. Use the end-to-end denominators for coverage and the frozen denominator for verifier reach. [Contest comparison](../../results/difficulty/dec19/latvian-policy-final-summary.json) · [End-to-end JGEXDiv](../../results/difficulty/dec19/scanner-jgexdiv-paired.json) · [Frozen replay](../../results/difficulty/dec19/scanner-trace-audit-expanded.json)

### Rechecking the original development archive

The 492 archived attempts yielded 77 transcripts. Replaying those with the current verifier certified the formal goal in 47 cases and the entire printed derivation in 12. Those 12 represent four distinct goals from two entries. Neither entry belonged to the 32-problem circle subset. No search was repeated. This separates the effects of verifier revisions from the effects of changing a search policy. [Recheck and examples](../../results/difficulty/dec25/archive-replay.md)

## Proof step recovery

The 15-second paired contest comparison verified three Latvian groups with either policy. Doubling the search budget left that result unchanged. A separate deduction run reserved up to three of the original 15 seconds to recover steps after a cyclic dependency. It verified three more goals in two groups. That yielded five of 20 Latvian groups and none of ten USAMO groups. [Contest comparison](../../results/difficulty/dec23/scanner-budget-analysis.md)

A separate JGEXDiv comparison on one ARM core kept the same 83 encodings and paired starting figures. Standard deduction verified 29, and the recovery arm verified 30. A second new transcript failed verification. The added proof used two collinearity premises. All 30 distinct accepted transcripts passed a second replay, of which 18 were construction facts and 12 used checked steps. The additional proof failed three negative controls. The witness is a narrow correction to step extraction, with no change to the auxiliary-point policy. [Measurements and reproduction](../../results/difficulty/dec25/)

## Model experiments

Geo-LM is a decoder-only Transformer trained to continue a formal problem with an auxiliary construction. Training and validation are separate from the figure-separated held-out test. An exact match compares candidate constructions with an archived reference. The decoder has a finite rank and token budget. Retain the figure normalization, dataset and output digest when comparing checkpoints. [Training configuration](../../docs/training_setup.md) · [Test specification and batch results](../../results/difficulty/dec17/windows-batch.json)

The cumulative miss rate is the proportion of rows in a fixed stratum that never matched in any of 63 completed evaluations. The test did not provide 63 independent samples of geometry problems, since the checkpoints share the same 1,983 figures. Cross-seed and figure resampling help distinguish instability across checkpoints from instability across input figures. Report the seed population, pairing, number of figures, search budget and interval method alongside the result. [Paired follow-up](../../results/difficulty/dec19/fleet-replication-latest.json)

Reference retrieval raised normalized multi-point matching from 30.02% to 44.75% across the 63 checkpoints. Fourteen translated recovered rows gave zero verified proofs in the matching solver comparison. A continuation experiment later raised average exact matching from 1.14% to 8.22% on 73 figures with zero prior matches, at a fixed continuation-call budget. A separate paired solver check found no new verified proofs. These data identify where the proposer improves and justify reporting model and proof outcomes separately. [Retrieval](../../results/difficulty/dec17-evening/training-neighbor-difficulty.json) · [Continuation and solver controls](../../results/difficulty/dec19/README.md)

A later bounded audit verified 255 completed pairs from the December 20–23 receipt window. For Small at microbatch eight, increasing from 6,000 to 10,000 updates gained 7.71 percentage points on multi-point references across 48 pairs. The median time ratio was 1.65. For Medium SwiGLU, the 8,000-to-10,000 comparison was less decisive. In a follow-up that filled missing budgets, Small multi-point matching was 15.58%, 19.99% and 24.06% at 6,000, 8,000 and 10,000 updates on eight seeds. Medium GELU averaged 25.64%, 27.93% and 27.93% on four seeds. Both follow-up comparisons hold the seed, worker and test split fixed within each recipe. [Receipt audit](../../results/difficulty/dec23/README.md) · [Targeted results](../../results/difficulty/dec23/targeted-budget-results.json)

The next 73 complete pairs came from separate seeds in the existing queues. For Small, the 6,000-to-10,000 change improved multi-point exact matching by 8.36 percentage points across 32 pairs (95% interval +5.91 to +10.71). Median training time was 1.65 times as long. Medium SwiGLU's 8,000-to-10,000 change was +0.92 points on eleven pairs (−2.66 to +4.43). The second snapshot uses the same held-out figures, so it checks stability across seeds for these recipes. [Replication output](../../results/difficulty/dec23/fresh-fleet-complete-pairs.json)

The Small budget gain was concentrated on figures that other checkpoints already matched. For 186 multi-point references missed by all 16 separate Medium GELU models, the Small matching rates were 0.82% at 6,000 updates and 0.71% at 10,000. Conversely, the 165 references in the upper two Medium matching bands accounted for 82% of the net gain. The Small evaluation uses the same figures and independently trained checkpoints. [Per-tier paired comparison](../../results/difficulty/dec23/small-budget-difficulty.json)

The December 25 snapshot added 374 pairs with disjoint seeds and the same test split. Across 162 new Small pairs the multi-point gain was 8.05 points (95% interval +6.24 to +9.92), with a median time ratio of 1.65. The 186-reference zero band changed from 0.80% to 0.73%, with a difference interval of −0.52 to +0.32 points. The two upper bands accounted for 5,425 of 6,574 net gains. The 57 Medium SwiGLU pairs showed a modest improvement with more updates, while 81 paired comparisons of GELU and SwiGLU at 8,000 updates did not resolve a difference. All four comparisons are reported separately. [New receipts and methods](../../results/difficulty/dec25/later-paired-results.md)

The overnight snapshot added 81 disjoint pairs, with all 162 prediction hashes and row-level outcomes reproduced from the raw receipts. In 35 Small pairs, the gain was +8.77 points across 504 multi-point rows, with an interval of +6.58 to +11.12. Across the 186 zero-band rows, the change was −0.11 points (−0.73 to +0.45). The exploratory Medium SwiGLU effect in this band was +0.72 points in the earlier 57 pairs and +0.22 in the 12 overnight pairs (−1.08 to +1.56). The follow-up leaves the size of that effect uncertain. [Overnight validation](../../results/difficulty/dec26/README.md)

### Where promising candidates stall

On the 33 matched figures in the model-to-solver diagnostic sample, each of the three proposal policies began at least one further deduction in 22 cases, after the deduction on the given points. None returned a transcript using an auxiliary. The renewed checker verified the same one test case in all four policies, with the given points. The separate positive control also verified in all four. Among the unchecked given-point paths with a recorded blocked assumption, six stopped at noncollinearity and one at point distinctness. These are concrete candidates for checking the assumptions against the input construction. [Per-case solver records](../../results/difficulty/dec19/fleet-solver-summary.json)

In the independent JGEXDiv run, 37 of the 83 matched inputs hit a resource limit under both policies. Both policies produced a transcript for 36 inputs, four reached the goal without a transcript under both, and six changed outcome category. None of the category changes changed whether the proof was verified. The stage record gives two different next checks. Replaying a saved transcript tests the verifier. Extending an equal per-policy budget on the same initial figure tests the search. [Per-case JGEXDiv records](../../results/difficulty/dec19/scanner-jgexdiv-paired.json)

A later run extended search from 15 to 30 seconds on all 26 source-reviewed Latvian and USAMO goals at the same starting coordinates. Both budgets and policies verified the same three Latvian groups and zero USAMO groups. Two Latvian one-point attempts switched from reaching a resource limit to exhausting the configured search. Six Latvian goals reached the target without a printable transcript in every condition. Within the original 15-second deduction budget, opt-in proof recovery around circular dependencies verified five Latvian groups and zero USAMO groups. The four-goal allowance comparison yielded the same three verified goals with three or six seconds of recovery. [Budget and recovery comparisons](../../results/difficulty/dec23/scanner-budget-analysis.md)

## Measuring difficulty for humans

Use average marks divided by the maximum and the count receiving full marks. Compare scores within the same cohort and preserve ties and abstentions. In the scored geometry comparison, problem position tracked the ordering of marks in all 18 pairs. Twelve of these comparisons were formed from two sets of four tasks, with overlapping tasks and the same participants. Avoid probability calculations that treat those comparisons as independent. In the 2020–2026 IMO analysis, ability bands used the other day's marks, so the band score excluded both items being compared. Position is a baseline for this competition and observed groups. [Score audit](../../results/difficulty/dec15/) · [Official IMO archive](https://www.imo-official.org/results/)

An optional threshold audit shows the score distribution hidden by the order baseline. Across the 14 contest days, the median zero rate on the last problem was 95.3% in the lowest other-day band, compared with 36.6% in the highest band. The median full-credit rate on the first problem in the highest band was 94.0%. The lowest and highest marks therefore leave little room to distinguish within some groups. [Threshold audit](../../results/difficulty/dec23/imo-score-thresholds.md)

On seven held-out-edition folds, the group mean was predicted with 1.21 points of weighted absolute error using position alone. The error fell to 0.51 points when position was combined with the other-day score band. Each held-out prediction used only marks from other editions. This predicts means conditionally on a known band and uses all contest topics. [Score baseline transfer](../../results/difficulty/dec23/imo-score-prediction.md)

Restricting evaluation to nine static plane-geometry problems, with training still on all topics, reduced the weighted error from 1.31 to 0.54 points when the other-day band was included. The strictly chronological check used only earlier years to predict each year from 2023 to 2026. Across its five geometry problems the change was from 1.42 to 0.66 points. The sensitivity check includes a line-covering question and a triangle game. [Selection and fold results](../../results/difficulty/dec25/imo-geometry.md)

## Highest-value remaining evidence

1. Confirm a fixed shortlist of harder inputs by jointly checking the original statements, formal encodings, drawings, verifier outcomes and archives. Keep failure examples public when their inputs can be shared.
2. Identify why the proof rate failed to improve after successful construction suggestions. The existing controls separate translation failure, numerical preflight rejection, missing solver rules, time limits and incomplete transcripts.
3. Audit the handling of score ties, numerical source rounding, selection criteria and duplicate tasks before making any claim about difficulty prediction. A prospective score cohort would be stronger than a wider retrospective collection.
4. Use new training jobs to resolve a specified uncertainty, such as a matched budget or downstream efficacy comparison. Freeze the receipt set before reporting aggregate results.

For the compact school manuscript and its two language editions, use the [submission check](nodosanas-parbaude.md). The [evidence map](petijuma-pieradijumu-karte.md) records the exact artefacts behind the shared claims.
