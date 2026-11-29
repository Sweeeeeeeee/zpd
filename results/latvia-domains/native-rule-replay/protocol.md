# Historical Python replay of native proof rule labels

Include all 30 original nonwinning contest entries with a stock native proof at the root and all twelve additional entries with a previously recorded native construction proof. Use the archived selected construction in the latter group. The pentagon has a separate algebraic certificate and no recorded native deduction transcript. Two IDs repeat the same root problem.

Run the original Python solver with its full domain and with only the full-domain rule IDs cited in the native transcript. Retain the original domain order, algebraic reasoning, drawing seed zero, 60 seconds and 2048 MiB per solve. Keep auxiliary search disabled. The rule selection uses the answer transcript and measures a diagnostic intervention. A positive replay indicates that narrowing the historical rule search can suffice on that input. A timeout censors the outcome. An absent native rule, a saturation, or differing transcripts alone cannot identify a necessary missing premise.

Split the 42 sorted IDs across two single-threaded processes pinned to CPUs 1 and 3 at nice 10. Alternate which configuration runs first across IDs. Save every complete returned measurement, full transcript if any, selected rules, source record hashes and original solver identity. Repeat each newly successful restricted run once.
