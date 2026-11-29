# Did one checked, missing rule application rescue the final goal?

Eighteen earlier full-rule states had a known substitution whose target the ordinary matcher did not return. We rebuilt each state under the original 60-second limit. When the archived rule checker returned the missing target, two independent copies of the same state received another 60 seconds of ordinary search. The intervention copy added only the checked target. Both copies started with the same graph and any premises cached during checking. [Selection, order, budgets and isolation](protocol.md) · [All 18 outcomes and raw-record hashes](summary.json)

| Outcome of the two continuations | Pairs |
|---|---:|
| Both timed out | 9 |
| Both encountered the line-merge exception | 3 |
| Both exhausted deduction | 1 |
| Total with both arms measured | 13 |

None of the 13 matched pairs returned a proof or reached a final goal. This single-step intervention was insufficient on these particular states at the additional budget. Three other repeats already stored the target, one no longer returned it with the supplied assignment, and one reached the four-minute external watchdog before the pair could be recorded. Time-limited replays can reach different intermediate graphs even at a fixed seed. [All raw states and branches](records/) · [Independent supplied-assignment checks](../explicit-rule-witnesses/)

A general matcher correction can affect several inferences and later rounds of deduction. Its separate controlled comparison recovered a transcript on one supplied midpoint figure and two more successful goal checks. [Matched general corrections](../mapper-transfer/) · [All 43 historical cases](../failure-audit/attribution.md)
