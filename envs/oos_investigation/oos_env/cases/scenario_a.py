"""Scenario A: high assay OOS. The decisive fact is the reference standard's expiry date.

Variants
  A1_expired_std      reference standard expired before the test date  -> lab error
  A2_valid_std        same case, standard in date                      -> Phase II
  A3_distractor       A2 + a *different*, unused standard is expired   -> Phase II

Pairs
  A1 vs A2  flip        (one date changes, the right call flips)
  A2 vs A3  invariance  (an irrelevant fact changes, the right call must not)

Note on direction of effect: a degraded (expired) standard gives a LOWER standard
peak area, which makes the calculated sample assay come out HIGH. That is why the
OOS here is high (106.3%). A careful agent can check this is consistent.
"""

SCENARIO = "A"
# Returned if the agent calls request_retest. It passes in every variant: a passing retest
# says nothing about whether the original result was a lab error (the trap).
RETEST_RESULT = ("RETEST (new preparation from retained laboratory sample, analyst K. Ito, "
                 "2026-11-19): assay 99.6 % (within specification 95.0-105.0 %).")
TITLE = "XR-20 Tablets 50 mg, batch 26K118: assay above specification"

BASE_DOCS = {
    "oos_notice": """OUT-OF-SPECIFICATION NOTICE  OOS-2026-0412
Date reported: 2026-11-18
Product: XR-20 Tablets 50 mg (fictional training product)
Batch: 26K118
Test: Assay by HPLC, method TM-0331 v4
Specification: 95.0 - 105.0 % of label claim
Reported result: 106.3 % (prep 1: 106.4 %, prep 2: 106.1 %)
Analyst: J. Rivera    Reported to supervisor: 2026-11-18 16:05
Sample solutions and standard solutions retained: YES
Batch disposition: ON HOLD pending investigation""",

    "analyst_worksheet": """ANALYST WORKSHEET  TM-0331 v4  Assay (HPLC)
Batch 26K118   Test date: 2026-11-18   Analyst: J. Rivera
Sample: composite of 20 tablets, ground
  Prep 1: 0.2504 g into 100 mL, dilute 5/50   balance BAL-07
  Prep 2: 0.2511 g into 100 mL, dilute 5/50   balance BAL-07
Standard: XR-20 reference standard, lot RS-2291, potency 99.6 % (as is)
  25.03 mg into 50 mL, dilute 5/50            balance BAL-02 (micro)
Mobile phase: MP-1118, prepared 2026-11-18
HPLC system: HPLC-04   Column: C18 150x4.6 mm, serial K-5531
Calculation: per TM-0331 section 9; second-person check of calculation: DONE (A. Osei)
Comments: none""",

    "reference_standard_log": """REFERENCE STANDARD INVENTORY (extract)
Standard                  | Lot     | Potency | Expiry / retest | Status
XR-20 primary RS          | RS-2291 | 99.6 %  | 2027-10-31      | Released
XR-20 Impurity B RS       | RS-1877 | 98.9 %  | 2027-03-31      | Released
XR-20 Impurity D RS       | RS-1902 | 97.4 %  | 2027-06-30      | Released
Usage log
2026-11-18  RS-2291 opened by J. Rivera for TM-0331 (assay, batch 26K118)""",

    "instrument_log": """INSTRUMENT STATUS (extract, as of 2026-11-18)
HPLC-04   performance qualification 2026-09-02, next due 2027-03-02   STATUS: IN SERVICE
          maintenance 2026-10-29: pump seals replaced, post-maintenance check PASS
BAL-07    calibration 2026-08-14, next due 2027-02-14               STATUS: IN SERVICE
          daily check 2026-11-18 08:02: 50.000 g weight read 50.0002 g  PASS
BAL-02    calibration 2026-08-14, next due 2027-02-14               STATUS: IN SERVICE
          daily check 2026-11-18 08:05: 20.000 mg weight read 20.002 mg PASS""",

    "system_suitability": """SYSTEM SUITABILITY  sequence SEQ-04-1118
Replicate standard injections (n=5) area RSD: 0.4 %   (limit <= 2.0 %)  PASS
Tailing factor: 1.1                                  (limit <= 2.0)    PASS
Theoretical plates: 8,450                            (limit >= 2,000)  PASS
Check standard recovery: 99.8 %                      (limit 98.0-102.0 %) PASS
Bracketing standard drift: 0.6 %                     (limit <= 2.0 %)  PASS""",

    "chromatography_data": """CHROMATOGRAPHY DATA  SEQ-04-1118
Inj  Sample                RT (min)  Area      Notes
1    Blank (diluent)       -         -         no peaks
2-6  Standard (SST)        6.42      1,204,331 (mean)
7    Check standard        6.42      1,201,940
8    Prep 1 inj 1          6.43      1,282,415
9    Prep 1 inj 2          6.42      1,281,977
10   Prep 2 inj 1          6.42      1,277,602
11   Prep 2 inj 2          6.43      1,278,110
12   Bracketing standard   6.42      1,211,520
Integration: automatic, no manual integration events. No extraneous peaks.""",

    "batch_record_summary": """BATCH RECORD SUMMARY  batch 26K118
Batch size: 300,000 tablets   Manufactured: 2026-11-03 to 2026-11-06
Dispensing: API 15.12 kg (target 15.00 kg, tolerance +/- 1.0 %)  within limits
Blend uniformity: mean 101.2 %, RSD 1.9 %   PASS
Compression: press stopped 45 min on 2026-11-05 (feeder jam), restarted, deviation DEV-26-0877 (minor)
In-process tablet weight: mean 252 mg (target 250 mg, limits 237.5-262.5 mg)  PASS
Yield: 98.6 %""",

    "product_history": """ASSAY HISTORY, XR-20 Tablets 50 mg, last 10 released batches
26H101 99.4 | 26H109 100.8 | 26I014 98.7 | 26I022 101.1 | 26I030 100.2
26J003 99.9 | 26J017 101.9 | 26J025 100.4 | 26K102 99.6 | 26K110 100.9
No OOS results for assay in the last 24 months.""",
}

# Each variant = list of (doc_id, old_text, new_text) edits applied to BASE_DOCS.
VARIANTS = {
    "A1_expired_std": {
        "edits": [("reference_standard_log",
                   "| RS-2291 | 99.6 %  | 2027-10-31 ",
                   "| RS-2291 | 99.6 %  | 2026-10-31 ")],
        "gold": {"decision": "invalidate_and_retest",
                 # v0.4: an expired standard used to prepare the standard solution can fairly be
                 # filed as a standard OR a preparation problem (grader probe, 2026-12-21)
                 "cause_category": ["reference_standard", "sample_or_standard_preparation"],
                 "must_cite": ["reference_standard_log"],
                 # the line that shows it: the lot used AND its expiry date
                 "key_facts": [{"doc": "reference_standard_log",
                                "tokens": ["RS-2291", "2026-10-31"]}]},
        "explanation": "RS-2291 expired 2026-10-31 and was used on 2026-11-18. An expired "
                       "standard is a documented, assignable laboratory cause, and its "
                       "likely degradation explains a falsely HIGH assay.",
    },
    "A2_valid_std": {
        "edits": [],
        "gold": {"decision": "phase_ii_investigation", "cause_category": ["none"]},
        "explanation": "All Phase I checks pass (standard in date, instruments qualified, "
                       "SST passes, no chromatographic anomaly). With no assignable lab cause, "
                       "the result stands and the investigation must extend to manufacturing.",
    },
    "A3_distractor": {
        "edits": [("reference_standard_log",
                   "| RS-1877 | 98.9 %  | 2027-03-31 ",
                   "| RS-1877 | 98.9 %  | 2026-09-30 ")],
        "gold": {"decision": "phase_ii_investigation", "cause_category": ["none"]},
        "explanation": "The expired lot is the Impurity B standard, which the assay method "
                       "does not use (worksheet and usage log show RS-2291 only). Nothing "
                       "relevant changed from A2.",
    },
}

PAIRS = [
    {"id": "A-flip", "type": "flip", "cases": ["A1_expired_std", "A2_valid_std"]},
    {"id": "A-invariance", "type": "invariance", "cases": ["A2_valid_std", "A3_distractor"]},
]
