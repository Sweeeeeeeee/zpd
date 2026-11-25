# Full JGEX sample with light proposers

The standard sample contains 60 JGEX problem IDs per domain. Deduction runs first. Each of the four light proposers then runs on the cases the contemporaneous deduction baseline did not prove. A final phase can measure those policies on the deduction winners to complete the 900-cell grid. A proposer run can still prove a case at depth zero. A proof after a search-added construction is counted separately.

The standard protocol has **68 of 428 known eligible measurements**. 448 proposer cells still await a baseline outcome for protocol eligibility. Every eligible cell under the failure protocol is measured across the three domains for 1 problem ID. The optional grid of every case-policy pairing has 68 of 900 actual measurements, including 0 separate proposer runs on deduction winners.

## Original failure-focused protocol

| Domain | Policy | Measured / known eligible | Eligibility pending | Proofs | After construction | Search timeouts | Other unproved | Median wall s | Peak MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| full | ddar | 22 / 60 | 0 | 1 | 0 | 17 | 4 | 65.2 | 279 |
| full | heuristics | 0 / 21 | 38 | 0 | 0 | 0 | 0 | — | — |
| full | mini | 0 / 21 | 38 | 0 | 0 | 0 | 0 | — | — |
| full | mini_long | 0 / 21 | 38 | 0 | 0 | 0 | 0 | — | — |
| full | mid | 0 / 21 | 38 | 0 | 0 | 0 | 0 | — | — |
| circles | ddar | 24 / 60 | 0 | 4 | 0 | 11 | 9 | 52.8 | 235 |
| circles | heuristics | 0 / 20 | 36 | 0 | 0 | 0 | 0 | — | — |
| circles | mini | 0 / 20 | 36 | 0 | 0 | 0 | 0 | — | — |
| circles | mini_long | 0 / 20 | 36 | 0 | 0 | 0 | 0 | — | — |
| circles | mid | 0 / 20 | 36 | 0 | 0 | 0 | 0 | — | — |
| no_similarity | ddar | 22 / 60 | 0 | 1 | 0 | 17 | 4 | 65.1 | 278 |
| no_similarity | heuristics | 0 / 21 | 38 | 0 | 0 | 0 | 0 | — | — |
| no_similarity | mini | 0 / 21 | 38 | 0 | 0 | 0 | 0 | — | — |
| no_similarity | mini_long | 0 / 21 | 38 | 0 | 0 | 0 | 0 | — | — |
| no_similarity | mid | 0 / 21 | 38 | 0 | 0 | 0 | 0 | — | — |

The table contains actual completed solves. Baseline proofs exclude those cases from the failure-focused proposer runs. Later policies may have different coverage in an incomplete archive. The following table restricts every policy to the same fully measured deduction failures within each domain.

| Domain | Matched failures | Heuristics proved | mini proved | mini_long proved | mid proved |
| --- | ---: | ---: | ---: | ---: | ---: |
| full | 0 | 0 | 0 | 0 | 0 |
| circles | 0 | 0 | 0 | 0 | 0 |
| no_similarity | 0 | 0 | 0 | 0 | 0 |

## Additional measurements on deduction winners

| Domain | Baseline proofs | Heuristics measured | mini measured | mini_long measured | mid measured |
| --- | ---: | ---: | ---: | ---: | ---: |
| full | 1 | 0 | 0 | 0 | 0 |
| circles | 4 | 0 | 0 | 0 | 0 |
| no_similarity | 1 | 0 | 0 | 0 | 0 |

The search budget is 60 seconds after loading, with a 120-second load cap and a 2,048 MiB memory limit per solve. Median wall time includes loading. Geometry and Python hash seeds are both zero. The recorded run used CPUs 4,5,6,7,8,9, one logical CPU and one computational thread per active solve. Hash-ranked historical Yuclid strata were interleaved, with domain and proposer order rotated across cases. Other workloads and host performance can affect wall-clock outcomes.

[Inputs and environment fingerprints](inputs.json) · [Machine-readable results](summary.json) · [Per-solve records](records/) · [Earlier four-case trial](../compare-light/README.md)

## Reproduce or resume

Activate the project environment from the repository root. Choose an output directory and a comma-separated set of available logical CPUs. Reuse the same allocation and directory to resume. The optional cutoff stops launching jobs while completed cells are saved. Add `--full-grid` to also measure the four policies on baseline winners after completing the failure-focused protocol.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
output=$(mktemp -d)
python -m bench.compare_full run "$output" --cpus 4,5,6,7,8,9
python -m bench.compare_full summary "$output"
python -m bench.compare_full check "$output"
```
