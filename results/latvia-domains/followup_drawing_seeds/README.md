# Do failed first drawings block Latvian proof searches?

At the scan’s numerical seed, Newclid’s ordinary goal-aware builder constructed all 43 contest entries that remained unproved in the original scan and targeted line-merge retries. It built 39 on the first whole-figure attempt, three on the second and one on the third. Each preceding attempt ended with a construction exception. The same input appears under two contest IDs. Counting it once gives 42 texts, with 38 first-attempt builds and four builds after retries. These measurements reproduce the builder stage at seed 0 in the revised solver environment. [Recorded attempts](results.json) · [Archived scan and retry outcomes](../failure-audit/)

## Archived drawing evidence

The drawing audit generated one whole-figure attempt per seed from 32 to 95 with the goals withheld, then checked each built diagram against the encoded goals. We joined all 65 contest entries by problem ID and formalization SHA-256 to their original scan and targeted retry outcomes.

| Coverage in original scan and retries | Entries | Entries with an unbuilt drawing | Unbuilt drawings / attempts |
| --- | ---: | ---: | ---: |
| Proof found | 22 | 11 | 39 / 1,408 |
| No proof found | 43 | 27 | 181 / 2,752 |
| No proof found, counting identical texts once | 42 | 27 | 181 / 2,688 |

The rates describe the fixed numerical seed block. Proof coverage also varies with the rule set, deduction budget, and search policy. Each of the 43 unproved entries timed out in at least one archived run. [Goal-blind audit](../../latvia-audit/fresh-drawings.json) · [Archived outcomes by entry](../failure-audit/problem-outcomes.jsonl)

## Matched seed replay

We selected the three distinct unproved texts with the most unbuilt archived drawings, breaking ties by ascending contest ID. An eligible text had both a passing and an unbuilt seed. For each text, we paired the smallest passing seed with the smallest unbuilt seed and verified both one-attempt outcomes again. The pair selection uses archived data only.

The ordinary replay follows the normal solver’s input normalization and supplies the encoded goals to the builder. Newclid allows up to 100 whole-figure attempts in this mode. The trace observes each construction and validation call, passing through the original arguments and RNG. A regression test checks that the observation preserves point coordinates, assumptions and goals on a replay that takes more than one attempt. We then ran the original circle-rule deduction configuration with algebraic reasoning enabled, a 60-second search limit after loading and 2,048 MiB memory. Numerical seed was the only configuration field changed. Solver measurements ran on logical CPU 11. [Normal solver entry point](../../../pipeline/tools.py) · [Protocol and raw results](results.json)

| Contest entry | Passing audit seed and builder attempts | Unbuilt audit seed and builder attempts | Solver outcome for both seeds |
| --- | --- | --- | --- |
| 1998–99 national, grade 12, problem 2 | Seed 32, 1 attempt | Seed 33, 2 attempts | Deduction exhausted |
| 2008–09 open, grade 11, problem 4 | Seed 32, 1 attempt | Seed 35, 2 attempts | 60-second limit |
| 1988–89 open, grade 8, problem 4 | Seed 32, 1 attempt | Seed 35, 3 attempts | 60-second limit |

The ordinary builder passed all six inputs. Each of the three seeds marked unbuilt in the one-attempt audit needed at least one retry. For these deliberately selected pairs, the different first-attempt statuses gave the same solver termination within each problem. The two pairs that timed out leave the extent of their proof searches unknown. Conclusions concern this rule set, budget and sample. The measurements check the encoded goals, with source constraints examined in the separate translation audit. [Paired records](results.json) · [Translation review](../../../problems/latvia/geometry_translated/REVIEW.md)

## Replaying all archived unbuilt drawings

We ran construction alone using the ordinary builder on all 220 problem–seed pairs recorded as unbuilt in the goal-blind audit. Every replay again failed on its first whole-figure attempt, in each case with a construction exception. Every replay built by the fifth attempt. Across later attempts, the validator rejected two built figures for their combined numerical assumptions and goals. The duplicate accepted text had zero unbuilt seeds under both IDs, so the counts also apply when identical texts are counted once. [Per-attempt records](unbuilt-replays.json)

| Coverage in original scan and retries | Built on attempt 2 | Attempt 3 | Attempt 4 | Attempt 5 | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Proof found | 30 | 6 | 3 | 0 | 39 |
| No proof found | 151 | 21 | 7 | 2 | 181 |

The first-draw failure statistic describes sensitivity to numerical sampling. The ordinary retries resolved it in this entire archived subset. Proof search was measured only for the three pairs above.

## Reproduce

From the repository root, activate the environment in the revised scan manifest. Use a new output path and an available logical CPU for a repeat experiment. The report preserves raw solver times, which depend on host scheduling.

```sh
python -m bench.latvia.followup_drawing_seeds results/latvia-domains/followup_drawing_seeds/results.json --check
python -m bench.latvia.followup_drawing_seeds results/latvia-domains/followup_drawing_seeds/unbuilt-replays.json --unbuilt --check
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
taskset -c 11 python -m bench.latvia.followup_drawing_seeds /tmp/zpd-drawing-seed-replay.json
taskset -c 11 python -m bench.latvia.followup_drawing_seeds /tmp/zpd-drawing-seed-unbuilt.json --unbuilt
python -m pytest -q tests/test_followup_drawing_seeds.py
```
