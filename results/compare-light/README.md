# Light proposers on a matched JGEX subset

Four of the 60 JGEX entries were selected before running the comparison. From each historical Yuclid stratum (26 unproved and 34 proved), the sample takes the two lowest SHA-256 digests of the salt in the report followed by the problem ID. The same four problems enter all three Python DD-AR domains.

Each domain first ran deduction. It then ran each of the four light policies on every case unproved by that contemporaneous baseline. A successful proposer-policy run can finish during its initial deduction. The added-construction column counts only proofs at depth one.

| Domain | Policy | Measured / eligible | Proofs | With a construction | Timeouts | Other unproved | Median wall s |
|---|---|---:|---:|---:|---:|---:|---:|
| full | ddar | 4 / 4 | 0 | 0 | 3 | 1 | 63.2 |
| full | heuristics | 4 / 4 | 0 | 0 | 4 | 0 | 63.3 |
| full | mini | 4 / 4 | 0 | 0 | 4 | 0 | 66.4 |
| full | mini_long | 4 / 4 | 0 | 0 | 4 | 0 | 66.5 |
| full | mid | 4 / 4 | 0 | 0 | 4 | 0 | 66.7 |
| circles | ddar | 4 / 4 | 0 | 0 | 2 | 2 | 50.4 |
| circles | heuristics | 4 / 4 | 0 | 0 | 3 | 1 | 63.5 |
| circles | mini | 4 / 4 | 0 | 0 | 3 | 1 | 66.6 |
| circles | mini_long | 4 / 4 | 0 | 0 | 3 | 1 | 66.5 |
| circles | mid | 4 / 4 | 0 | 0 | 3 | 1 | 66.9 |
| no_similarity | ddar | 4 / 4 | 0 | 0 | 2 | 2 | 50.4 |
| no_similarity | heuristics | 4 / 4 | 0 | 0 | 4 | 0 | 63.7 |
| no_similarity | mini | 4 / 4 | 0 | 0 | 4 | 0 | 68.2 |
| no_similarity | mini_long | 4 / 4 | 0 | 0 | 4 | 0 | 67.3 |
| no_similarity | mid | 4 / 4 | 0 | 0 | 4 | 0 | 66.6 |

The 60 measurements include 0 proofs across repeated policies. Recorded unsuccessful outcomes were 5 × DDAR saturated and no proposer tools are enabled, 4 × not solved within depth 1, 51 × time limit (60s).

The 60-second budget begins after loading. Median wall time includes loading. Each domain used one pinned logical CPU on the same host; domains and other local jobs ran concurrently. The sample has two cases per historical stratum. Larger models and the full 60-case matrix remain open.

[Full rules](full.json) · [Without the 11 selected similarity-related rules](no_similarity.json) · [Circle rules](circles.json) · [Earlier 60-case baseline](../compare/table.md)

## Reproduce

From the repository root with the project environment active, choose an empty output directory. The three commands can run sequentially. On the study host they used cores 6 (full), 7 (circles) and 8 (no_similarity). A new host can produce different runtimes and outcomes near a timeout.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
out=$(mktemp -d)
for domain in full circles no_similarity; do
  python -m bench.compare_light "$domain" "$out/$domain.json"
done
python -m bench.compare_light summary "$out"
```
