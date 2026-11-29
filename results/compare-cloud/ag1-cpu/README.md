# AlphaGeometry on the four shared CPU pilot problems

The private Kaggle run completed all 12 deduction controls and all 12 AlphaGeometry attempts. The four preselected problems were run in each of three rule sets. The second process finished loading the model in every trial. Eleven searches reached their 60-second post-load limit. One exceeded its 3,584 MiB host process-tree memory limit. No trial returned a proof or reported a completed AlphaGeometry tool call. When the watchdog terminates a process, the returned counters cannot establish whether inference started. [Plan](../../../kaggle/cloud_ag1_pilot_plan.json) · [Recovered manifest](benchmark-manifest.json) · [Archive, runtime and checksums](verification.json)

| Rule set | Deduction timed out / exhausted | Model search timed out | Model exceeded host memory limit |
|---|---:|---:|---:|
| Full | 2 / 2 | 4 | 0 |
| Circles | 2 / 2 | 3 | 1 |
| Without selected similarity rules | 2 / 2 | 4 | 0 |

All twelve deduction stop reasons agreed with their corresponding local CPU controls. The vocabulary and converted model parameters matched the local files byte for byte. Among the files fingerprinted by both environments, the engine source differed at `ddar/engine.py`. The hosted file matches the pinned public revision `678137a`, and the local file matches the local study checkout. The hosted machine used an AMD EPYC 7B12. CPU, interpreter and engine differences limit comparisons of elapsed time between hosts. [Full rules](full.json) · [Circle rules](circles.json) · [Without selected similarity rules](no_similarity.json) · [Local four-case results](../../compare-external/jgex-four/)

From the repository root, verify the public records against the privately recovered archive with `python -m bench.verify_hosted_comparison ag1-cpu`. A different local copy of the same archive can be specified with `--archive`.

With only the public checkout, run `python -m bench.verify_hosted_comparison ag1-cpu --published-only` to reproduce member hashes, eligibility, summary rows and all paired controls. The separate archive mode also verifies the downloaded ZIP bytes.
