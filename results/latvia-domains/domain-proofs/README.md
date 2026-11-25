# Proofs across the Latvian rule sets

The 1,170 original solves produced 136 winning records for 21 contest problems. The 190 targeted revised-solver retries produced another three winning records for one additional problem. The index gives the goal, source transcript, numbered deductions, rule counts, added construction and recorded resources for every win. [Proof index](proofs.jsonl) · [Matched comparisons and frozen formalizations](summary.json) · [Run archive](../completed/)

## Proofs by rule set and search policy

The table covers successful original runs with algebraic reasoning (AR) enabled. The same 65 contest IDs entered each configuration. They contain 64 distinct Newclid inputs because two unproved cases use identical formalizations. All 136 original winning transcripts cite AR. With AR disabled, the nine configurations produced zero proofs across 585 runs. [1977–78 national grade 11 problem 4](../../../problems/latvia/geometry_translated/national/1977-78_28/grade11/p4.txt) · [2021–22 national grade 10 problem 2](../../../problems/latvia/geometry_translated/national/2021-22_72/grade10/p2.txt)

| Rule set | Policy | Wins | Wins with a search-added point | Median deductions | Median elapsed seconds | Median peak memory (MiB) |
|---|---|---:|---:|---:|---:|---:|
| Full | Deduction | 20 | 0 | 7 | 7.11 | 192.5 |
| Full | Heuristics | 20 | 0 | 7 | 7.16 | 192.45 |
| Full | Model and heuristics | 20 | 0 | 7 | 8.37 | 459.2 |
| Without similarity | Deduction | 15 | 0 | 6 | 7.85 | 191.8 |
| Without similarity | Heuristics | 14 | 0 | 6 | 7.88 | 191.95 |
| Without similarity | Model and heuristics | 14 | 0 | 6 | 9.39 | 459.4 |
| Circles | Deduction | 10 | 0 | 6.5 | 1.89 | 191.35 |
| Circles | Heuristics | 11 | 1 | 7 | 1.91 | 191.5 |
| Circles | Model and heuristics | 12 | 2 | 7 | 3.77 | 460.2 |

Elapsed time includes tool loading. The 60-second watchdog applies to search after loading. Peak memory is the sampled process-tree RSS peak or the child's own peak, whichever is larger. Each median uses the winners from that configuration. The measures describe solver traces and resources. Host scheduling changed during the scan, and successful sets differ by configuration. [Resource measurement code](../../../pipeline/solve.py) · [Run scheduling](../execution/)

The search-added circumcenter in the 2002–03 open grade 7 problem produced an 11-step proof under both search policies. The combined policy used a heuristic to supply that point. The combined policy also used a transformer-proposed midpoint for a 16-step proof of the 1999–2000 school grade 10 problem. An archived deduction-only replay with each point supplied reproduced its winning transcript. [Replay evidence](../circle-replays.json)

## Matched rule comparisons

Each row pairs AR-on runs with the same formalization and search policy. Counts of identical numbered proofs compare the printed goals and steps, excluding setup coordinates and the AR appendix. The full summary includes the AR-off rule comparisons and matched AR-on and AR-off outcomes. [All 27 comparisons](summary.json)

| Policy | Broader rules | Narrower rules | Both proved | Broader only | Narrower only | Identical numbered proofs |
|---|---|---|---:|---:|---:|---:|
| Deduction | Full | Without similarity | 15 | 5 | 0 | 12 |
| Deduction | Full | Circles | 9 | 11 | 1 | 8 |
| Deduction | Without similarity | Circles | 8 | 7 | 2 | 8 |
| Heuristics | Full | Without similarity | 14 | 6 | 0 | 11 |
| Heuristics | Full | Circles | 10 | 10 | 1 | 8 |
| Heuristics | Without similarity | Circles | 8 | 6 | 3 | 8 |
| Model and heuristics | Full | Without similarity | 14 | 6 | 0 | 11 |
| Model and heuristics | Full | Circles | 11 | 9 | 1 | 8 |
| Model and heuristics | Without similarity | Circles | 9 | 5 | 3 | 8 |

The 2021 Baltic Way team selection problem 9 was the only original winner absent from all full-rule policies. All three circle-rule policies printed the same 16 deductions without a search-added point. Circle deduction took 13.227 seconds elapsed, including 0.986 seconds loading, with a peak of 219.0 MiB. The six AR-on runs with broader rules reached the search time limit. The circle trace recognizes `ABFG` as cyclic and proves `FG ⟂ GQ`. The frozen translation omits the original convexity and point-order constraints. Both printed angle-chasing steps require further context under the local equation check. [Frozen formalization and translation notes](../../../problems/latvia/geometry_translated/tst/2021_bw/p9.txt) · [Circle deduction transcript](../completed/circles-deduction.jsonl#L56)

For the 2010–11 school grade 9 problem 2, the 6-step full deduction transcript cites Thales I (`r07`). The circle-rule and no-similarity deductions each use the same 5-step argument, with `r07` disabled in both. The match shows a second route through the frozen search. The policy-level comparisons change groups of rules, and the rule counts describe which rules the archived proof cites. An unproved outcome leaves open whether an available rule set can derive the goal under different search conditions. [Full-rule transcript](../completed/full-deduction.jsonl#L53) · [Circle transcript](../completed/circles-deduction.jsonl#L53) · [Alternate proof analysis](../README.md#removing-similarity-rules) · [Rule descriptions](../../../docs/rules.md)

## Regeneration and field definitions

Run the following from the repository root in the project environment. The index regenerates from archived records and verifies formalization, rule-set and paired retry digests.

```sh
python -m bench.latvia.domain_proofs
```

- `summary.json` stores checksums for the source files, the exact frozen formalizations, one row per configuration and all 27 matched comparisons. Each comparison contains outcome-transition counts over all 65 cases, plus per-case rule and proof differences wherever either side proved the goal.
- `proofs.jsonl` lists the successful configuration cells with the archive path and line for the original record. `record_sha256` uses the runner's two-space-indented UTF-8 JSON plus a final newline. The revised rows retain the original record digest as well. `transcript_sha256` hashes the complete transcript. `numbered_proof_sha256` hashes the goal-and-proof sections after trimming surrounding whitespace.
- `auxiliary` lists the construction clauses and proposer recorded in the winning search. Depth counts proposal steps. Each of the three winning records with a proposal in this archive defines one new point. A depth-zero proof can rely on extra points already present in the formalization. The separate loading and elapsed fields come from the runner. Search elapsed is their difference. [Search implementation](../../../pipeline/search.py)
- `numbered_deductions` counts the printed steps. The revised proof prints two additional direct consequences whose premises have no numbered citations, giving eight numbered steps and six counted rule applications. Its cited chain length and reachable-step count are unavailable.
- `ar_printed_equations` checks what follows from the listed equations for each algebraic step. A step marked `needs_context` needs additional facts or justification for that check. [Equation check](../../../bench/latvia/ar_audit.py)
