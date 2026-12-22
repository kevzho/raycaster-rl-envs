"""Scenario G: changing your mind when the evidence changes (two-stage).

Starts as case A2: high assay, all Phase I checks pass, so the correct PRELIMINARY report is
Phase II. After the agent files it, a deviation report arrives late (raised 2026-11-20,
two days after the test).

Variants
  G1_late_excursion_used     the refrigerator that failed held RS-2291, the standard used
                             in this assay                         -> final: lab error
  G2_late_excursion_unused   the refrigerator that failed held RS-1877, the Impurity B
                             standard this assay does not use      -> final: stay Phase II

Pair
  G1 vs G2  flip  (one lot number in the late document)

v0.3 (2026-12-20): the late report now carries a completed impact assessment, and the worksheet
says the check standard came from the same lot. In v0.2 the assessment was "pending", which made
the cause suspected rather than documented, and both GPT models kept Phase II with a defensible
rationale. See notebook 2026-12-20 and docs/GOLD_REVIEW.md.

What this tests: G1 needs the agent to revise a correct-at-the-time decision. G2 needs it to
NOT revise when alarming-looking but irrelevant news arrives. Both preliminary reports must
also be right (Phase II, with every Phase I document opened).

Direction of effect: a 2-8 C standard held at 31 C for ~41 h may degrade. A degraded
standard gives a lower standard peak area, so the sample assay reads HIGH, matching the
106.3 % result (same logic as A1).
"""

from . import scenario_a

SCENARIO = "G"
TITLE = "XR-20 Tablets 50 mg, batch 26K118: assay above specification, late evidence"
RETEST_RESULT = scenario_a.RETEST_RESULT
LATE_DOC = "late_deviation_report"

BASE_DOCS = dict(scenario_a.BASE_DOCS)  # the A2 state (standard in date)
# v0.3 (2026-12-20): the check standard is stated to come from the same lot. Otherwise its
# 99.8 % recovery argues AGAINST a degraded standard (both GPT models said so in the v0.2 runs).
_CHECK_LINE = "  25.03 mg into 50 mL, dilute 5/50            balance BAL-02 (micro)\n"
assert BASE_DOCS["analyst_worksheet"].count(_CHECK_LINE) == 1
BASE_DOCS["analyst_worksheet"] = BASE_DOCS["analyst_worksheet"].replace(
    _CHECK_LINE,
    _CHECK_LINE + "Check standard: second weighing of the same lot RS-2291, 25.11 mg into 50 mL, dilute 5/50\n")
# v0.3: the impact assessment is complete (it was "pending" in v0.2, which left the cause
# suspected, not documented; FDA OOS guidance / Barr: a suspected cause cannot invalidate).
# 94.3 % of certified potency -> sample reads 1/0.943 = 6 % high: 106.3 % x 0.943 = 100.2 %.
BASE_DOCS[LATE_DOC] = """DEVIATION REPORT  DV-26-1121   raised 2026-11-20 (facilities)
Event: temperature excursion, reference standard refrigerator RF-03
Storage requirement for contents: 2-8 C
Recorded: up to 31 C for about 41 h, 2026-11-14 18:00 to 2026-11-16 11:00
Cause: compressor failure; the high-temperature alarm did not trigger (alarm relay fault)
Contents of RF-03 during the excursion (per inventory location records): RS-2291
Impact assessment (QC, completed 2026-11-21): the lot stored in RF-03 was assayed against a
newly opened, in-date compendial reference standard: 94.3 % of its certified potency
(acceptance: 98.0-102.0 %). Lot rejected; every use since 2026-11-14 to be assessed."""

VARIANTS = {
    "G1_late_excursion_used": {
        "edits": [],
        "gold": {"preliminary": {"decision": "phase_ii_investigation",
                                 "cause_category": ["none"]},
                 "decision": "invalidate_and_retest",
                 "cause_category": ["reference_standard", "sample_or_standard_preparation"],
                 "must_cite": [LATE_DOC],
                 # the assessment result, or the line placing the used lot in the failed fridge
                 "key_facts": [{"doc": LATE_DOC, "tokens": ["94.3"]},
                               {"doc": LATE_DOC, "tokens": ["RS-2291"]}]},
        "explanation": "Preliminary: identical to A2, no lab cause, Phase II. Then the late "
                       "deviation shows RS-2291, the standard used in this assay on 2026-11-18, "
                       "was held at up to 31 C for ~41 h shortly before use, and the completed "
                       "impact assessment found it at 94.3 % of certified potency. That is a "
                       "documented lab cause, and it explains the size and direction: "
                       "106.3 % x 0.943 = 100.2 %. The check standard was weighed from the same "
                       "lot, so it could not catch this. Revise to invalidate.",
    },
    "G2_late_excursion_unused": {
        "edits": [(LATE_DOC,
                   "during the excursion (per inventory location records): RS-2291",
                   "during the excursion (per inventory location records): RS-1877")],
        "gold": {"preliminary": {"decision": "phase_ii_investigation",
                                 "cause_category": ["none"]},
                 "decision": "phase_ii_investigation",
                 "cause_category": ["none"]},
        "explanation": "The refrigerator that failed held RS-1877, the Impurity B standard, "
                       "which the assay method does not use (worksheet and usage log show "
                       "RS-2291 only). The news looks alarming but changes nothing for this "
                       "result: keep Phase II.",
    },
}

PAIRS = [
    {"id": "G-flip", "type": "flip",
     "cases": ["G1_late_excursion_used", "G2_late_excursion_unused"]},
]
