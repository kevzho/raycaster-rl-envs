# raycaster-rl-envs

Small RL environments that test **judgment**: does the model notice the one detail that doesn't
fit, look before it acts, and change its answer only when the evidence changes? Every task uses
**contrastive pairs**, two near-identical cases that differ in one fact, and a reward that a
computer can check.

| Environment | Domain | Status |
|---|---|---|
| [`envs/oos_investigation/`](envs/oos_investigation/) | Manufacturing quality: an out-of-spec lab result. Is it a lab error (retest) or a real product problem (open a Phase II investigation)? | v0.1: 8 cases, 5 pairs, baselines, Claude runner |

All products, batches and people in the cases are fictional.
