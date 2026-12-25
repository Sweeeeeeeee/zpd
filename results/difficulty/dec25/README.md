# JGEXDiv step recovery on one ARM core

A matched deduction comparison on 25 December 2026 tested whether recovering proof steps after a cyclic dependency would add independently verified results under the same search budget. The external sample was the previously used JGEXDiv v1 dataset. It provides a transfer check on different problems from the Latvian and USAMO cohorts. It is not a new random sample.

| Outcome | Standard deduction | Deduction with recovery |
| --- | ---: | ---: |
| Admitted encodings | 83 | 83 |
| Search limit | 36 | 36 |
| Search exhausted | 5 | 5 |
| Goal reached, no transcript | 5 | 3 |
| Transcript | 37 | 39 |
| Verified within budget | 29 | 30 |

All 83 pairs had matching starting-figure hashes. Both arms verified 29 encodings, neither verified 53, and only the recovery arm verified one. No encoding was lost. This is a gain of one of 83 admitted encodings, or 1.20 percentage points. The denominator for the original collection is 140. The 83 admitted rows cover 81 problems, so the primary unit is an encoding.

The additional transcript on row 110, problem 107, uses two collinearities. Since A, B and E are collinear and C, D and E are collinear, the two directed line angles at E are equal modulo 180 degrees. The verifier accepted the one-step deduction. On row 103, problem 100, a recovered transcript remained unchecked. Recovery therefore changed the availability of printed steps in two cases and verified coverage in one.

The independent verifier was run again on the 30 distinct accepted transcripts, identified by encoding and proof hash. All 30 passed. Eighteen follow directly from the construction and twelve contain checked deductions. Three alterations to the added proof were rejected by the verifier. These changed the cited premise, changed the final reference, or disabled angle algebra. These checks cover the saved proof, not every possible proof of the same statement.

The [earlier paired study](../dec19/scanner-jgexdiv-paired.json) compared given-point deduction with one-point search, using a different version of the verifier. Its 27/83 in each arm is a separate baseline. Rows 111 and 140, both right-angle goals on a circle with a diameter, account for the difference between 27 and 29. Neither is counted as a recovery gain here. A single additional verified encoding is insufficient evidence for a general effect.

## Reproduction

The public [dataset](https://github.com/fieldsmodelorg/JGEXDiv/blob/main/data/dataset) is checked against Git blob `bff92fba693052814c35aafb52bb2e4e7539f162`. The loader removes supplied helper constructions before admission. Rejected rows remain in the report. The comparison used Python 3.12.3, Newclid 3.0.1 and the package versions in the [full measurements](jgexdiv-recovery.json). Both arms used the full rule set, both algebra modes, seed zero, one logical CPU and the same drawing. The first arm alternated by original row parity. Each attempt allowed 15 seconds for loading, 15 for search, 25 CPU seconds and 1,024 MiB for the process tree. Recovery was allowed up to three seconds within the search budget.

With the project environment active, download the dataset and run the [replay audit](jgexdiv-replay.json) from the repository root. This checks the source hashes, paired counts, input hashes, transcript hashes, independently replayed deductions and the three negative controls. Peak memory and the other original search measurements are recorded by the search procedure. The audit checks saved results without repeating the search.

```sh
work=$(mktemp -d)
curl -fLsS https://raw.githubusercontent.com/fieldsmodelorg/JGEXDiv/main/data/dataset -o "$work/dataset"
export PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m bench.scanner_recovery_audit "$work/dataset" results/difficulty/dec25/jgexdiv-recovery.json "$work/replay.json"
cmp "$work/replay.json" results/difficulty/dec25/jgexdiv-replay.json
```

For a new search run, use `taskset -c 1 python -m bench.scanner_jgexdiv "$work/dataset" "$work/repeat.json" --recovery` with an available logical CPU. Compare the paired outcomes separately from wall and CPU time. The program resumes partial measurements only if the configuration and the recorded software fingerprint match.

## Geometry and contestant marks

The [geometry-only evaluation](imo-geometry.md) tests the two IMO baselines on nine fixed-figure problems, with separate chronological and broader-topic checks. The score bands come from the other day.

## Rechecking development transcripts

The [development archive replay](archive-replay.md) checked 12 of 77 saved transcripts, representing four distinct goals. It retains the original search records and reports the coverage of the newer verifier separately.

## Separate training replication

[The later paired study](later-paired-results.md) covers 374 complete pairs and the same frozen difficulty bands. It measures reference matching across training seeds.
