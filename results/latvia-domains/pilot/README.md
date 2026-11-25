# Pilot comparison of auxiliary-point policies

The frozen Latvian scan includes nine of the ten problems designated as the translation pilot. The national 2009–10 grade 11 problem 3 still awaits a translation decision. The nine frozen formalizations generated 162 original runs, one per problem in each of 18 configurations. The scan records numerical seed 0 and gives search 60 seconds after loading and 2,048 MiB. [Pilot selection](../../../problems/latvia/geometry_translated/working_set.csv) · [Frozen records](../completed/) · [Machine-readable comparison](summary.json)

## Archived proof outcomes

Each proof count is out of nine problems. The last column counts the targeted runs with revised merge handling across all three policies for the same setting.

| Rule set | Algebraic reasoning | Deduction | Heuristics | Geo-LM mid and heuristics | Targeted retries |
|---|---|---:|---:|---:|---:|
| Full | On | 3 | 3 | 3 | 3 |
| Full | Off | 0 | 0 | 0 | 0 |
| Without similarity | On | 3 | 2 | 2 | 0 |
| Without similarity | Off | 0 | 0 | 0 | 0 |
| Circle rules | On | 1 | 1 | 1 | 6 |
| Circle rules | Off | 0 | 0 | 0 | 3 |

The two proposal policies proved exactly the same problem IDs within every setting. Without similarity, the additional deduction win was the 1999–2000 open grade 10 problem 3. Both proposal policies reached the time limit on that input. No pilot proof used a search-added point. The 12 targeted retries yielded zero proofs, with nine time limits and three completed, unproved runs. Both original circle-rule gains elsewhere in the corpus came from problems outside the pilot. [Matched outcomes](summary.json) · [Replays of the two gains](../circle-replays.json)

The combined-policy records confirm a transformer call in 10 of 54 original pilot runs. Ten explicitly record zero calls, and the 34 runs that hit time limits have no tool-call counts. The 10 runs with confirmed calls ended at depth one and reached at least one branch without an engine error. The branch could have come from either proposer. Stopped processes have no saved search trace. Completed traces count calls to each tool and save the constructions on the winning path. Candidate-level success rates require separate measurements. [Search logging](../../../pipeline/search.py) · [Stored result fields](../../../pipeline/solve.py)

The five archived examples contributed another 30 pairs across the six settings. Both policies proved the same 17 of 30 problem–setting pairs. All those proofs were at depth zero. The median paired difference in total elapsed time was 5.321 seconds higher with the model, counting all pairs including time limits and the intentionally invalid example. The archived wall times include loading. [Worked-example records](../../examples/) · [Paired comparison](summary.json)

## CPU probe of construction feasibility

On 25 November 2026 the probe ran both proposers on each eligible initial formalization, including problems that deduction would normally handle before either tool runs. It loaded the frozen Geo-LM mid checkpoint once on CPU and used the original proposer settings, with four beams and up to four returned model proposals. All six rule and algebra settings share the same root proposer options. The original formalized goal went into the model prompt and heuristic ranking. Newclid constructed its figures with the goal removed and checked that goal numerically afterward. [Frozen settings](../../latvia-domain-plan.json) · [Probe code](../../../bench/latvia/pilot_probe.py) · [Per-case and per-seed records](root-probe.json)

The probe generated proposals from seed 0 and checked the root and each extension on seeds 0–4. Each build allowed one whole-figure attempt. A comparable seed had a nondegenerate root drawing, using a minimum point separation of `1e-6` in Newclid's drawing coordinates. Construction feasibility required a nondegenerate extension on such a seed. Eight of nine pilot roots met that requirement at seed 0. The Baltic Way selection problem `tst/2023_bw/p12` built only on seeds 1, 2 and 4 in this probe, so it has no proposal measurement. The archive outcomes use the original solver's build procedure, which can make multiple attempts. [Root controls](root-probe.json) · [Numerical checker](../../../pipeline/check_figure.py) · [Original solver build](../../../pipeline/tools.py)

| Roots | Proposer | Cases with offers / eligible | Offers | Built at seed 0 | Built on any comparable seed | Built on every comparable seed | Successful / comparable draws |
|---|---|---:|---:|---:|---:|---:|---:|
| Pilot | Geo-LM mid | 8/8 | 32 | 27 | 27 | 27 | 124/148 |
| Pilot | Heuristics | 8/8 | 64 | 62 | 64 | 52 | 284/296 |
| Valid worked examples | Geo-LM mid | 3/4 | 10 | 10 | 10 | 10 | 50/50 |
| Valid worked examples | Heuristics | 4/4 | 32 | 32 | 32 | 32 | 160/160 |

Each count uses a proposal as returned by the tool. One model proposal for the 1999–2000 open grade 10 problem had two new-point clauses. The proposal limit applies to search branches at one auxiliary level. Deduplicating identical clause tuples across the tools left 96 pilot offers. In transformer-first order, the first eight branches per eligible root included 32 model and 32 heuristic offers. The archived search can stop on a proof or reach its time limit before trying that prefix. [Proposal order and ranks](root-probe.json) · [Search implementation](../../../pipeline/search.py)

Every comparable extension that built in the pilot or valid examples satisfied the original formalized goals numerically. In the deliberately invalid example, all five root drawings and all 59 constructed extensions failed their numerical goal. The table covers the valid formalizations and five selected seeds. The archived runs and circle-rule replays supply the proof outcomes. [Per-seed original-goal checks](root-probe.json) · [Circle-rule replays](../circle-replays.json)

## Reproduce

Run from the repository root with the project Python environment active. The archive summary uses saved records only. The CPU probe records the interpreter and package versions, checks the frozen options and source digests, and regenerates the numerical measurements.

```sh
python -m bench.latvia.pilot_comparison
PYTHONHASHSEED=0 python -m bench.latvia.pilot_probe
python -m pytest -q tests/test_pilot_comparison.py
```

Both modules accept an optional output path for comparison against the published JSON.
