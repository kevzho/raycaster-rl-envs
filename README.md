# Raycaster project: RL environments that test judgment

Tasks that check whether a model notices the one detail that doesn't fit, looks before it acts,
and changes its answer only when the evidence changes. Each task pairs two near-identical cases
(**contrastive pairs**) and uses a reward that a computer can check.

| Folder | Project (from the menu) | Status |
|---|---|---|
| [`task_1/`](task_1/) | **Priority:** a verifiable-reward RL environment for manufacturing quality (lab error or real product problem, for an out-of-spec result) | Working v0.1: 8 cases, 5 pairs, baselines |
| `task_2/` | Domains where correctness checks itself (a CTF-style security task, or flagging problems in finance filings) | Not started |
| `task_3/` | Stretch: claims checked against a public source (WHO TB data, PubChem, ClinicalTrials.gov) | Not started |
| `task_4/` | Just for fun: astrology (plausible but wrong claims) | Not started |

Start with [`task_1/README.md`](task_1/README.md).

All products, batches and people in the cases are fictional.
