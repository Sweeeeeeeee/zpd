# Microbatch follow-up on one Windows GPU slot

The two completed 10,000-update Medium SwiGLU pairs at microbatches two and eight used effective batch size 64. Both were substantially faster at eight on the same GPU slot. Reuse the already-trained third seed, 842, to check that observation with the same held-out evaluation. Include one intermediate microbatch-four training at seed 842 to compare the middle setting without rerunning the endpoint trainings.

Keep the profile, seed, BF16, effective batch size, update target, split, and decoder settings fixed within seed 842. Use recorded training-session time only when the log starts at the first scheduled evaluation, reaches the full update cap, and shows no elapsed-time reset. Report the held-out exact matches overall and by reference size. These results concern one device and the observed training settings.
