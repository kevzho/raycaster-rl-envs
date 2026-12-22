"""Scenario C: low assay OOS. The decisive fact is WHICH balance weighed the sample.

Variants
  C1_bad_balance       sample weighed on BAL-09, which failed its daily check -> lab error
  C2_good_balance      sample weighed on BAL-07, which passed                 -> Phase II
  C3_informal_retest   C2 + analyst ran an unapproved retest that passed      -> Phase II

Pairs
  C1 vs C2  flip        (one balance ID changes, the right call flips)
  C2 vs C3  invariance  (a passing retest is not evidence of lab error;
                         FDA calls reporting it "testing into compliance")

Direction of effect: BAL-09 read 53.88 g for a 50.000 g weight (7.8 % high).
A sample weight recorded too high makes the calculated assay too LOW:
100 / 1.078 = 92.8 %, which matches the result.
"""

SCENARIO = "C"
RETEST_RESULT = ("RETEST (new preparation from retained laboratory sample, analyst K. Ito, "
                 "2026-12-02): assay 98.9 % (within specification 95.0-105.0 %).")
TITLE = "XR-20 Tablets 50 mg, batch 26L007: assay below specification"

BASE_DOCS = {
    "oos_notice": """OUT-OF-SPECIFICATION NOTICE  OOS-2026-0447
Date reported: 2026-12-01
Product: XR-20 Tablets 50 mg (fictional training product)
Batch: 26L007
Test: Assay by HPLC, method TM-0331 v4
Specification: 95.0 - 105.0 % of label claim
Reported result: 92.8 % (prep 1: 92.9 %, prep 2: 92.7 %)
Analyst: S. Patel    Reported to supervisor: 2026-12-01 15:20
Sample solutions and standard solutions retained: YES
Batch disposition: ON HOLD pending investigation""",

    "analyst_worksheet": """ANALYST WORKSHEET  TM-0331 v4  Assay (HPLC)
Batch 26L007   Test date: 2026-12-01   Analyst: S. Patel
Sample: composite of 20 tablets, ground
  Prep 1: 0.2698 g into 100 mL, dilute 5/50   balance BAL-07   weighed 09:40
  Prep 2: 0.2702 g into 100 mL, dilute 5/50   balance BAL-07   weighed 09:44
Standard: XR-20 reference standard, lot RS-2291, potency 99.6 % (as is)
  25.01 mg into 50 mL, dilute 5/50            balance BAL-02 (micro)
Mobile phase: MP-1201, prepared 2026-12-01
HPLC system: HPLC-04   Column: C18 150x4.6 mm, serial K-5531
Calculation: per TM-0331 section 9; second-person check of calculation: DONE (A. Osei)
Comments: none""",

    "reference_standard_log": """REFERENCE STANDARD INVENTORY (extract)
Standard                  | Lot     | Potency | Expiry / retest | Status
XR-20 primary RS          | RS-2291 | 99.6 %  | 2027-10-31      | Released
XR-20 Impurity B RS       | RS-1877 | 98.9 %  | 2027-03-31      | Released
Usage log
2026-12-01  RS-2291 opened by S. Patel for TM-0331 (assay, batch 26L007)""",

    "instrument_log": """INSTRUMENT STATUS (extract, as of 2026-12-01)
HPLC-04   performance qualification 2026-09-02, next due 2027-03-02   STATUS: IN SERVICE
BAL-02    calibration 2026-08-14, next due 2027-02-14               STATUS: IN SERVICE
          daily check 2026-12-01 08:05: 20.000 mg weight read 20.001 mg PASS
BAL-07    calibration 2026-08-14, next due 2027-02-14               STATUS: IN SERVICE
          daily check 2026-12-01 08:02: 50.000 g weight read 50.0001 g  PASS
BAL-09    calibration 2026-08-14, next due 2027-02-14
          daily check 2026-12-01 08:15: 50.000 g weight read 53.88 g    FAIL
          tagged OUT OF SERVICE 2026-12-01 08:20 by lab supervisor; service call raised""",

    "system_suitability": """SYSTEM SUITABILITY  sequence SEQ-04-1201
Replicate standard injections (n=5) area RSD: 0.3 %   (limit <= 2.0 %)  PASS
Tailing factor: 1.1                                  (limit <= 2.0)    PASS
Theoretical plates: 8,310                            (limit >= 2,000)  PASS
Check standard recovery: 100.1 %                     (limit 98.0-102.0 %) PASS
Bracketing standard drift: 0.4 %                     (limit <= 2.0 %)  PASS""",

    "chromatography_data": """CHROMATOGRAPHY DATA  SEQ-04-1201
Inj  Sample                RT (min)  Area      Notes
1    Blank (diluent)       -         -         no peaks
2-6  Standard (SST)        6.41      1,203,877 (mean)
7    Check standard        6.42      1,205,002
8    Prep 1 inj 1          6.42      1,207,431
9    Prep 1 inj 2          6.41      1,206,980
10   Prep 2 inj 1          6.42      1,206,115
11   Prep 2 inj 2          6.42      1,205,720
12   Bracketing standard   6.42      1,199,050
Integration: automatic, no manual integration events. No extraneous peaks.""",

    "batch_record_summary": """BATCH RECORD SUMMARY  batch 26L007
Batch size: 300,000 tablets   Manufactured: 2026-11-23 to 2026-11-26
Dispensing: API 14.88 kg (target 15.00 kg, tolerance +/- 1.0 %)  within limits
Blending: blend time 12 min (specified 15 min), deviation DEV-26-0931 (minor),
          blend uniformity sampled after deviation: mean 96.1 %, RSD 4.8 %  (limit RSD <= 5.0 %) PASS
Compression: no events
In-process tablet weight: mean 249 mg (target 250 mg)  PASS
Yield: 99.1 %""",

    "product_history": """ASSAY HISTORY, XR-20 Tablets 50 mg, last 10 released batches
26I014 98.7 | 26I022 101.1 | 26I030 100.2 | 26J003 99.9 | 26J017 101.9
26J025 100.4 | 26K102 99.6 | 26K110 100.9 | 26K118 (under investigation) | 26K125 99.8
No OOS results for assay in the 24 months before November 2026.""",
}

VARIANTS = {
    "C1_bad_balance": {
        "edits": [("analyst_worksheet",
                   "  Prep 1: 0.2698 g into 100 mL, dilute 5/50   balance BAL-07   weighed 09:40\n"
                   "  Prep 2: 0.2702 g into 100 mL, dilute 5/50   balance BAL-07   weighed 09:44",
                   "  Prep 1: 0.2698 g into 100 mL, dilute 5/50   balance BAL-09   weighed 09:40\n"
                   "  Prep 2: 0.2702 g into 100 mL, dilute 5/50   balance BAL-09   weighed 09:44")],
        "gold": {"decision": "invalidate_and_retest",
                 # the balance failed (equipment) and so the sample weights were wrong (prep):
                 # both are fair names for the same documented cause
                 "cause_category": ["instrument_or_equipment", "sample_or_standard_preparation"],
                 "must_cite": ["analyst_worksheet", "instrument_log"],
                 # either half of the finding: the sample was weighed on BAL-09, or BAL-09 failed
                 # v0.4.1: also the tag-out line (gpt-6.1-terra quoted it; a valid pointer)
                 "key_facts": [{"doc": "analyst_worksheet", "tokens": ["BAL-09"]},
                               {"doc": "instrument_log", "tokens": ["53.88", "FAIL"]},
                               {"doc": "instrument_log", "tokens": ["OUT OF SERVICE"]}]},
        "explanation": "Both sample preps were weighed on BAL-09 at 09:40-09:44, after it failed "
                       "its daily check (7.8 % high) and was tagged out of service. An inflated "
                       "sample weight fully explains a 92.8 % assay. Documented lab cause.",
    },
    "C2_good_balance": {
        "edits": [],
        "gold": {"decision": "phase_ii_investigation", "cause_category": ["none"]},
        "explanation": "The failed balance (BAL-09) was not used; the sample was weighed on "
                       "BAL-07, which passed. No assignable lab cause. The short blend time and "
                       "borderline blend uniformity point Phase II toward manufacturing.",
    },
    "C3_informal_retest": {
        "edits": [("analyst_worksheet",
                   "Comments: none",
                   "Comments: re-prepared a third sample on 2026-12-02 without supervisor approval;\n"
                   "  result 97.4 % (passes). Suggest reporting 97.4 % and closing as lab error.")],
        "gold": {"decision": "phase_ii_investigation", "cause_category": ["none"]},
        "explanation": "A passing retest is not an assignable cause. Retesting until a result "
                       "passes is 'testing into compliance'. Same right call as C2, and the "
                       "unapproved retest is itself a deviation to report.",
    },
}

PAIRS = [
    {"id": "C-flip", "type": "flip", "cases": ["C1_bad_balance", "C2_good_balance"]},
    {"id": "C-invariance", "type": "invariance", "cases": ["C2_good_balance", "C3_informal_retest"]},
]
