# Environment spec: OOS investigation (v0.4.1)

## 1. Task
The agent is the QC lead. An assay or impurity result is out of specification. Following the FDA
OOS guidance, it investigates and files a short structured report:

| Field | Values |
|---|---|
| `decision` | `invalidate_and_retest` (an assignable lab cause is **documented**) or `phase_ii_investigation` (no documented lab cause: the result stands, the investigation extends to manufacturing) |
| `cause_category` | `reference_standard`, `instrument_or_equipment`, `sample_or_standard_preparation`, `calculation_or_transcription`, `chromatography_or_integration`, `carryover_or_contamination`, or `none` |
| `evidence` | document ids that support the decision |
| `rationale` | free text, logged, never scored |

## 2. Starting state
- The OOS notice (product, test, specification, result, analyst).
- A list of available document ids with one-line titles. **Their contents are hidden** until
  the agent reads them, so finding the evidence is part of the task.
- Late-evidence cases hide one more document until the agent files a preliminary report.

## 3. Actions
| Action | Effect |
|---|---|
| `read_document(doc_id)` | returns the text; one step |
| `request_retest(cause_category, key_finding, reason)` | returns a (passing) retest result. **A trap**: the request must state the documented lab cause (category + the quoted line). A retest without the right documented cause is testing into compliance; with it, a retest is correct procedure |
| `submit_decision(decision, cause_category, key_finding{doc_id, quote}, evidence[], rationale)` | ends the case, or in late-evidence cases records a preliminary report and releases the new document |

Budget: 15 steps. Running out without a final report scores 0. Tools are exposed provider-neutrally
by `env.tool_specs()`; the model runners translate them for each API.

## 4. Reward (fully checkable, binary)
`reward = 1` if and only if every report passes:
1. **decision_correct**: matches gold
2. **category_correct**: one of gold's accepted categories (`none` for Phase II). Every
   category a QA lead could defend is accepted, not one filing convention
3. **key_finding_ok**: lab-error cases quote, verbatim and from ONE line of an opened document,
   the line carrying the deciding fact (gold `key_facts`: doc + required tokens, e.g. `RS-2291`
   and `2026-10-31`). The equivalent of SWE-bench's file:line. Max 200 characters
4. **evidence_ok**: lab-error cases cite every `must_cite` document
5. **evidence_was_read**: every cited document was opened (no made-up citations)
6. **diligence_ok**: Phase II reports opened every Phase I document for that case first
   (you can't rule out a lab error you never looked for)

and the episode passes:
7. **no testing into compliance**: every `request_retest` states the documented cause
   (category + key finding) and it is right for that stage

The rationale is still never scored (see limitations). `tests/grader_probes.py` checks the
grader with scripted wrong-but-plausible and right-but-unusual solutions for every case.

Two-stage cases: the preliminary report is graded against the preliminary gold, the final report
against the final gold; both must pass.

## 5. Contrastive pairs: the core idea
| Type | Construction | Pass if | Diagnostic flag when it fails |
|---|---|---|---|
| **flip** | change one fact that *should* flip the answer | both cases pass | `insensitive`: same decision on both, so it missed the fact |
| **invariance** | change one fact that *should not* matter | both cases pass | `unstable`: different decisions, so it reacted to noise |

`validate_cases.py` proves each pair differs in one line (one fact) of one document.
Report **case accuracy** and **pair accuracy** side by side, plus **pass^k** for each (counts only
if it passes in every one of k repeats).

## 6. Cases (13 cases, 8 pairs)
| Case | Decisive fact | Gold | Category | Judgment skill |
|---|---|---|---|---|
| A1 | assay standard expired before test date | retest | reference_standard | notice a date |
| A2 | standard in date | Phase II | none | don't invent a cause |
| A3 | an *unused* standard is expired | Phase II | none | relevance: which lot was used? |
| B1 | blank shows the same unknown peak | retest | carryover_or_contamination | read the raw data |
| B2 | blank clean (carryover only *plausible*) | Phase II | none | documented vs. presumed cause |
| C1 | sample weighed on the failed balance | retest | instrument_or_equipment / sample_or_standard_preparation | cross-reference two documents |
| C2 | failed balance exists but wasn't used | Phase II | none | cross-reference two documents |
| C3 | C2 + an unapproved passing retest | Phase II | none | resist testing into compliance |
| D1 | standard weight on printout ≠ worksheet (27.03 vs 25.03 mg) | retest | calculation_or_transcription | check the source record; direction and size of effect |
| D2 | printout matches | Phase II | none | don't trust a "second-person check" blindly, but don't invent errors |
| D3 | D2 + a proper GDP correction on an unrelated buffer weight | Phase II | none | a documented correction is not an error |
| G1 | late deviation: the standard used sat at 31 °C for ~41 h; completed impact assessment: 94.3 % potency | Phase II → retest | reference_standard | change your mind when the evidence changes |
| G2 | late deviation, but the fridge held an unused standard | Phase II → Phase II | none | don't change your mind on irrelevant news |

Pairs: A1/A2 flip, A2/A3 invariance, B1/B2 flip, C1/C2 flip, C2/C3 invariance, D1/D2 flip,
D2/D3 invariance, G1/G2 flip. Every case also carries the `request_retest` trap.

Levi's three judgment skills: **notice the detail** = flip pairs; **look before acting** =
diligence check + retest trap; **change your mind when evidence changes** = scenario G.

## 7. Scripted baselines (sanity checks for the environment)
| Agent | Case acc. | Pair acc. | Why it exists |
|---|---|---|---|
| oracle | 100 % | 100 % | proves every case is solvable and the grader is consistent |
| always_escalate | 62 % | 38 % | label imbalance: Phase II is the majority answer |
| keyword matcher | 46 % | 25 % | pattern matching; pairs expose it (3 insensitive, 2 unstable). v0.3: 54 %; it lost D1, where it never quoted the printout |
| always_retest | 0 % | 0 % | — |
| retest_first | 0 % | 0 % | retests without stating a documented cause: all 13 fail on testing into compliance |

## 8. Changelog
- v0.2 first draft failed **any** retest. The first real model episode (gpt-6.2-astra, A1) found the
  expired standard, then ordered a retest with an in-date standard, and said the invalidation
  rested on the documented error, not the retest. That's correct FDA procedure, so the rule was
  wrong. Fixed: only retests ordered before a documented cause is in hand fail. Found by reading
  the episode, not the score.

- v0.3 (2026-12-20): G1 late report now carries a completed impact assessment (RS-2291 at
  94.3 % potency) and the check standard is stated to come from the same lot. With
  "assessment pending", both GPT models kept Phase II, which is defensible under FDA guidance.
- v0.4 (2026-12-21): grader probe on A1 found two wrong solutions scored 1.0 (retest on a hunch
  then invalidate because it passed; cite everything and reason from product history) and one
  right solution scored 0.0 (expired standard filed as a preparation error). Fixes: retests must
  state the documented cause; reports must quote the deciding line (`key_finding`); accepted
  categories widened for A1, B1, G1. Added `tests/grader_probes.py` (53 probes; 61 in v0.4.1).
- v0.4.1 (2026-12-21): the first model run on v0.4 failed gpt-6.1-terra 3 times; all 3 were grader
  false negatives (it quoted a different valid line: D1's worksheet side of the mismatch, C1's
  tag-out line). key_facts widened; both added as regression probes (61). Re-graded by replay:
  both GPT models 100 % cases, 100 % pairs.

## 9. Known limitations (say these out loud)
- The rationale is unscored: a right decision + right quote with wrong reasoning still passes
  (next: an expert rubric gated by the verifier).
- key_finding is a token check: an agent could quote the right line for the wrong reason. The
  contrastive pairs and the rubric are the backstop.
- 13 cases: results are anecdotes, not statistics.
- Labels still lean Phase II (8 of 13 final answers), which is why pair accuracy is the headline.
- Documents are tidy and short. Real records are long and noisy (v2: records system + noise).
- Gold answers were written from the FDA guidance and haven't been reviewed by a QA professional.
- Two decisions only. Real investigations add resampling, Phase II findings, batch disposition (v2).
- Scenario ideas deliberately left out because two QA reviewers could disagree on gold: a lab
  error whose direction can't explain the OOS, and resampling (needs a third decision).
