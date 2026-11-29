# Why Latvian scan runs ended without a proof

The frozen scan found 136 proofs in 1,170 runs on 65 accepted translations. These proofs covered 21 distinct problems. All 190 recorded line-merge errors were retried using the revised solver. Three full-rule retries proved the same additional problem, bringing the observed coverage to 22 of 65. Each original result keeps its own outcome. [Original runs and matched retries](../completed/)

| Recorded outcome | Original runs | Merge retries |
|---|---:|---:|
| Proof written | 136 | 3 |
| Wall-time limit after loading | 569 | 125 |
| Line-merge exception | 190 | 0 |
| Deduction finished without a proof | 151 | 28 |
| Bounded depth-one search finished without a proof | 124 | 34 |
| **Total** | **1,170** | **190** |

All 43 problems without a proof in the original scan or merge retries reached the wall-time limit in at least one configuration. Forty timed out in the original scan, and the other three originally encountered a line-merge exception in all 18 configurations. Among these 43 problems, the original scan also recorded deduction exhaustion on 28 problems, a completed depth-one search on 27, and a line-merge exception on 18. The problem counts overlap because each problem ran in several settings. Another 120 original timeout records belong to problems proved in at least one other original setting. [Per-problem outcomes](problem-outcomes.jsonl)

## What the timeout records explain

Original and revised runs allowed 60 seconds after loading and 2,048 MiB of memory. The original wall-time records ended 60.050 to 60.100 seconds after loading. The watchdog polls at 50-millisecond intervals and returned without the child solver’s final counters. Consequently, the zero counters provide no observation of how far deduction or proposal search progressed before termination. The original scheduler ran 233 of the timeouts before the move to two cores. The other 336 overlap another scheduled run. Case order and settings also changed across those groups, which leaves the effect of concurrency on outcomes unidentified. [Execution records](../execution/) · [Watchdog implementation](../../../pipeline/solve.py)

Two follow-ups matched the problem, solver version and configuration when extending the budget to 180 seconds. Their selections were based on earlier observed outcomes. The restricted follow-up selected the two reduced-rule timeouts among the original full-rule wins. The revised AR follow-up selected the one original full-rule win whose revised AR-on run timed out, and repeated both AR settings for it. All four matched 60-second runs timed out. [Original restricted runs](../restricted-budget-180.json) · [Revised AR pair](../paired-ar/budget-180.json)

| Case | Solver and setting | Outcome at 180 seconds | Elapsed time including load |
|---|---|---|---:|
| Open 2001–02, grade 10, P4 | Original, without similarity | Reproduced the original 21-step full-rule transcript exactly | 147.3 s |
| Open 2002–03, grade 7, P4 | Original, without similarity | Deduction exhausted | 153.1 s |
| Open 2001–02, grade 10, P4 | Revised, full rules with AR | Produced a different 17-step proof | 69.8 s |
| Open 2001–02, grade 10, P4 | Revised, full rules without AR | Deduction exhausted | 116.2 s |

The 180-second comparisons document two specific proof recoveries on the same problem. Wider profiling would require child progress logs or further matched runs across the other cases.

## What rules, search depth and translations explain

- In the AR-on deduction comparison, five full-rule wins lacked a proof at 60 seconds without the 11 similarity rules. Three reduced runs completed deduction. The corresponding full proofs cited removed rules. Two reduced runs reached the wall-time limit, one of which used only retained rules in its full proof and reproduced that transcript at 180 seconds. This identifies rules used in specific proof routes. The existence of other routes is open. [Rule removal analysis](../README.md#removing-similarity-rules)
- The circle-rule search recovered two cases after circle-rule deduction exhausted its inferences. The successful transcripts used one circumcenter or midpoint and replayed when that point was supplied to deduction. Full-rule deduction already proved both from their initial formalizations. The 124 original depth-one finishes describe the configured, branch-limited search. The archive contains no depth-two trial under the frozen Latvian scan plan. [Replayed constructions](../circle-replays.json) · [Frozen search settings](../../../docs/domains.md#frozen-latvian-scan-design)
- The scan covered the 65 accepted formalizations at numerical seed 0. Eighty candidates entered translation review. Fresh drawings of the accepted set produced 3,940 goal-satisfying figures and 220 construction exceptions. For national 1998–99 grade 12 P2, sampling the specified segment instead of its entire line raised the construction success count from 32 to 62 of 64 additional seeds. Both formalizations reached the 60-second limit in the matched revised full-rule deduction runs. This isolates a construction flaw and documents the outcome of that correction in one proof setting. [Drawing audit and matched translation check](../../latvia-audit/#why-the-two-circle-construction-failed-most-often)

## Reproduce

Run from the repository root with Python 3.11 or newer.

```sh
python -m bench.latvia.failure_audit /tmp/latvia-failure-audit
cmp /tmp/latvia-failure-audit/failure-summary.json results/latvia-domains/failure-audit/failure-summary.json
cmp /tmp/latvia-failure-audit/problem-outcomes.jsonl results/latvia-domains/failure-audit/problem-outcomes.jsonl
```

The script reads the completed JSONL files, verifies original and retry manifests, validates matches using the archived record hashes, and checks the counts against the completion report. The summary includes 45 original outcome comparisons matched by problem ID, each varying one of the rule set, AR setting or proposer policy. The JSONL has one row per frozen problem. An absent configuration in a follow-up field means that follow-up did not sample it. [Summary data](failure-summary.json) · [Audit code](../../../bench/latvia/failure_audit.py)

The [subsequent attribution index](attribution.md) joins all 43 unproved contest IDs to controlled search changes, unavailable steps from compatible native proofs, proof-extraction timings and separately checked geometric certificates.
