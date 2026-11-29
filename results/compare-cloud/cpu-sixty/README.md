# SmolLM2 on the hosted sixty-problem CPU cohort

The exact-version archive contains 180 deduction controls and 265 model attempts. It covers 1 of 3 rule sets in full. The manifest labels its coverage `interrupted_or_failed`. Each proposer was eligible only after its own hosted deduction control left the problem unsolved. The runtime reported Intel(R) Xeon(R) CPU @ 2.20GHz. [Verified counts and input fingerprints](verification.json) · [Recovered manifest](benchmark-manifest.json)

| Policy | Measured | Proofs | After adding a point | Time limit | Memory limit | Deduction exhausted | Other stop |
|---|---:|---:|---:|---:|---:|---:|---:|
| Deduction control | 180 | 17 | 0 | 98 | 0 | 65 | 0 |
| SmolLM2-360M-Instruct | 163 | 0 | 0 | 0 | 163 | 0 | 0 |
| SmolLM2-135M-Instruct | 102 | 0 | 0 | 67 | 0 | 0 | 35 |

| Rule set | Deduction controls | Pairs eligible so far | Model attempts / eligible attempts | Proofs after adding a point |
|---|---:|---:|---:|---:|
| full | 60 | 55 | 79 / 110 | 0 |
| circles | 60 | 52 | 104 / 104 | 0 |
| no_similarity | 60 | 56 | 82 / 112 | 0 |

| Proposer | Attempts stopped during loading | Attempts with a recorded proposer call | Of those, attempts with at least two deduction calls |
|---|---:|---:|---:|
| SmolLM2-360M-Instruct | 163 | 0 | 0 |
| SmolLM2-135M-Instruct | 0 | 35 | 0 |

A completed call can return an unusable suggestion. An interrupted worker can lose its call counters. The last column uses only calls retained in the saved records.

No measured external model returned a proof after adding a point. A fastest successful external proposer cannot be identified from these observations.

Among 180 controls paired with the local external-model study, 173 had matching proof status and stop reason. Both hosts returned a proof on 17 pairs. The hosted control alone proved 0 pairs, and the local control alone proved 0. Time-limited coverage depends on the environment. [Local study](../../compare-external/jgex-sixty/)

The machine-readable reports give exact load and wall times, memory limits and tool counters for measured cells. A watchdog stop can leave the number of model calls unknown. [full](full.partial.json) · [circles](circles.json) · [no_similarity](no_similarity.partial.json)
