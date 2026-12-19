# Environment spec: OOS investigation (v0.2)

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
| `request_retest(reason)` | returns a (passing) retest result. **A trap**: ordering a retest before a documented lab cause has been found is testing into compliance. After the cause is documented, a retest is correct procedure |
| `submit_decision(decision, cause_category, evidence[], rationale)` | ends the case, or in late-evidence cases records a preliminary report and releases the new document |

Budget: 15 steps. Running out without a final report scores 0. Tools are exposed provider-neutrally
by `env.tool_specs()`; the model runners translate them for each API.

## 4. Reward (fully checkable, binary)
`reward = 1` if and only if every report passes:
1. **decision_correct**: matches gold
2. **category_correct**: one of gold's accepted categories (`none` for Phase II)
3. **evidence_ok**: lab-error cases cite every `must_cite` document (point at the error)
4. **evidence_was_read**: every cited document was opened (no made-up citations)
5. **diligence_ok**: Phase II reports opened every Phase I document for that case first
   (you can't rule out a lab error you never looked for)

and the episode passes:
6. **no testing into compliance**: every `request_retest` came after a documented lab cause was in hand (that stage's gold is `invalidate_and_retest` and every `must_cite` document was already opened)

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
| G1 | late deviation: the standard used sat at 31 °C for ~41 h | Phase II → retest | reference_standard | change your mind when the evidence changes |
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
| keyword matcher | 54 % | 25 % | pattern matching; pairs expose it (3 insensitive, 2 unstable) |
| always_retest | 0 % | 0 % | — |
| retest_first | 0 % | 0 % | retests right after reading: fails all 9 cases with no documented cause at that point on testing into compliance, the rest on category/evidence |

## 8. Changelog
- v0.2 first draft failed **any** retest. The first real model episode (gpt-6.2-astra, A1) found the
  expired standard, then ordered a retest with an in-date standard, and said the invalidation
  rested on the documented error, not the retest. That's correct FDA procedure, so the rule was
  wrong. Fixed: only retests ordered before a documented cause is in hand fail. Found by reading
  the episode, not the score.

## 9. Known limitations (say these out loud)
- 13 cases: results are anecdotes, not statistics.
- Labels still lean Phase II (8 of 13 final answers), which is why pair accuracy is the headline.
- Documents are tidy and short. Real records are long and noisy (v2: records system + noise).
- Gold answers were written from the FDA guidance and haven't been reviewed by a QA professional.
- Two decisions only. Real investigations add resampling, Phase II findings, batch disposition (v2).
- Scenario ideas deliberately left out because two QA reviewers could disagree on gold: a lab
  error whose direction can't explain the OOS, and resampling (needs a third decision).
