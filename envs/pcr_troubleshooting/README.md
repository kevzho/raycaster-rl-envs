# PCR troubleshooting environment (v0.1): wet lab

The agent is the senior scientist in a molecular biology lab. A PCR failed or gave an
unexpected result. It opens the lab records (protocol, notebook entry, gel, reagent inventory,
thermocycler log, primer sheet) and picks the **one fix** most likely to make the repeat run
work, from a fixed menu. Same design as `envs/oos_investigation/`: hidden records, contrastive
pairs, a reward a computer can check.

| Part | Here |
|---|---|
| Task | pick one fix from 10 (lower/raise annealing, lengthen extension, replace master mix, add DMSO/betaine, adjust Mg2+, re-prepare template, redesign primers, fix contamination, no protocol change) |
| Starting state | the failure note plus 6 record ids whose contents are hidden |
| Actions | `read_document(doc_id)`, `submit_fix(fix, evidence, rationale)`; 12-step budget |
| Reward | 1 if the fix is right, the decisive record is cited, every cited record was read, and the gel (controls) was opened before deciding. Otherwise 0 |
| Pairs | **flip**: one fact changes, the right fix changes. **invariance**: an alarming but irrelevant fact changes, the fix must not. A pair passes only if both cases pass |

The domain rulebook (the role the FDA OOS guidance plays in the manufacturing env) is standard
PCR troubleshooting: what the positive control, no-template control and spike control rule in
or out; Taq extension ~1 kb/min; anneal ~3-5 C below the lower primer Tm, empirical gradients
beat calculated Tm; GC > ~65 % needs DMSO or betaine.

Full design: [`docs/ENV_SPEC.md`](docs/ENV_SPEC.md). Gold answers to review:
[`docs/GOLD_REVIEW.md`](docs/GOLD_REVIEW.md).

## Run
```bash
python3 validate_cases.py            # each pair differs in exactly one line
python3 run_eval.py --agent oracle   # sanity check: must be 100 %
python3 run_eval.py --agent keyword  # pattern-matcher baseline

pip install -r requirements.txt
source ../../.env                    # AZURE_OPENAI_ENDPOINT / AZURE_OPENAI_API_KEY
python3 run_eval.py --agent openai --model gpt-6.2-astra --effort high --repeats 3
```

## Baseline results (in `results/`)
| Agent | Case accuracy | Pair accuracy | Flags |
|---|---|---|---|
| oracle | 100 % | 100 % | none |
| keyword matcher | 45 % | 14 % | 3 insensitive, 2 unstable |
| always_reprepare_template (majority class) | 18 % | 14 % | 4 insensitive |

The keyword matcher reacts to surface red flags: a freeze-thawed master mix (P2, where the
positive control proves the mix works), a calculated-Tm rule (A2, where the gradient already
proved no temperature works), a "GC 77 %" line for a product that wasn't amplified (E1), a
freezer alarm in a freezer holding nothing used (A3), an overdue UV lamp when the NTC is clean (N3).

## Layout
```
pcr_env/          env.py (environment), grader.py (reward + pair scoring), cases/ (scenarios P, A, E, N)
agents/           baselines.py (scripted), openai_agent.py (shared model runner, identical across envs)
run_eval.py       run an agent on every case, save episodes + summary (means and pass^k) to results/
validate_cases.py check every pair is a clean one-fact manipulation
```
All labs, people, strains, plasmids, genes and primers are fictional.
