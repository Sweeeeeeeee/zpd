# Outcomes at first complete CPU coverage

At 2026-11-30 00:21 EET every one of the 978 eligible conditions had a measured outcome. The original local run had completed 920 of its 978 attempts at that observation. Each condition below uses the host selected by the [frozen first-coverage ledger](first-full.json).

| Source | Attempts | Returned proofs | Depth-zero proofs | Proofs with an added construction | Added-construction proofs after an unsuccessful same-host control |
|---|---:|---:|---:|---:|---:|
| original local | 920 | 34 | 34 | 0 | 0 |
| first-x86 | 9 | 0 | 0 | 0 | 0 |
| cpu-large-sixty | 7 | 0 | 0 | 0 | 0 |
| first-ss2 | 22 | 0 | 0 | 0 | 0 |
| cpu-sixty | 16 | 0 | 0 | 0 | 0 |
| second-x86 | 3 | 1 | 1 | 0 | 0 |
| second-ss2 | 1 | 0 | 0 | 0 | 0 |
| **All sources** | **978** | **35** | **35** | **0** | **0** |

A depth-zero proof is obtained by the model run’s initial deduction step. The prover can return such a proof on a later attempt even if its corresponding earlier control timed out. The table reports outcomes by source because hosts and runtime conditions differed. [Machine-readable counts](first-outcomes.json) · [Protocol](protocol.md)
