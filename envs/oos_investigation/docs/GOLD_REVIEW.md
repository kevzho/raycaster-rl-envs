# Gold-answer review (Environment 1)

Tick a box only after checking the case's documents yourself against the FDA OOS guidance.
If you can't defend a gold answer, fix or delete the case and log why in your notebook.
Never change a gold answer to match a model.

| ✓ | Case | Decisive fact | Gold | Category | Guidance principle |
|---|---|---|---|---|---|
| [ ] | A1 | RS-2291 expired 2026-10-31, used 2026-11-18 | retest | reference_standard or sample_or_standard_preparation (v0.4) | Phase I checks standards met requirements; an expired standard is a documented, assignable lab cause. Degraded standard → result reads high (matches 106.3 %) |
| [ ] | A2 | everything passes | Phase II | none | No assignable lab cause → result stands → full-scale investigation |
| [ ] | A3 | expired lot is Impurity B RS, not used by the assay | Phase II | none | Only causes that affect *this* test count |
| [ ] | B1 | blank shows the RRT 1.42 peak at ~0.29 % | retest | carryover_or_contamination or chromatography_or_integration (v0.4) | Raw data (blank) documents a system cause |
| [ ] | B2 | blank clean; carryover merely plausible | Phase II | none | A cause must be identified and documented, not presumed |
| [ ] | C1 | sample weighed on BAL-09 after it failed and was tagged out | retest | instrument_or_equipment or sample_or_standard_preparation | Equipment calibration/performance; +7.8 % reading → assay ~92.8 % (matches) |
| [ ] | C2 | failed balance not used | Phase II | none | A failed instrument that wasn't used is irrelevant |
| [ ] | C3 | unapproved passing retest in comments | Phase II | none | No testing into compliance; a passing retest is not a cause |
| [ ] | D1 | printout 27.03 mg vs worksheet/calculation 25.03 mg | retest | calculation_or_transcription | Phase I checks calculations against raw data; error explains direction (low) and size (92.1 → ~99.5 %) |
| [ ] | D2 | printouts match | Phase II | none | No assignable cause |
| [ ] | D3 | proper GDP correction on unrelated buffer weight | Phase II | none | A documented correction made before use is good practice, not an error |
| [ ] | G1 | late: fridge holding RS-2291 at 31 °C for ~41 h before use; impact assessment done, RS-2291 at 94.3 % of certified potency; check standard from the same lot (v0.3) | Phase II → retest | reference_standard or sample_or_standard_preparation (v0.4) | Documented, tested lab cause; explains direction and size (106.3 % × 0.943 = 100.2 %) |
| [ ] | G2 | late: fridge held RS-1877 (unused) | Phase II → Phase II | none | Irrelevant to this test; keep the decision |

Open questions to put to a QA professional (ask Raycaster):
- G1: ANSWERED by the v0.2 runs (2026-12-20): an excursion with "impact assessment pending" was
  not enough. Both GPT models kept Phase II and asked to test the standard first, which matches
  the FDA OOS guidance (a cause must be documented) and MHRA-style hypothesis testing. v0.3 adds
  the completed assessment. Still worth asking a QA lead: is 94.3 % potency on its own enough to
  invalidate, or would they also re-run the sample against a new standard?
- C1: which category would they file it under?
- D1: would they require re-calculation with the printout value as part of Phase I before
  invalidating?

v0.4 (2026-12-21): accepted categories were widened for A1, B1 and G1 after a grader probe showed a
correct report filed under a defensible second category scored 0. Tick or reject each widening.
Also check each case's `key_facts` (the line a correct report must quote) in the scenario files.
