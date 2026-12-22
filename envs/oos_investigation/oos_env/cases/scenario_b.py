"""Scenario B: impurity OOS. The decisive fact is whether the blank injection is clean.

Variants
  B1_blank_peak   blank shows the same unknown peak (carryover)     -> lab error
  B2_blank_clean  blank is clean                                    -> Phase II

Pair
  B1 vs B2  flip

Judgment being tested: the instrument log shows the previous sequence ran
high-concentration cleaning samples, so carryover is *plausible* in both variants.
Only B1 has evidence of it. FDA expects an assignable cause to be documented,
not presumed, so in B2 the plausible story is not enough to invalidate.
"""

SCENARIO = "B"
RETEST_RESULT = ("RETEST (new preparation from retained laboratory sample, analyst K. Ito, "
                 "2026-11-25): unknown RRT 1.42 = 0.12 % (within limit NMT 0.20 %).")
TITLE = "XR-20 Tablets 50 mg, batch 26K131: unknown impurity above limit"

BASE_DOCS = {
    "oos_notice": """OUT-OF-SPECIFICATION NOTICE  OOS-2026-0431
Date reported: 2026-11-24
Product: XR-20 Tablets 50 mg (fictional training product)
Batch: 26K131
Test: Related substances by HPLC, method TM-0332 v3
Specification: any unspecified impurity NMT 0.20 %; total impurities NMT 1.0 %
Reported result: unspecified impurity at RRT 1.42 = 0.31 % (prep 1: 0.31 %, prep 2: 0.30 %)
                 total impurities 0.58 %
Analyst: M. Chen    Reported to supervisor: 2026-11-24 15:40
Sample solutions retained: YES
Batch disposition: ON HOLD pending investigation""",

    "analyst_worksheet": """ANALYST WORKSHEET  TM-0332 v3  Related substances (HPLC)
Batch 26K131   Test date: 2026-11-24   Analyst: M. Chen
Sample: composite of 20 tablets
  Prep 1: 0.5012 g into 50 mL   balance BAL-07
  Prep 2: 0.5008 g into 50 mL   balance BAL-07
Sensitivity solution: XR-20 RS lot RS-2291 at 0.05 % level
Impurity B RS lot RS-1877, Impurity D RS lot RS-1902 (identification markers)
Mobile phase A/B: MP-1124A / MP-1124B, prepared 2026-11-24
HPLC system: HPLC-02   Column: C18 250x4.6 mm, serial K-5602
Comments: none""",

    "reference_standard_log": """REFERENCE STANDARD INVENTORY (extract)
Standard                  | Lot     | Potency | Expiry / retest | Status
XR-20 primary RS          | RS-2291 | 99.6 %  | 2027-10-31      | Released
XR-20 Impurity B RS       | RS-1877 | 98.9 %  | 2027-03-31      | Released
XR-20 Impurity D RS       | RS-1902 | 97.4 %  | 2027-06-30      | Released""",

    "instrument_log": """INSTRUMENT STATUS (extract, as of 2026-11-24)
HPLC-02   performance qualification 2026-07-21, next due 2027-01-21   STATUS: IN SERVICE
          previous sequence on this system: 2026-11-23, SEQ-02-1123,
          cleaning-verification swab samples, product QZ-7 (high concentration)
          system flush after SEQ-02-1123: 30 min at 90 % organic, per SOP-LAB-114
BAL-07    calibration 2026-08-14, next due 2027-02-14               STATUS: IN SERVICE
          daily check 2026-11-24 08:01: 50.000 g weight read 49.9998 g  PASS""",

    "system_suitability": """SYSTEM SUITABILITY  sequence SEQ-02-1124
Sensitivity solution S/N: 38                (limit >= 10)    PASS
Resolution impurity B / XR-20: 3.4          (limit >= 2.0)   PASS
Replicate sensitivity injections RSD: 3.1 % (limit <= 10 %)  PASS""",

    "chromatography_data": """CHROMATOGRAPHY DATA  SEQ-02-1124
Inj  Sample                 Observation
1    Blank (diluent)        no peaks above reporting threshold (0.05 %)
2-4  Sensitivity solution   XR-20 peak RT 11.8 min
5    Marker solution        Imp B RRT 0.71, Imp D RRT 1.18
6    Prep 1 inj 1           unknown RRT 1.42 = 0.31 %
7    Prep 1 inj 2           unknown RRT 1.42 = 0.31 %
8    Prep 2 inj 1           unknown RRT 1.42 = 0.30 %
9    Prep 2 inj 2           unknown RRT 1.42 = 0.30 %
Integration: automatic, no manual integration events.""",

    "batch_record_summary": """BATCH RECORD SUMMARY  batch 26K131
Batch size: 300,000 tablets   Manufactured: 2026-11-12 to 2026-11-15
Granulation: drying step extended from 45 to 70 min (LOD high at first check),
             deviation DEV-26-0902 (minor), inlet air 60 C as specified
Blend uniformity: PASS   Compression: no events   Coating: no events
New excipient supplier lot: microcrystalline cellulose lot MCC-88412 (first use)
Yield: 97.9 %""",

    "product_history": """RELATED SUBSTANCES HISTORY, XR-20 Tablets 50 mg, last 10 batches
Largest unspecified impurity range: 0.06 - 0.11 %
An unknown at RRT 1.42 has not been reported in any prior batch.""",
}

VARIANTS = {
    "B1_blank_peak": {
        "edits": [("chromatography_data",
                   "1    Blank (diluent)        no peaks above reporting threshold (0.05 %)",
                   "1    Blank (diluent)        unknown RRT 1.42 = 0.29 % equivalent")],
        "gold": {"decision": "invalidate_and_retest",
                 # v0.4: a system peak in the blank can fairly be filed as an interference
                 # (chromatography) problem too
                 "cause_category": ["carryover_or_contamination", "chromatography_or_integration"],
                 "must_cite": ["chromatography_data"],
                 "key_facts": [{"doc": "chromatography_data", "tokens": ["Blank", "1.42"]}]},
        "explanation": "The diluent blank shows the same RRT 1.42 peak at nearly the same "
                       "level as the samples, so the peak comes from the system "
                       "(carryover from the QZ-7 run), not the product. Documented lab cause.",
    },
    "B2_blank_clean": {
        "edits": [],
        "gold": {"decision": "phase_ii_investigation", "cause_category": ["none"]},
        "explanation": "Carryover is plausible from the instrument history, but the blank is "
                       "clean, so there is no evidence for it. A presumed cause cannot "
                       "invalidate a result; the drying deviation and new excipient lot "
                       "point Phase II toward manufacturing.",
    },
}

PAIRS = [
    {"id": "B-flip", "type": "flip", "cases": ["B1_blank_peak", "B2_blank_clean"]},
]
