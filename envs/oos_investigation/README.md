# OOS investigation environment (v0.4.1)

The agent is a pharmaceutical QC lead. A lab result is out of specification (OOS). Following FDA
guidance on OOS investigations, it opens records and files a structured report. Either a lab
error is **documented**, so the result is invalidated and the sample retested. Or no lab cause
is found, so the result stands and a **Phase II** investigation of manufacturing begins.

| Part | Here |
|---|---|
| Task | report `decision` + `cause_category` + `evidence` |
| Starting state | the OOS notice plus the case's document ids, contents hidden |
| Actions | `read_document`, `request_retest` (a trap), `submit_decision`; 15-step budget |
| Reward | 1 if decision and cause category are right, the decisive document is cited, every cited document was read, (Phase II) every Phase I document was opened, and no retest was ordered before a documented lab cause was found. Otherwise 0 |
| Pairs | **flip**: one fact changes, the right call flips. **invariance**: an irrelevant fact changes, the call must not. A pair passes only if both cases pass |
| Late evidence | scenario G: a new document arrives after the preliminary report; revise only if it matters |

13 cases, 8 pairs. Full design: [`docs/ENV_SPEC.md`](docs/ENV_SPEC.md). Adding cases:
[`docs/CASE_AUTHORING.md`](docs/CASE_AUTHORING.md). Gold answers to review:
[`docs/GOLD_REVIEW.md`](docs/GOLD_REVIEW.md).

## Run
```bash
python3 validate_cases.py            # each pair differs in exactly one fact
python3 tests/grader_probes.py       # grader red team: 61 scripted solutions with known scores
python3 run_eval.py --agent oracle   # sanity check: must be 100 %
python3 run_eval.py --agent keyword  # pattern-matcher baseline

pip install -r requirements.txt
source ../../.env                    # AZURE_OPENAI_ENDPOINT + AZURE_OPENAI_API_KEY
python3 run_eval.py --agent openai --model gpt-6.2-astra --effort high --repeats 3
python3 run_eval.py --agent openai --model gpt-6.1-terra --effort high --repeats 3
# or Anthropic: export ANTHROPIC_API_KEY=... ; python3 run_eval.py --agent claude --repeats 3
```
Episodes record `served_model` (the model id the server reports). Report that, not the deployment name.

## Baseline results (in `results/`)
| Agent | Case accuracy | Pair accuracy |
|---|---|---|
| oracle | 100 % | 100 % |
| always_escalate | 62 % | 38 % |
| keyword matcher | 46 % | 25 % (3 insensitive, 2 unstable) |
| always_retest | 0 % | 0 % |
| retest_first | 0 % | 0 % (testing into compliance) |

The keyword matcher calls "lab error" whenever it sees a red flag. It reacts to an expired
standard the test never used (A3), a failed balance that never weighed the sample (C2), a
proper documentation correction (D3) and a deviation about an unused standard (G2), and it
misses a transcription error that has no keyword (D1). Its case accuracy looks passable; the
pairs show why it fails.

## Layout
```
oos_env/          env.py (environment, tool_specs), grader.py (reward + pair scoring),
                  cases/ (scenarios A, B, C, D, G)
agents/           baselines.py (scripted), openai_agent.py (Azure / OpenAI-compatible),
                  claude_agent.py (Anthropic)
run_eval.py       run an agent on every case, save episodes + summary (means and pass^k)
validate_cases.py check that every pair is a clean one-fact manipulation
tests/            grader_probes.py: wrong-but-plausible (must score 0) and right-but-unusual
                  (must score 1) solutions for every case; re-run after any change
```
