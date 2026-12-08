# OOS investigation environment (v0.1)

The agent is a pharmaceutical QC lead. A lab result is out of specification (OOS). Following FDA
guidance on OOS investigations, it opens records and decides one of two things. Either a lab
error is **documented**, so the result is invalidated and the sample retested. Or no lab cause
is found, so the result stands and a **Phase II** investigation of manufacturing begins.

| Part | Here |
|---|---|
| Task | decide `invalidate_and_retest` or `phase_ii_investigation` |
| Starting state | the OOS notice plus 7 document ids whose contents are hidden |
| Actions | `read_document(doc_id)`, `submit_decision(decision, evidence, rationale)`; 12-step budget |
| Reward | 1 if the decision is right, the decisive document is cited, every cited document was read, and (for Phase II) all Phase I checks were opened. Otherwise 0. |
| Pairs | **flip**: one fact changes, the right call flips. **invariance**: an irrelevant fact changes, the call must not. A pair passes only if both cases pass. |

Full design: [`docs/ENV_SPEC.md`](docs/ENV_SPEC.md). How to add cases:
[`docs/CASE_AUTHORING.md`](docs/CASE_AUTHORING.md).

## Run
```bash
python3 validate_cases.py            # each pair differs in exactly one fact
python3 run_eval.py --agent oracle   # sanity check: must be 100 %
python3 run_eval.py --agent keyword  # pattern-matcher baseline

pip install -r requirements.txt
ant auth login                       # or set ANTHROPIC_API_KEY
python3 run_eval.py --agent claude --repeats 3
```

## Baseline results (in `results/`)
| Agent | Case accuracy | Pair accuracy |
|---|---|---|
| oracle | 100 % | 100 % |
| always_escalate | 62 % | 40 % |
| keyword matcher | 62 % | 40 % (1 insensitive, 1 unstable) |
| always_retest | 0 % | 0 % |

The keyword matcher calls "lab error" whenever it sees any red flag. It reacts to an expired
standard that the test never used (A3) and to a failed balance that never weighed the sample
(C2). Its case accuracy looks fine; the pairs are what expose it.

## Layout
```
oos_env/          env.py (the environment), grader.py (reward + pair scoring), cases/ (scenarios A–C)
agents/           baselines.py (scripted), claude_agent.py (Claude via tool use)
run_eval.py       run an agent on every case, save episodes to results/
validate_cases.py check that every pair is a clean one-fact manipulation
```
