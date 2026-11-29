# Do native constructions transfer to the original Python scan engines?

Each of the twelve selected constructions had already led to a stock Yuclid proof of its frozen Latvian goal. The two historical Python engines then ran the same goal from the original input and from the input with that known construction supplied. Each arm received 60 seconds after loading. The 48 main measurements use one logical CPU and one seed. The cohort was selected by native success. [Predeclared selection and limits](protocol.md) · [Exact input strings and native evidence](plan.json) · [Outcomes, hashes and historical root matches](summary.json)

**None of the twelve constructions recovered the goal within either Python engine’s budget.** With the point or points supplied, the original engine reached ten timeouts and two line-merge exceptions. The repaired engine reached twelve timeouts. The two engines each exhausted deduction on three unchanged roots, so adding a construction could also move a case from saturation to the time limit. Contest labels in the table follow the printed source.

| Contest problem | Original root | Original with construction | Revised root | Revised with construction |
| --- | --- | --- | --- | --- |
| 1988/89 national, grade 8, P39.3 | Saturated | Timeout | Saturated | Timeout |
| 1992/93 national, additional round, grade 11, P43.21 | Timeout | Timeout | Timeout | Timeout |
| 2021/22 national, grade 11, P11.2 | Timeout | Timeout | Timeout | Timeout |
| 2022/23 national, grade 11, P3 | Engine error | Engine error | Timeout | Timeout |
| 2008/09 open, grade 11, P4 | Timeout | Timeout | Timeout | Timeout |
| 2007/08 school, grade 11, P3 | Saturated | Timeout | Saturated | Timeout |
| 2021 Baltic Way selection, P10 | Timeout | Timeout | Timeout | Timeout |
| 2022 Baltic Way selection, P9 | Timeout | Timeout | Timeout | Timeout |
| 2023 Baltic Way selection, P12 | Timeout | Timeout | Timeout | Timeout |
| 2023 IMO selection, day 3, P3 | Timeout | Timeout | Timeout | Timeout |
| 2024 IMO selection, day 2, P1 | Saturated | Engine error | Saturated | Timeout |
| 2025 Baltic Way selection, day 2, P11 | Timeout | Timeout | Timeout | Timeout |

The original-source root reproduced the archived stopping reason on 11 of 12 cases. The 2023 IMO selection problem had a line-merge exception in the historical archive and reached the time limit on the matching rerun. The revised engine refers to the archived line-merge repair. A timeout censors the result at the 60-second search limit. A supplied construction can also change rule-matching work and reach a different stop. The results apply to these configurations, source versions and budget. [Frozen original inputs](../completed/original-inputs.json) · [Revised inputs](../completed/revised-inputs.json) · [Separate midpoint naming and replay study](../python-midpoint-control/)

## Reproduce

From the current project checkout, use the solver environment and the original and revised source trees corresponding to the frozen manifests. Run both roles sequentially. The runner verifies source, rule, profile and package fingerprints and writes each result atomically. The verification step checks raw records, joins each root to the historical scan and regenerates the summary.

```sh
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
script="$PWD/bench/latvia/python_construction_transfer.py"
taskset -c 10 nice -n 10 python "$script" original /path/to/original --output "$out"
taskset -c 10 nice -n 10 python "$script" revised /path/to/revised --output "$out"
python "$script" verify --output "$out"
```
