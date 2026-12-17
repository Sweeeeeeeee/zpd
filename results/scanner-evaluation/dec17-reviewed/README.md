# Reviewed scanner holdout, 17 December 2026

Allowing one auxiliary point produced no gain in independently checked proofs. The primary comparison ran 52 attempts across 24 source-reviewed problem groups. The frozen verifier accepted no complete proof in either policy. Six excluded groups remain in the original sample of 30.

| Cohort | Original groups | Included groups | Formal goals | Transcripts per policy | Checked groups per policy | Net checked gain |
|---|---:|---:|---:|---:|---:|---:|
| Latvian olympiads | 20 | 16 | 18 | 4 | 0 | 0 |
| USAMO | 10 | 8 | 8 | 0 | 0 | 0 |

## Source review and primary procedure

Each group kept its original identifier. Two Latvian groups require two goals on one figure. An included group would count as solved only after all of its goals and the corresponding proof steps were independently verified. Source review recorded four Latvian and two USAMO exclusions before search. These cover a development overlap, weaker encodings of source goals, a construction that anticipates the result, and source-permitted coincidences that need separate cases. [Original sample](../cohorts.json) · [Frozen decisions](review-decisions.json) · [Exact inputs and group map](plan/reviewed-inputs.json) · [Runtime fingerprint](design.json)

Preflight tried up to 32 drawings per seed over seeds 0 through 31. The program selected the first drawing satisfying the placement conditions and then evaluated the goal numerically. Among the 21 Latvian draft goals, 663 of 672 seed checks reached a conforming drawing and passed the numerical goal. Seven lacked a source-conforming drawing and two lacked a drawing. All 288 USAMO seed checks passed over nine draft goals. This preflight included some excluded drafts. Every primary attempt used seed zero. [Latvian preflight](latvian-preflight.json) · [USAMO preflight](usamo-preflight.json)

Each pair used the same original figure, the full configured rule set, both algebra modes, 15 seconds of search, 15 seconds of loading, 25 process CPU seconds and 1,024 MiB. The checker ran after search. The one-point arm could attempt up to four candidates and use at most one new point in a route. Pairs ran on one logical CPU and alternated the first policy. All accepted groups had matching saved starting figures across goals and policies. [Latvian attempts](latvian-runs.json) · [USAMO attempts](usamo-runs.json)

## Search and verification results

| Cohort and policy | Transcript | Goal reached, printout absent | Resource limit | Saturated | Local p95 |
|---|---:|---:|---:|---:|---:|
| Latvian, deduction | 4 | 6 | 4 | 4 | 16.24 s |
| Latvian, one point | 4 | 6 | 8 | 0 | 16.51 s |
| USAMO, deduction | 0 | 0 | 7 | 1 | 16.64 s |
| USAMO, one point | 0 | 0 | 8 | 0 | 16.40 s |

Both policies returned transcripts for the same four Latvian goals from the original figures. The primary coordinate checker certified one Latvian and one USAMO goal even though no policy returned a transcript for either. The primary comparison recorded zero unhandled engine errors. The local timing criterion was met. The required proof gains were two Latvian groups and one USAMO group. Both criteria for proof gain were missed. [Latvian matched outcomes](latvian-summary.json) · [USAMO matched outcomes](usamo-summary.json) · [Release criteria](../README.md#pirms-mērījuma-noteiktā-kārtība)

The deployed service reported ready. A routine midpoint request returned a transcript, a reviewed cyclicity request received a bounded timeout, and invalid input returned HTTP 400. The live service used its own 12-second search limit. These were smoke checks of the running deployment.

## Follow-up diagnostics

Extending the search limit to 60 seconds and CPU allowance to 70 seconds produced one more Latvian transcript in each policy. The same five goals returned transcripts in both arms. USAMO still returned no transcript. With the original verifier, both cohorts still had zero checked proofs. The archived runs retained the same starting figures and exclusions. [Latvian 60-second comparison](latvian-60s-summary.json) · [USAMO 60-second comparison](usamo-60s-summary.json)

A later verifier version checked two of the four saved Latvian proofs per policy without running deduction again. One proof uses the circle through the midpoints of three chords with a common endpoint. The other requires exact second intersections and checked deduced circle memberships. Both proofs use the original points. [Recheck of saved transcripts](latvian-source-recheck.json)

An independent trace recovery retried six Latvian goals whose primary deduction recorded a circular dependency. It reconstructed three transcripts outside the primary budget. Both goals of the 2021/22 regional problem then passed the revised coordinate and step check. The third recovered transcript needs congruence and orientation checks beyond this replay. The 2000/01 regional perpendicularity problem shows a different gap. The source disk conditions establish the three printed noncollinearity checks. The final printed algebra still determines only twice the target angle, leaving both parallel and perpendicular directions compatible with its cited angle equations. The separate coordinate certificate establishes perpendicularity for the original construction. [Recovered transcripts](exploratory-cycle-recovery-compatible.json) · [Independent recheck](exploratory-recovered-proof-check.json)

Profiling six initially limited goals identified repeated theorem matching as the main expense in five. The focused matcher change enumerates each denominator segment once when an established equality of lengths implies an equality of ratios. A regression check confirmed that both mappings generate the same ratio predicates and cited premises. In a separate deduction-only comparison of all 26 goals, the same revised checker was used in both arms. Resource limits fell from 15 to six and verified goals rose from zero to three. Median paired process time was 0.87 times the baseline. This comparison used another logical CPU and the results are reported separately from the original holdout. [Matcher outcomes](exploratory-matcher-summary.json) · [Matched attempts](exploratory-matcher-study.json)

With the improved matcher, giving the original figure five seconds and each proposed point 2.5 seconds increased the count of requests entering candidate deduction from 14 to 17. Both arms verified the same three goals. The sliced policy returned four transcripts, compared with six in ordinary one-point search. [Slicing outcomes](exploratory-slice-summary.json) · [Matched attempts](exploratory-slice-study.json)

Allowing up to three seconds for circular-dependency recovery inside the original search limit recovered four transcripts. Two of those transcripts independently verified both goals of one additional Latvian group. Under the same checker the ordinary version verified three goals in three groups, and the recovery version verified five goals in four groups. The median paired process-time ratio was 1.00. The recovery feature is opt-in. [Recovery outcomes](exploratory-recovery-summary.json) · [Matched attempts](exploratory-recovery-study.json)

A drawing-sensitivity check repeated deduction with recovery on all 26 goals at seeds 1, 7, 17 and 31. The same four Latvian groups independently verified at all four seeds. Seven or eight Latvian groups returned all their transcripts per seed. The two fewer source-conforming draws occurred on the same single-goal group at seeds 1 and 31. In the USAMO cohort, the same one group returned a transcript at every seed, and no group independently verified. These are repeated drawings of the same problems under the revised checker and search, separate from the frozen policy comparison. [104 attempts and per-group drawing outcomes](exploratory-seed-study.json)

A separate check compared the first 32 whole-figure attempts with longer continuations of the same random streams. It reproduced every outcome and accepted drawing from the original preflight before checking 64 additional seeds. Across the 18 included Latvian goals and eight USAMO goals, 2,467 of 2,496 goal–seed combinations found a source-conforming drawing and passed numerical validation by attempt 32. The count was 2,493 at attempt 64 and 2,496 at attempt 128. The goal was attached only after a drawing passed the source conditions. New reviewed runs allow up to 128 drawing attempts under the same wall limits. These counts measure drawing availability and numerical consistency. [Latvian retry comparison](latvian-placement-retries.json) · [USAMO retry comparison](usamo-placement-retries.json)

A separate scheduling test tried six seconds of full-rule deduction, then assigned the remaining time to a reduced-similarity rule set after an unverified outcome. It compared this workflow with 20 seconds of full-rule deduction under the same 28-second outer cap. Both verified the same five Latvian goals in four groups and zero USAMO goals. Full-rule deduction returned ten transcripts and the fallback returned nine. The median paired elapsed-time ratio for the fallback was 1.39. Two development control goals verified in both workflows. [Rule portfolio diagnostic](exploratory-rule-portfolio.json)

An end-to-end rerun of both 15-second policies with the expanded checker retained the same 24 groups and 26 goals. Both policies verified the same three Latvian groups and zero USAMO groups. Local p95 ranged from 18.48 to 19.15 seconds, with zero unhandled engine errors. This repeat used the previously evaluated cohort. The net gain stayed at zero. [Latvian outcomes](latvian-final-policy-summary.json) · [USAMO outcomes](usamo-final-policy-summary.json)

## Reproduce the analysis

The paired reports and exact figures can be analyzed without proof search. Use the archived source-reviewed register for this comparison.

```sh
for cohort in latvian usamo; do
  python -m bench.scanner_comparison "results/scanner-evaluation/dec17-reviewed/$cohort-runs.json" \
    --groups "results/scanner-evaluation/dec17-reviewed/plan/$cohort-groups.json" --check-figures --json
done
```
