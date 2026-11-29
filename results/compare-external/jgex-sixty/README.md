# Six external proposers on the sixty JGEX problems

The CPU study measured all 180 deduction controls. The 163 unproved domain–problem pairs were eligible for six external models, giving 978 planned model attempts. The saved snapshot contains **275 of 978 attempts (28.1%)**. All six models have measurements on 45 eligible pairs. The four-case pilot supplied 12 of the controls and 72 of the model attempts. [Protocol](protocol.md) · [Input and environment fingerprints](inputs.json) · [Verified counts and exact stop reasons](summary.json)

| Policy | Measured | Proofs | After adding a point | Time limit | Memory limit | Deduction exhausted | Other stop |
|---|---:|---:|---:|---:|---:|---:|---:|
| Deduction control | 180 | 17 | 0 | 99 | 0 | 64 | 0 |
| SmolLM2-135M-Instruct | 46 | 0 | 0 | 29 | 0 | 0 | 17 |
| SmolLM2-360M-Instruct | 46 | 0 | 0 | 0 | 46 | 0 | 0 |
| Qwen3-0.6B-Base | 46 | 0 | 0 | 46 | 0 | 0 | 0 |
| Qwen2.5-1.5B-Instruct | 46 | 0 | 0 | 46 | 0 | 0 | 0 |
| GenesisGeo | 46 | 0 | 0 | 44 | 0 | 0 | 2 |
| AlphaGeometry | 45 | 0 | 0 | 33 | 5 | 0 | 7 |

| Rule set | Deduction controls | Pairs eligible so far | Model attempts / eligible attempts | Proofs after adding a point |
|---|---:|---:|---:|---:|
| full | 60 | 55 | 96 / 330 | 0 |
| circles | 60 | 52 | 84 / 312 | 0 |
| no_similarity | 60 | 56 | 95 / 336 | 0 |

| Proposer | Attempts stopped during loading | Attempts with a recorded proposer call | Of those, attempts with at least two deduction calls |
|---|---:|---:|---:|
| SmolLM2-135M-Instruct | 0 | 17 | 0 |
| SmolLM2-360M-Instruct | 46 | 0 | 0 |
| Qwen3-0.6B-Base | 0 | 0 | 0 |
| Qwen2.5-1.5B-Instruct | 0 | 0 | 0 |
| GenesisGeo | 0 | 2 | 2 |
| AlphaGeometry | 0 | 7 | 0 |

A completed call can return an unusable suggestion. An interrupted worker can lose its call counters. The last column uses only calls retained in the saved records.

No measured external model returned a proof after adding a point. A fastest successful external proposer cannot be identified from these observations.

## Which conditions have been tested on either CPU host?

This coverage table uses the local eligibility list as a reference. It counts distinct problem and rule-set pairs for each model. The two environments have their own deduction controls, timing and engine versions. A pair tested on both counts once in the coverage column. Proof outcomes and timings remain separate by host. [cpu-sixty](../../compare-cloud/cpu-sixty/) · [cpu-large-sixty](../../compare-cloud/cpu-large-sixty/)

| Model | Local pairs | Hosted pairs also eligible locally | Paired across hosts | Tested on either host, out of 163 |
|---|---:|---:|---:|---:|
| SmolLM2-135M-Instruct | 46 | 102 | 32 | 116 |
| SmolLM2-360M-Instruct | 46 | 163 | 46 | 163 |
| Qwen3-0.6B-Base | 46 | 0 | 0 | 46 |
| Qwen2.5-1.5B-Instruct | 46 | 0 | 0 | 46 |
| GenesisGeo | 46 | 88 | 29 | 105 |
| AlphaGeometry | 45 | 0 | 0 | 45 |
| **Total across six models** | 275 | 353 | 107 | 521 |

Together these CPU studies measured 521 of the 978 nominal local conditions on at least one host. A further 0 hosted model conditions were eligible only under the hosted deduction controls.

In the separately completed four-policy study, Geo-LM mini recovered JGEX L058-9 under full rules after proposing the midpoint of AB. That run took 45.73 seconds including loading and 39.43 seconds after loading. The other three light policies did not return a proof after an auxiliary on that cohort. The saved timing is for the complete solve, including testing the proposal. [Light-policy measurements](../../compare-full/) · [Successful local record](../../compare-full/records/full/mini/examples/complete2/014/complete_007_7_Book_LLL_L058-9.gex.json)

A time or host-memory limit can occur before the proposer returns its first suggestion. The raw records distinguish load time, search time, completed tool calls and recorded auxiliary points. Unknown tool invocations and unmeasured cells do not contribute successes or failures. The fixed case order and incomplete coverage limit comparisons between model success rates or speeds. [Individual new measurements](records/) · [Four reused problems](../jgex-four/) · [Separate light-policy study](../../compare-full/) · [Hosted experiments](../../compare-cloud/)

From the repository root with the single-threaded research environment active, run `python -m bench.compare_external_sixty` to verify the input fingerprints and reproduce the saved summary. Resume the same local profile at niceness 8 using `nice -n 8 python -m bench.compare_external_sixty --until YYYY-MM-DDTHH:MM:SS+00:00` with a future cutoff. Each completed new measurement is saved atomically.
