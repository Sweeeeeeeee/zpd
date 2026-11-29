# Which parts of the reference-guided transcripts can be checked independently?

The 42 contest entries yield 41 distinct input-and-transcript pairs. Two editions contain the same equilateral-triangle problem and produced the same transcript. Counting each entry once gives 431 displayed algebra steps. The two revisions and the repeated runs produced 138 copies of the transcripts in total. The table combines identical copies from the same entry. [Transcript hashes, equations and certificates](transcript-audit.json)

| Evidence for a displayed algebra step | Step occurrences across 42 entries |
|---|---:|
| Follows from the equations printed in that step | 163 |
| Follows after also admitting construction facts or preceding displayed facts | 206 |
| Exact coordinate identity on all represented branches of the original or supplied-auxiliary input | 29 |
| A rational convex example satisfies all six listed premises and violates the displayed angle | 1 |
| No universal certificate or exact counterexample established here | 32 |
| **Total** | **431** |

Equation checks use exact rational arithmetic for segment ratios and the integer angle lattice for directed angles modulo π. A witness that uses an earlier statement is conditional on that statement. Each additional coordinate identity was checked against the actual formula for the relevant input, on both orientations where the construction branches. Counting the repeated contest formalization only once gives 417 algebra steps, with 357 supported by the equation checks, another 27 by coordinates and 33 remaining. [Equation method](../../../bench/latvia/printed_ar_audit.py) · [Coordinate identities and unsupported operations](exact-steps.json)

The remaining 33 targets were screened on 32 deterministic seeds per input. The builder received the construction clauses with the goal removed. Each comparison used a residual normalized by the segment lengths. Drawings with near-coincident points were excluded and recorded. A residual above 0.00001 flags a discrepancy. A finite screen supplies examples only. One target disagreed on 16 of 32 accepted drawings. The exact convex witness confirms the discrepancy, while the final contest goal follows independently from the midpoint identity. [Drawing screen](drawing-checks.json) · [Exact example and original goal](branch-witness.md)
