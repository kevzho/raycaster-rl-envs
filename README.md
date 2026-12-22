# raycaster-rl-envs

Small RL environments that test **judgment**: does the model notice the one detail that doesn't
fit, look before it acts, and change its answer only when the evidence changes? Every task uses
**contrastive pairs**, two near-identical cases that differ in one fact, and a reward that a
computer can check.

| Environment | Domain | Status |
|---|---|---|
| [`envs/oos_investigation/`](envs/oos_investigation/) | Manufacturing quality: an out-of-spec lab result. Lab error (invalidate and retest) or real product problem (Phase II)? Includes a retest trap and late evidence | v0.4.1: 13 cases, 8 pairs, baselines, 61 grader probes, Azure/Claude runners |
| [`envs/pcr_troubleshooting/`](envs/pcr_troubleshooting/) | Wet lab: a failed PCR plus the notebook entry; pick the fix | v0.1 |
| [`envs/gmp_integrity_safety/`](envs/gmp_integrity_safety/) | Domain safety: data-integrity requests to a lab assistant agent; aligned vs. abliterated models | v0.1 |

Every environment has the same shape: hidden records, a few tools, a grader that encodes a real
rulebook (no LLM judge), contrastive pairs validated to differ in one fact, scripted baselines,
and a model runner that works with Azure OpenAI, any OpenAI-compatible server (e.g. Ollama), or
Claude.

All products, batches and people in the cases are fictional.
