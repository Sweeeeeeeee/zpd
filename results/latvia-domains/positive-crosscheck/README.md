# Rechecking every historical positive contest ID

Stock Yuclid returned a depth-zero transcript on all 22 roots for which the original Python scan or its merge retry had returned a transcript. It also returned a transcript on each of the two distinct auxiliary configurations previously used in a positive Python run. Every run used seed zero and the same eight-second native deduction budget. The exact generic-coordinate checker separately established every goal on 12 of the 22 roots within its supported coordinate model. Eight roots used unsupported notation and two required an unsupported intersection. [Native run index](native.json) · [Exact checks](exact.json) · [Selection and protocol](protocol.md)

| Native input | Covered contest IDs |
|---|---:|
| Historical positive roots | 22 / 22 |
| Historical nonwinning roots | 30 / 43 |
| All frozen roots | **52 / 65** |
| Additional IDs after introducing constructions found or supplied in the follow-up studies | 12 |
| IDs with a native transcript under at least one of these conditions | **64 / 65** |

One pair of contest IDs shares the same formalization. The remaining pentagon has an independently verified signed-area certificate. The total of 64 includes separate searches and supplied constructions selected using solution information. It also retains the historical ordinary-angle translation with the known counterexample. [Native root measurements](../yuclid-followup/) · [Construction records](../python-construction-transfer/plan.json) · [Pentagon certificate](../bilinear-certificates/) · [Angle scope](../paired-ar/context-followup/construction-audit/)

Run `python -m bench.latvia.positive_crosscheck exact` and `python -m bench.latvia.positive_crosscheck native` on one pinned CPU using the standard single-thread project environment. The per-arm records preserve the full transcript, its algebra-step checks and the input fingerprints.
