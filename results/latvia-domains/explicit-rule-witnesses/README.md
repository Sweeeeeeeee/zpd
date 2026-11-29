# Supplying one checked rule application

The earlier 37 first-step checks produced an explicit point assignment on 36 inputs. We tested each saved assignment through the archived Python rule checker on a fresh full-rule replay. The checker returned the target on 35 inputs. On the other input, a positive control, the repeat already contained the target. All 18 targets previously omitted by a normally returning matcher were returned when the assignment was supplied. [Protocol](protocol.md) · [All 36 checked applications](summary.json) · [Premise-index analysis](index-analysis.json)

| Earlier ordinary matcher result | Target returned with assignment | Already stored on repeat |
|---|---:|---:|
| Returned the target | 12 | 1 |
| Returned without the target | 18 | 0 |
| Unresolved within its check budget | 5 | 0 |

For the 18 ordinary omissions, the original rule declarations, index construction and supplied assignment identified these separate observations.

| Observation on the repeat | Cases | Interpretation |
|---|---:|---|
| Numerical literal absent from enumerated variables | 6 | In each r51 application, the conclusion needs the literal 1/2. The ordinary point assignment has no such key. |
| Assignment lacks a compatible tuple in at least one constructed premise index | 7 | A required angle, ratio, parallel or other premise passed the rule checker, but the required tuple did not appear in that index. |
| Mapper returned before completing its premise indices | 2 | The normal enumeration could not reach the full set of required symbolic indices on this state. |
| Rule enumeration forbids a repeated point in the selected assignment | 1 | The direct rule application accepts the declared premises, while the original enumerator excludes that assignment. |
| Assignment compatible with each inspected index | 2 | These checks did not isolate the earlier omission. The timed graphs can differ between repetitions. |

These counts characterize one saved inference per input. A single missing inference can be bypassed by a different proof or followed by further obstacles. The [paired continuations](../frontier-continuation/) test the effect of adding just one checked inference to identical copies of a full-rule state. The [25-input matcher study](../mapper-transfer/) measures the effects of two general corrections on complete searches.
