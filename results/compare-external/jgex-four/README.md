# Six external proof-search policies on four JGEX problems

The deduction control and six external model policies were run on the same four JGEX problems in three rule domains on a single logical CPU. The 12 controls and 72 eligible model runs produced 0 proofs. The sample was chosen in an earlier stratified pilot. It supports a matched comparison on these four problems. The broader 60-problem experiment uses the four lighter policies. [Protocol and command](protocol.md) · [Selection](problems.txt) · [60-problem experiment](../../compare-full/)

| Policy | Measured | Proved | Search time limit | Memory limit | Saturated deduction | No usable proposals | Stopped at depth one |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Deduction | 12 | 0 | 6 | 0 | 6 | 0 | 0 |
| SmolLM2-135M | 12 | 0 | 6 | 0 | 0 | 6 | 0 |
| SmolLM2-360M | 12 | 0 | 0 | 12 | 0 | 0 | 0 |
| Qwen3-0.6B Base | 12 | 0 | 12 | 0 | 0 | 0 | 0 |
| Qwen2.5-1.5B | 12 | 0 | 12 | 0 | 0 | 0 | 0 |
| GenesisGeo | 12 | 0 | 11 | 0 | 0 | 0 | 1 |
| AlphaGeometry 1 | 12 | 0 | 7 | 5 | 0 | 0 | 0 |

Saved counters confirm that the proposer was called in 7 model runs. In 1 of those runs deduction also examined at least one child. A watchdog can terminate a process before it returns counters. Time and memory stops therefore cannot be interpreted as zero calls. An instrumented run on one of the four circle-rule inputs separately records inference starts and completed calls. [Event traces](../nov29/#external-models-inside-proof-search)

All three reports carry the same hashes, independently checked against the local files, for 233 inputs. They also share software versions, one-thread settings and the four problem IDs. The host was an Intel Core i7-1355U. Model-specific memory bounds and precision are recorded per policy. Times reflect shared-host load. The hosted pilot uses the same problem texts, with a different hardware and software environment, model precision, and deduction engine revision. Its public source predates the local midpoint-rule repair. Cross-environment differences combine these changes. [Circle rules](circles.json) · [Full rules](full.json) · [Rules without similarity](no_similarity.json) · [Hosted status](../../compare-cloud/)

## Matched Kaggle and local cells

All 12 CPU deduction controls had the same stopping reason in both environments, case by case: six saturations and six timeouts. The 48 inputs shared by the four external policies produced no proof in either environment. On the local CPU, 35 ran out of search time, 12 hit a host memory limit, and one finished depth one. On the Tesla T4 host all 48 hit their process-tree RSS limits during loading. Across the 91 file paths fingerprinted in both report sets, 90 hashes agree; the differing path is `ddar/engine.py`. Identical problem-text hashes and model weights support the pairing. The software versions and floating-point configurations also differ. [Hosted measurements and verification](../../compare-cloud/nov29-t4/)
