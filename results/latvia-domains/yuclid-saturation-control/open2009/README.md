# Three midpoint constructions on Open 2008–09 grade 11 problem 4

This prospective diagnostic used the exact frozen goal and all eight subsets of U, V and W, the midpoints of AD, BE and CF. Both seed settings were zero. Each cell used stock native Yuclid with algebraic reasoning, no proposer, a 15-second load cap, an 8-second post-load search limit, and 2,048 MiB on CPU 11. The isolated solver tree from commit `32c6b53` matched every saved solver source hash. [Predeclared plan](plan.json) · [Earlier unaugmented run](../../yuclid-followup/records/latvia/open/2008-09_36/grade11/p4.json)

| Supplied midpoints | Outcome | Cited midpoint premises |
| --- | --- | --- |
| None | [Saturated](000.json) | — |
| W | [Saturated](001.json) | — |
| V | [Saturated](010.json) | — |
| V, W | [Saturated](011.json) | — |
| U | [Saturated](100.json) | — |
| U, W | [Saturated](101.json) | — |
| U, V | [Saturated](110.json) | — |
| U, V, W | [Proved at depth zero](111.json) | U, V, W |

The supplied points encode only midpoints, leaving X and the collinearity goal to the frozen construction. In the organizer’s argument, the opposite-side length equalities show that B₁E₁, A₁D₁ and C₁F₁ are perpendicular bisectors of UV, UW and VW respectively. Their concurrency follows from equal distances to U, V and W in the nondegenerate case. The transcript cites all three supplied midpoint facts. The result identifies the successful subset of these eight tested inputs under this solver profile. Other constructions and proof routes remain separate questions. [Branch conditions and source solution](../../exact-coordinates/extra-proofs.md#open-200809-grade-11-problem-4) · [Archive summary and hashes](summary.json)

To repeat, extract the archived solver folders from the repository root with `git archive 32c6b53 -- pipeline ddar | tar -x -C "$src"`, where `$src` is a new directory. Activate the original solver environment, add its Yuclid executable to `PATH`, and set `PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`. Run `taskset -c 11 nice -n 10 python -m bench.latvia.yuclid_midpoint_factorial --source "$src" --output "$out"` with a fresh `$out`. Verify with `python -m bench.latvia.yuclid_midpoint_factorial --output "$out" --check`.
