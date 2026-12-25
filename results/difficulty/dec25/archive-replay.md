# Which development transcripts now pass verification?

The original single-core study recorded 492 attempts on 82 formal goals from 64 Latvian archive entries. The original verifier checked no full transcript. A subsequent audit ran the current verifier on the 77 saved transcripts. It checked 12 of them, representing four distinct goals and two complete archive entries. The original study and this audit answer different questions. [Original measurements](../dec09-low-resource/) · [Replay records](archive-replay.json)

## Verification funnel

| Stage | Count |
| --- | ---: |
| Search attempts | 492 |
| Search stopped at a resource limit | 340 |
| Search saturated or exhausted | 33 |
| Goal reached without a transcript | 42 |
| Transcript available | 77 |
| Goal certified independently on the formal input | 47 |
| All printed steps and the final goal verified | 12 |

The four search outcomes sum to 492. The final two rows refer only to the 77 transcripts. Of the 30 without a goal certificate, 24 fell outside the supported language and six were inapplicable. Among the 47 with a certificate, the step checker left 35 open. Its first unresolved step involved angle algebra in 20, ratio algebra in ten, an assumption in three and a rule application in two. These classifications describe the verifier's coverage. An unchecked transcript may still contain valid mathematics.

## What passed

| Rule set | Deduction transcripts | Verified | One-point transcripts | Verified | Complete entries in either policy |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full | 14 | 2 | 14 | 2 | 1 |
| Circles | 12 | 0 | 13 | 0 | 0 |
| Without similarity | 12 | 4 | 12 | 4 | 2 |

The 1988 regional midpoint problem passed under the full and no-similarity rule sets. The 2022 open olympiad hexagon passed under the no-similarity rule set. Both policies verified the same goals without a new point. The 12 successful transcripts therefore represent four distinct proofs. Neither entry belongs to the subgroup of 32 circle problems. The original comparison of seven and five transcripts with at most one theme retains its original interpretation.

For the midpoint problem, the mid-segment theorem gives MP ∥ BC and KN ∥ BC. It also gives MK ∥ AD and PN ∥ AD. With the stated noncollinearity, the quadrilateral MPNK is a parallelogram. For the hexagon, the checked steps establish congruence of triangles AEF and DBC and give the two required side equalities. These are formal-encoding checks. Anyone using the result in class should still compare the formal assumptions with the problem statement. [Midpoint problem](../../../problems/latvia/all/regional/1987-88_38/grade07/p2.md) · [Hexagon problem](../../../problems/latvia/all/open/2021-22_47/grade09/p3.md)

## Reproduction

The audit reads the eight archived lane files, verifies their hashes and checks that every planned goal appears once under each of the six configurations. It uses the rule set and algebra recorded for each transcript. No solver search is repeated. The saved result includes the hashes of the verifier sources and each checked transcript.

```sh
python -m bench.scanner_archive_audit /tmp/archive-replay.json
cmp /tmp/archive-replay.json results/difficulty/dec25/archive-replay.json
```

[Audit script](../../../bench/scanner_archive_audit.py) · [Step checker](../../../bench/scanner_replay.py)
