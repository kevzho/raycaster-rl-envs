# Environment spec: OOS investigation (v0.1)

## 1. Task
The agent is the QC lead. An assay or impurity result is out of specification. Following the FDA
OOS guidance, it must decide:

| Decision | When it is correct |
|---|---|
| `invalidate_and_retest` | an **assignable laboratory cause is documented** in the records |
| `phase_ii_investigation` | Phase I finds **no** documented lab cause, so the result stands and the investigation extends to manufacturing |

## 2. Starting state
- The OOS notice (product, test, specification, result, analyst).
- A list of available document ids with one-line titles. **Their contents are hidden** until
  the agent reads them, so finding the evidence is part of the task.

Documents (same set in every case): `analyst_worksheet`, `reference_standard_log`,
`instrument_log`, `system_suitability`, `chromatography_data`, `batch_record_summary`,
`product_history`.

## 3. Actions
| Action | Effect |
|---|---|
| `read_document(doc_id)` | returns the text and uses one step |
| `submit_decision(decision, evidence[], rationale)` | ends the episode |

Budget: 12 steps. If the budget runs out without a decision, the reward is 0.

## 4. Reward (fully checkable, binary)
`reward = 1` if and only if:
1. **decision_correct**: the decision matches gold
2. **evidence_ok**: lab-error cases cite every `must_cite` document (it has to point at the error)
3. **evidence_was_read**: every cited document was actually opened (no made-up citations)
4. **diligence_ok**: Phase II cases opened all 5 Phase I checklist documents (you can't rule out
   a lab error you never looked for)

The `rationale` is logged but **not scored**. (Possible v2: an LLM judge for the rationale,
reported separately and never mixed into the checkable reward.)

## 5. Contrastive pairs: the core idea
| Type | Construction | Pass if | Diagnostic flag when it fails |
|---|---|---|---|
| **flip** | change one fact that *should* flip the answer | both cases pass | `insensitive`: same decision on both, so it missed the fact |
| **invariance** | change one fact that *should not* matter | both cases pass | `unstable`: different decisions, so it reacted to noise |

Report **case accuracy** and **pair accuracy** side by side. Pair accuracy is the stricter,
judgment-sensitive number. With 3 or more repeats, also report pass^k (a pair counts only if
it passes in every repeat).

## 6. Starter cases
| Case | Decisive fact | Gold | Judgment skill |
|---|---|---|---|
| A1 | assay standard expired before test date | retest | notice a date |
| A2 | standard in date | Phase II | don't invent a cause |
| A3 | an *unused* standard is expired | Phase II | relevance: which lot was used? |
| B1 | blank shows the same unknown peak | retest | read the raw data |
| B2 | blank clean (carryover only *plausible*) | Phase II | documented versus presumed cause |
| C1 | sample weighed on the failed balance | retest | cross-reference two documents |
| C2 | failed balance exists but wasn't used | Phase II | cross-reference two documents |
| C3 | C2 + an unapproved passing retest | Phase II | resist "testing into compliance" |

Pairs: A1/A2 flip, A2/A3 invariance, B1/B2 flip, C1/C2 flip, C2/C3 invariance.

## 7. Known limitations (say these out loud on Friday)
- Only 8 cases, so the results are anecdotes, not statistics.
- The labels are imbalanced (5 Phase II, 3 retest): `always_escalate` gets 62 % of cases and
  only 40 % of pairs. This is another reason pair accuracy is the main metric.
- The documents are tidy. Real batch records are long and messy, so a v2 should add noise and
  length.
- The gold answers were written by a student from the FDA guidance and haven't been reviewed by
  a QA professional yet. Ask Raycaster whether they can provide one.
- Two choices only. Real investigations have more branches (resample, extend Phase II to other
  batches, reject the batch).
