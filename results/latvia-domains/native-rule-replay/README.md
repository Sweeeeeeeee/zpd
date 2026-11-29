# Does narrowing the archived solver's rule search recover a proof?

The original Python engine was run on 42 previously unsuccessful contest IDs for which a later native solution exists. Thirty used their frozen root. Twelve received the same auxiliary construction as their known native solution. Each input was run with the original full rule set, then compared with the subset of those rules cited in the native solution. Run order was alternated. Both arms had 60 seconds after loading and a 2,048 MiB process-tree limit. [Protocol](protocol.md) · [Paired outcomes and record hashes](summary.json)

| Original Python outcome | Full rules | Restricted rules |
|---|---:|---:|
| Returned a transcript | 0 | 2 |
| Exhausted deduction | 1 | 11 |
| Reached the time limit | 34 | 15 |
| Line-merge exception | 7 | 14 |
| Total | 42 | 42 |

Two restricted runs returned a transcript, and both repeats reproduced the respective transcript byte for byte. One was the 2001–02 national grade 12 problem 4 on the original points. The other was the additional 1992–93 national grade 11 problem 1 with its supplied circumcenter. Their matched full-rule arms both timed out. These results show that the historical implementation could complete each particular input within the budget after narrowing its search. Selecting a rule subset from an existing solution uses information that was unavailable to the original solver. [Grade 12 measurements](records/latvia/national/2001-02_52/grade12/p4/) · [Circumcenter measurements](records/latvia/national/1992-93_43/extra/grade11/p1/)

The longer-budget and exception-repair trials use prespecified subsets of these 42 pairs. [Follow-up protocol](../native-rule-followup/protocol.md)
