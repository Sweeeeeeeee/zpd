# Stock Yuclid on the 43 Latvian cases without an archived proof

The original 18 Python-domain configurations and paired merge repairs left 43 of the 65 accepted study IDs with no recorded proof. This diagnostic ran the same frozen problem lines for those 43 IDs in lexical order. The native Yuclid executable used its stock rules and algebraic reasoning. The pipeline ran at depth zero with no proposer. The manifest records the selected problem-line hashes, configuration and solver source hashes, and executable SHA-256. [Original and repair failure audit](../failure-audit/README.md) · [Diagnostic inputs and runtime](inputs.json) · [Deduction configuration](../../../pipeline/configs/ddar_only.json) · [Stock rule configuration](../../../ddar/configs/yuclid.json)

| Outcome | Study IDs | Distinct formalization lines |
| --- | ---: | ---: |
| Proved | 30 | 29 |
| Deduction saturated | 13 | 13 |
| Total | 43 | 42 |

The 43 IDs include one repeated formalization, for the 1977–78 and 2021–22 semicircle item. Yuclid proved both records. All runs returned a terminal result within their budgets. Median wall time was 2.173 seconds including loading. Median search time was 0.488 seconds, and the longest search took 2.100 seconds. Peak recorded process-tree memory was 358.4 MiB. The 60-second Python-domain scans and this 8-second Yuclid diagnostic change both the engine and its rule set. Coverage and elapsed times describe their respective protocols. [Summary and record hashes](summary.json) · [Individual terminal records](records/) · [Repeated-item source audit](../../../problems/latvia/geometry_translated/metadata/README.md#source-identity-and-repeated-items)

For national problem 28.3, Yuclid proved the frozen perpendicular-line claim. A separate elementary proof covers arbitrary intersecting lines. The first two winning IDs in lexical order reproduced their printed transcripts exactly on a second solve. [Problem 28.3 record](records/latvia/national/1977-78_28/grade08/p3.json) · [Source correction and generalized proof](../../latvia-audit/national-1978-midpoints.md) · [Two replays with their original record hashes](replays.json)

## The 13 saturated cases

Yuclid exhausted deduction for each of these formalizations under its stock rules.

| Study ID | Statement | Yuclid record |
| --- | --- | --- |
| `latvia/national/1984-85_35/extra/grade08-09/p4` | [Statement](../../../problems/latvia/geometry/national/1984-85_35/extra/grade08-09/p4.md) | [Record](records/latvia/national/1984-85_35/extra/grade08-09/p4.json) |
| `latvia/national/1988-89_39/grade08/p3` | [Statement](../../../problems/latvia/geometry/national/1988-89_39/grade08/p3.md) | [Record](records/latvia/national/1988-89_39/grade08/p3.json) |
| `latvia/national/1992-93_43/extra/grade11/p1` | [Statement](../../../problems/latvia/geometry/national/1992-93_43/extra/grade11/p1.md) | [Record](records/latvia/national/1992-93_43/extra/grade11/p1.json) |
| `latvia/national/2021-22_72/grade11/p2` | [Statement](../../../problems/latvia/geometry/national/2021-22_72/grade11/p2.md) | [Record](records/latvia/national/2021-22_72/grade11/p2.json) |
| `latvia/national/2022-23_73/grade11/p3` | [Statement](../../../problems/latvia/geometry/national/2022-23_73/grade11/p3.md) | [Record](records/latvia/national/2022-23_73/grade11/p3.json) |
| `latvia/open/2008-09_36/grade11/p4` | [Statement](../../../problems/latvia/geometry/open/2008-09_36/grade11/p4.md) | [Record](records/latvia/open/2008-09_36/grade11/p4.json) |
| `latvia/school/2007-08_58/grade11/p3` | [Statement](../../../problems/latvia/geometry/school/2007-08_58/grade11/p3.md) | [Record](records/latvia/school/2007-08_58/grade11/p3.json) |
| `latvia/tst/2021_bw/p10` | [Statement](../../../problems/latvia/geometry/tst/2021_bw/p10.md) | [Record](records/latvia/tst/2021_bw/p10.json) |
| `latvia/tst/2022_bw/p9` | [Statement](../../../problems/latvia/geometry/tst/2022_bw/p9.md) | [Record](records/latvia/tst/2022_bw/p9.json) |
| `latvia/tst/2023_bw/p12` | [Statement](../../../problems/latvia/geometry/tst/2023_bw/p12.md) | [Record](records/latvia/tst/2023_bw/p12.json) |
| `latvia/tst/2023_imo/day3/p3` | [Statement](../../../problems/latvia/geometry/tst/2023_imo/day3/p3.md) | [Record](records/latvia/tst/2023_imo/day3/p3.json) |
| `latvia/tst/2024_imo/day2/p1` | [Statement](../../../problems/latvia/geometry/tst/2024_imo/day2/p1.md) | [Record](records/latvia/tst/2024_imo/day2/p1.json) |
| `latvia/tst/2025_bw/day2/p11` | [Statement](../../../problems/latvia/geometry/tst/2025_bw/day2/p11.md) | [Record](records/latvia/tst/2025_bw/day2/p11.json) |

## Reproduce

The experiment used a single logical CPU on the local host, geometry seed 0, Python hash seed 0, and one computational thread. The search budget was 8 seconds after loading, with a 15-second load cap and a 2,048 MiB memory limit. Activate the repository’s solver environment, make its Yuclid executable available on `PATH`, and select an available logical CPU. Reuse the output directory with the same settings to resume after an interruption.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
out=$(mktemp -d)
taskset -c 11 nice -n 10 python -m bench.latvia.yuclid_followup "$out"
python -m bench.latvia.yuclid_followup "$out" --check
taskset -c 11 nice -n 10 python -m bench.latvia.yuclid_followup "$out" --replay-two
```
