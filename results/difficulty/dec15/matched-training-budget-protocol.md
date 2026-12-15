# Same-seed training-budget check

The earlier 3,000- versus 10,000-update comparison used different training seeds at the two budgets. Reuse the two completed 10,000-update seed-641 checkpoints for standard Medium and Medium SwiGLU. Train the same architectures at 3,000 updates on the same Windows GPU slot, at seed 641, BF16, microbatch 4 and effective batch size 64. Use each run's validation-selected checkpoint and the same figure-disjoint, 1,983-row test with beam width four and a 64-token cap.

The shorter training uses its own learning-rate schedule and checkpoint selection window. This compares two complete training regimens with a common seed. It does not compare the 3,000- and 10,000-update snapshots of one uninterrupted trajectory.

For each budget, report exact-match hits by architecture and by reference size. For the interaction, subtract the 10,000-update SwiGLU-minus-Medium difference from the 3,000-update difference. Compute this per row before resampling normalized figures. Report a 95% interval conditional on these checkpoints. This one matched seed cannot estimate a general effect of training duration. Add a second predefined seed, 640, if the first pair completes and the 3,000-update comparison can still finish inside the session.
