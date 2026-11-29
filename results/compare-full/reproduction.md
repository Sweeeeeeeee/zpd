# Reproduce the archived JGEX runs

The archive held 107 deduction controls from 25 November 2026. The 29 November
continuation used the same benchmark cases, solver code, configurations and
package versions. The continuation checked all 50 frozen input hashes before
launch. It used CPUs 4–6 within the original pool of CPUs 4–9 and preserved
the earlier records. The per-solve timestamps identify when each measurement
ran.

The solver inputs match commit `32c6b536d5a7952a0186329e77ebbd51c5e206aa`.
The subsequent midpoint-rule repair changed `ddar/engine.py`, so running
from the current solver sources would violate the archive's fingerprints.
Use an isolated source tree and copy in the current benchmark runner, which
can resume on a subset of the original CPUs and stop after the controls.

Start at the repository root with the matching project Python environment active.

```sh
repo="$PWD"
checkout=$(mktemp -d)
git archive 32c6b536d5a7952a0186329e77ebbd51c5e206aa \
  bench ddar pipeline geo-lm/geo_lm \
  geo-lm/runs/mini/best.pt geo-lm/runs/mini_long/best.pt \
  geo-lm/runs/mid/best.pt results/jgex_ag_231/ddar_unsolved.txt |
  tar -x -C "$checkout"
cp bench/compare_full.py "$checkout/bench/compare_full.py"
cd "$checkout"
archive="$repo/results/compare-full"
python -m bench.compare_full check "$archive"
```

To repeat the deduction phase in a fresh output directory, keep the historical
source tree as the working directory. Use the same runtime versions and
CPU model as those listed in [inputs.json](inputs.json) for a matched
replication. A fresh run on different hardware records its own runtime
fingerprint. Wall-clock timeouts can vary with host load.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
output=$(mktemp -d)
python -m bench.compare_full run "$output" --cpus 4,5,6 --deduction-only
python -m bench.compare_full summary "$output"
python -m bench.compare_full check "$output"
```

The four-case proposer follow-up uses the first four IDs in the frozen
`case_order` and includes two IDs from each historical Yuclid stratum.
Those IDs are disjoint from the [earlier four-case trial](../compare-light/).
Their 12 archived deduction controls include one proof in the circle
domain for `complete_014_7_Book_00EE_07_E059-53.gex`. Eleven baseline
failures therefore qualify for each of the four proposer policies.
Every proposer record contains the SHA-256 of the specific deduction
record used for eligibility. Use the isolated tree's Geo-LM source when
running the proposer phase.

All 44 measurements in that prefix reached the 60-second search limit.
Forty correspond to ten timed-out deduction controls and four correspond
to one saturated control. The watchdog records omit the proposer counters.
The second execution session resumed at 27 saved measurements after the
first session stopped and finished the other 17.

```sh
export PYTHONPATH="$PWD/geo-lm${PYTHONPATH:+:$PYTHONPATH}"
python -m bench.compare_full run "$output" --cpus 4,5,6 --proposer-prefix 4
python -m bench.compare_full summary "$output"
python -m bench.compare_full check "$output"
```

To continue the full failure-focused protocol after the prefix, use the same
output directory without a proposer limit. The runner restores the prefix
results and measures the remaining unproved baseline cases.

```sh
python -m bench.compare_full run "$output" --cpus 4,5,6,7,8,9
python -m bench.compare_full summary "$output"
python -m bench.compare_full check "$output"
```

## Proof after a midpoint proposal

For `complete_007_7_Book_LLL_L058-9.gex`, deduction saturated in all
three domains. The full-rule Geo-LM mini run proposed the midpoint F of AB
and proved CE = CD on its second deduction call. The transcript uses F for
SAS similarity, parallelism and Thales's theorem. Heuristics, mini_long
and mid reached the full-rule time limit on the same case.
[Full-rule deduction control](records/full/ddar/examples/complete2/014/complete_007_7_Book_LLL_L058-9.gex.json) ·
[Mini proof and construction](records/full/mini/examples/complete2/014/complete_007_7_Book_LLL_L058-9.gex.json)

The goal also follows by choosing coordinates A = (0, 0), B = (2, 0),
C = (1, c) and D = (2, d). C lies on the perpendicular bisector of AB.
The intersection E of CD with the perpendicular through A has coordinates
(0, 2c − d). Hence C is the midpoint of DE.
[JGEX input](../../bench/compare_problems.txt)


The optional all-policy phase then tested all four light policies on the 18 domain–problem pairs solved by their original deduction control. Every one of the 72 runs returned a depth-zero transcript before using a proposer, comprising 24 full-rule, 32 circle-rule and 16 no-similarity cells. Together with the 828 standard measurements, this completes all 900 cells. The original 107 records and input manifest still match their historical Git objects byte for byte.

```sh
python -m bench.compare_full run "$output" --cpus 4,5,6,7,8,9 --full-grid
python -m bench.compare_full summary "$output"
python -m bench.compare_full check "$output"
```
