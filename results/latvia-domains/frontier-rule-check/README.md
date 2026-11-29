# Could the Python matcher generate the first missing native inference?

A prior experiment identified a missing inference on 37 of 42 known native proofs. For each of these 37 inputs, we repeated the historical search, enumerated substitutions of the points cited at that step and checked the declared premises against the resulting Python state. We also asked the ordinary Python matcher for conclusions of the same rule. [Selection and protocol](protocol.md) · [Results and hashes for all 37 cases](summary.json)

| Result on that native step | Cases |
|---|---:|
| An explicit substitution passed the premise checks. The ordinary matcher returned the target | 13 |
| An explicit substitution passed. The ordinary matcher returned normally without the target | 18 |
| An explicit substitution passed. The ordinary matcher check could not be resolved within the test | 5 |
| No substitution on the cited points passed all premise checks | 1 |

For 1977–78 national grade 8 P3, the closest assignment lacked a required parallel relation. The search covered the points cited in the native step. Other substitutions or different proofs can use other points. For 1988–89 national grade 8 P3, the declared premise for the midpoint ratio passed. The ordinary matcher returned no such ratio. Separate matched experiments test the effect of preserving the literal one half in the substitution. [Missing parallel premise](records/latvia/national/1977-78_28/grade08/p3.json) · [Midpoint witness](records/latvia/national/1988-89_39/grade08/p3.json) · [Matched tests of two mapper changes](../mapper-transfer/)

The explicit check evaluates stated rule premises. Python also restricts how it enumerates point assignments and represents known predicates in its indices. A difference in the two outputs can arise from those restrictions. Testing an externally supplied assignment through the ordinary rule application is a separate measurement. [Supplied-substitution study](../explicit-rule-witnesses/)
