# Restricting the candidate family under the same branch limit

The mixed heuristic ranked the sufficient midpoint of AC 33rd on the 1988–89 problem, and the midpoint-only search ranked it first and succeeded. After that case-specific result, fix a follow-up on every one of the other 12 native saturation entries. For every case run all four policies below with the same 60-second wall limit, single CPU, depth one, branch cap four, and native seed-zero profile. Rotate order by case index to distribute simple order effects.

1. Standard mixed heuristic (midpoints, circumcenters, perpendicular feet).
2. Midpoints only.
3. Circumcenters only.
4. Perpendicular feet only.

Record the full terminal result for each attempted run and independently replay every winning branch. Compare each single family separately against the new mixed control on the same 12 entries. A union across three searches uses three budgets. This is an exploratory comparison on an already studied cohort; the earlier seed-zero results for the standard mixed heuristic and Geo-LM are known.
