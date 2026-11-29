# Six timeouts during proof extraction

In six cases the historical Python engine reached its goals during a full-rule replay, while its standard pipeline still returned a 60 s timeout. Stage-specific timestamps on a fresh run place **all six timeouts inside proof dependency extraction**. The ordinary worker began with the same problem and budget. Instrumentation surrounded its existing methods and retained its external watchdog. [Selection and protocol](protocol.md) · [Input-state study](../native-trace-frontier/)

| Contest entry | Time inside deduction before it reported success | Self-referencing justifications in a separate replay | All goals restored from the graph and verified algebra |
|---|---:|---:|---|
| National 1998–99, grade 9 P2 | 19.65 s | 1 | Yes |
| National 2020–21, grade 9 P4 | 11.07 s | 6 | Source geometry required |
| Regional 1997–98, grade 11 P3 | 35.57 s | 3 | Yes |
| School 1993–94, grade 11 P1 | 3.00 s | 1 | Yes |
| School 1999–2000, grade 9 P4 | 36.03 s | 6 | Source geometry required |
| School 2015–16, grade 7 P2 | 0.05 s | 1 | Source geometry required |

Every original worker entered the dependency extractor and failed to return within the remaining search budget. In a separate traversal of the same six cases, following each distinct goal ancestor only once revealed 18 self-references. The standard traversal repeatedly pushes unresolved premises, including an active predicate when it cites itself. The six ordinary returned measurements still count as historical timeouts. Three of the new acyclic derivations and three source-geometric supplements are available for inspection. [Six timed worker records](records/) · [Reachable dependency graphs](../historical-trace-cycles/) · [New derivations](../historical-trace-restoration/)
