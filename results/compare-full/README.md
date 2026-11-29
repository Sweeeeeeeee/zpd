# Full JGEX sample with light proposers

The standard sample contains 60 JGEX problem IDs per domain. Deduction runs first. Each of the four light proposers then runs on the cases left unproved by that domain's deduction baseline. A final phase can measure those policies on the deduction winners to complete the 900-cell grid. A proposer run can still prove a case at depth zero. A proof after a search-added construction is counted separately.

The archive contains **180 of 180 deduction controls**. Among the 60 problem IDs measured in all three domains, 10 produced a proof in at least one domain and 4 produced a proof in all three.

The standard protocol has **828 of 828 known eligible measurements**. 0 proposer cells still await a baseline outcome for protocol eligibility. Every eligible cell under the failure protocol is measured across the three domains for 60 problem IDs. The optional grid of every case-policy pairing has 900 of 900 actual measurements, including 72 separate proposer runs on deduction winners.

## Original failure-focused protocol

| Domain | Policy | Measured / known eligible | Eligibility pending | Proofs | After construction | Search timeouts | Other unproved | Median wall s | Peak MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| full | ddar | 60 / 60 | 0 | 6 | 0 | 42 | 12 | 62.7 | 279 |
| full | heuristics | 54 / 54 | 0 | 0 | 0 | 54 | 0 | 63.5 | 278 |
| full | mini | 54 / 54 | 0 | 1 | 1 | 51 | 2 | 65.7 | 491 |
| full | mini_long | 54 / 54 | 0 | 0 | 0 | 53 | 1 | 65.7 | 490 |
| full | mid | 54 / 54 | 0 | 0 | 0 | 52 | 2 | 65.8 | 538 |
| circles | ddar | 60 / 60 | 0 | 8 | 0 | 23 | 29 | 31.3 | 255 |
| circles | heuristics | 52 / 52 | 0 | 0 | 0 | 46 | 6 | 63.4 | 269 |
| circles | mini | 52 / 52 | 0 | 0 | 0 | 43 | 9 | 65.6 | 485 |
| circles | mini_long | 52 / 52 | 0 | 0 | 0 | 45 | 7 | 65.7 | 488 |
| circles | mid | 52 / 52 | 0 | 0 | 0 | 43 | 9 | 65.8 | 536 |
| no_similarity | ddar | 60 / 60 | 0 | 4 | 0 | 39 | 17 | 62.4 | 278 |
| no_similarity | heuristics | 56 / 56 | 0 | 0 | 0 | 56 | 0 | 63.4 | 278 |
| no_similarity | mini | 56 / 56 | 0 | 0 | 0 | 54 | 2 | 65.7 | 486 |
| no_similarity | mini_long | 56 / 56 | 0 | 0 | 0 | 55 | 1 | 65.8 | 488 |
| no_similarity | mid | 56 / 56 | 0 | 0 | 0 | 54 | 2 | 65.8 | 532 |

The table contains actual completed solves. Baseline proofs exclude those cases from the failure-focused proposer runs. Later policies may have different coverage in an incomplete archive. The following table restricts every policy to the same fully measured deduction failures within each domain.

| Domain | Matched failures | Heuristics proved | mini proved | mini_long proved | mid proved |
| --- | ---: | ---: | ---: | ---: | ---: |
| full | 54 | 0 | 1 | 0 | 0 |
| circles | 52 | 0 | 0 | 0 | 0 |
| no_similarity | 56 | 0 | 0 | 0 | 0 |

## Matched proposer runs by deduction outcome

Each row counts domain–problem pairs measured under all four proposer policies. The deduction outcome comes from the archived baseline for the same domain and problem. A positive proposer counter confirms an invocation. A recorded zero confirms that deduction returned before invoking it. The solver omits partial counters when the watchdog stops a run, leaving proposer invocation unknown for those runs.

| Deduction outcome | Policy | Matched runs | Depth-zero proofs | Proofs after construction | Proposer invoked | Recorded zero calls | Watchdog limit without counters | Other missing counters |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| saturation | heuristics | 58 | 0 | 0 | 6 | 0 | 52 | 0 |
| saturation | mini | 58 | 0 | 1 | 13 | 0 | 45 | 0 |
| saturation | mini_long | 58 | 0 | 0 | 9 | 0 | 49 | 0 |
| saturation | mid | 58 | 0 | 0 | 12 | 0 | 46 | 0 |
| timeout | heuristics | 104 | 0 | 0 | 0 | 0 | 104 | 0 |
| timeout | mini | 104 | 0 | 0 | 1 | 0 | 103 | 0 |
| timeout | mini_long | 104 | 0 | 0 | 0 | 0 | 104 | 0 |
| timeout | mid | 104 | 0 | 0 | 1 | 0 | 103 | 0 |

## Additional measurements on deduction winners

| Domain | Baseline proofs | Heuristics measured | mini measured | mini_long measured | mid measured |
| --- | ---: | ---: | ---: | ---: | ---: |
| full | 6 | 6 | 6 | 6 | 6 |
| circles | 8 | 8 | 8 | 8 | 8 |
| no_similarity | 4 | 4 | 4 | 4 | 4 |

The search budget is 60 seconds after loading, with a 120-second load cap and a 2,048 MiB memory limit per solve. Median wall time includes loading. Geometry and Python hash seeds are both zero. The archived eligible CPU pool is 4,5,6,7,8,9, with one logical CPU and one computational thread per active solve. Hash-ranked historical Yuclid strata were interleaved, with domain and proposer order rotated across cases. Other workloads and host performance can affect wall-clock outcomes.

[Inputs and environment fingerprints](inputs.json) · [Machine-readable results](summary.json) · [Per-solve records](records/) · [Earlier four-case trial](../compare-light/README.md)

## Reproduce or resume

Activate the project environment from a checkout matching the source fingerprints in inputs.json. Choose an output directory and a comma-separated set of available logical CPUs. Reuse the same directory and choose CPUs within its archived eligible pool to resume. Each row records its actual CPU. The optional cutoff stops launching jobs while completed cells are saved. Use `--deduction-only` to finish the baseline phase by itself. Use `--proposer-prefix N` to measure proposer policies only on the first N cases in the archived order after completing deduction. Add `--full-grid` to also measure the four policies on baseline winners after completing the failure-focused protocol.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
output=$(mktemp -d)
python -m bench.compare_full run "$output" --cpus 4,5,6,7,8,9
python -m bench.compare_full summary "$output"
python -m bench.compare_full check "$output"
```
