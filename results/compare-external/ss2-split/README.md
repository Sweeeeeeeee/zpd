# Combined CPU coverage of the 60-problem model comparison

At 2026-11-29T23:42:03.979910+00:00, 978 of 978 eligible model conditions have a recorded measurement on at least one CPU host. The original local run has 978 measurements. The first complete combined snapshot was saved at 2026-11-29T22:21:50.769267+00:00, with 920 of 978 original local attempts complete. [First complete snapshot](first-full.json) · [Outcomes by source](first-outcomes.md) [Machine-readable progress](progress.json) · [First allocation](plan.json) · [Second allocation](second/plan.json) · [Original protocol](../jgex-sixty/protocol.md)

SS2 evaluates previously uncovered Arm-compatible model conditions in five problems near the end of the local queue. A separate x86 lane measures AlphaGeometry on those same problems. Both collect their own deduction controls. Eligibility follows the frozen local reference grid. The same problem texts, rules, model weights and per-case budgets are used. Wall times and auxiliary gains must be interpreted on their respective hosts. A measured timeout counts toward coverage.

| Additional lane | Controls | Model attempts | Planned model attempts |
|---|---:|---:|---:|
| first-ss2 | 9 | 22 | 22 |
| first-x86 | 9 | 9 | 9 |
| second-ss2 | 6 | 16 | 16 |
| second-x86 | 6 | 6 | 6 |
