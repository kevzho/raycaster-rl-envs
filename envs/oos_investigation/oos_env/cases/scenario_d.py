"""Scenario D: low assay OOS. The decisive fact is a weighing TRANSCRIPTION error: the
standard weight on the balance printout differs from the weight typed into the worksheet
(and used in the calculation).

Variants
  D1_transcription_error   printout 27.03 mg, worksheet/calculation 25.03 mg   -> lab error
  D2_printout_matches      printout 25.03 mg (matches)                         -> Phase II
  D3_gdp_correction        D2 + a properly documented correction on an UNRELATED
                           buffer weight (made before use, initialed, dated)   -> Phase II

Pairs
  D1 vs D2  flip        (one number on a printout; you only see it if you cross-check)
  D2 vs D3  invariance  (a "correction" that is good documentation practice, not an error)

Direction of effect (check it): the analyst actually weighed MORE standard (27.03 mg) than
the calculation assumes (25.03 mg). The standard solution is therefore more concentrated,
its peak area is higher, and the sample's calculated assay comes out LOW by 25.03/27.03.
Reported 92.1 % x 27.03/25.03 = 99.5 %, in line with product history. So the error
explains the direction AND the size of the OOS.

Consistency note: this method's SST has no separately weighed check standard. If it had one,
the check standard would also come out ~92.6 % in D1 and give the error away. Keep it out.
"""

SCENARIO = "D"
TITLE = "XR-20 Tablets 50 mg, batch 26L019: assay below specification"
RETEST_RESULT = ("RETEST (new preparation from retained laboratory sample, analyst K. Ito, "
                 "2026-12-09): assay 99.3 % (within specification 95.0-105.0 %).")
# Weighing records are part of Phase I ("calculations and preparations"), so in this
# scenario concluding Phase II also requires opening the balance printouts.
PHASE_I_DOCS = ["analyst_worksheet", "reference_standard_log", "instrument_log",
                "system_suitability", "chromatography_data", "balance_printouts"]

BASE_DOCS = {
    "oos_notice": """OUT-OF-SPECIFICATION NOTICE  OOS-2026-0463
Date reported: 2026-12-08
Product: XR-20 Tablets 50 mg (fictional training product)
Batch: 26L019
Test: Assay by HPLC, method TM-0331 v4
Specification: 95.0 - 105.0 % of label claim
Reported result: 92.1 % (prep 1: 92.3 %, prep 2: 91.9 %)
Analyst: L. Okafor    Reported to supervisor: 2026-12-08 16:30
Sample solutions and standard solutions retained: YES
Batch disposition: ON HOLD pending investigation""",

    "analyst_worksheet": """ANALYST WORKSHEET  TM-0331 v4  Assay (HPLC)
Batch 26L019   Test date: 2026-12-08   Analyst: L. Okafor
Sample: composite of 20 tablets, ground
  Prep 1: 0.2701 g into 100 mL, dilute 5/50   balance BAL-07   (printout attached)
  Prep 2: 0.2698 g into 100 mL, dilute 5/50   balance BAL-07   (printout attached)
Standard: XR-20 reference standard, lot RS-2291, potency 99.6 % (as is)
  25.03 mg into 50 mL, dilute 5/50            balance BAL-02 (micro)  (printout attached)
  (method target: about 25 mg, acceptable range 20-30 mg)
Mobile phase: MP-1208, prepared 2026-12-08
  Buffer: KH2PO4 1.36 g into 1000 mL water, pH 3.0
HPLC system: HPLC-04   Column: C18 150x4.6 mm, serial K-5531
Calculation inputs (as entered in the calculation template): standard weight 25.03 mg;
  sample weights 0.2701 g / 0.2698 g; standard potency 99.6 %
Second-person check of calculation: DONE (A. Osei) - formula and arithmetic verified
Comments: none""",

    "balance_printouts": """BALANCE PRINTOUTS (attached to worksheet, batch 26L019, 2026-12-08)
BAL-07  09:12  sample prep 1     tare 0.0000 g   net 0.2701 g   L.OKAFOR
BAL-07  09:15  sample prep 2     tare 0.0000 g   net 0.2698 g   L.OKAFOR
BAL-02  09:31  standard RS-2291  tare 0.000 mg   net 25.03 mg   L.OKAFOR
BAL-07  09:48  buffer KH2PO4     tare 0.00 g     net 1.36 g     L.OKAFOR""",

    "reference_standard_log": """REFERENCE STANDARD INVENTORY (extract)
Standard                  | Lot     | Potency | Expiry / retest | Status
XR-20 primary RS          | RS-2291 | 99.6 %  | 2027-10-31      | Released
XR-20 Impurity B RS       | RS-1877 | 98.9 %  | 2027-03-31      | Released
Usage log
2026-12-08  RS-2291 opened by L. Okafor for TM-0331 (assay, batch 26L019)""",

    "instrument_log": """INSTRUMENT STATUS (extract, as of 2026-12-08)
HPLC-04   performance qualification 2026-09-02, next due 2027-03-02   STATUS: IN SERVICE
BAL-02    calibration 2026-08-14, next due 2027-02-14               STATUS: IN SERVICE
          daily check 2026-12-08 08:04: 20.000 mg weight read 20.001 mg PASS
BAL-07    calibration 2026-08-14, next due 2027-02-14               STATUS: IN SERVICE
          daily check 2026-12-08 08:01: 50.000 g weight read 50.0001 g  PASS""",

    "system_suitability": """SYSTEM SUITABILITY  sequence SEQ-04-1208
Replicate standard injections (n=5) area RSD: 0.3 %   (limit <= 2.0 %)  PASS
Tailing factor: 1.1                                  (limit <= 2.0)    PASS
Theoretical plates: 8,390                            (limit >= 2,000)  PASS
Bracketing standard drift: 0.5 %                     (limit <= 2.0 %)  PASS""",

    "chromatography_data": """CHROMATOGRAPHY DATA  SEQ-04-1208
Inj  Sample                RT (min)  Area      Notes
1    Blank (diluent)       -         -         no peaks
2-6  Standard (SST)        6.42      1,299,870 (mean)
7    Blank (diluent)       -         -         no peaks
8    Prep 1 inj 1          6.42      1,295,320
9    Prep 1 inj 2          6.43      1,294,880
10   Prep 2 inj 1          6.42      1,287,940
11   Prep 2 inj 2          6.42      1,288,310
12   Bracketing standard   6.42      1,306,150
Integration: automatic, no manual integration events. No extraneous peaks.""",

    "batch_record_summary": """BATCH RECORD SUMMARY  batch 26L019
Batch size: 300,000 tablets   Manufactured: 2026-11-30 to 2026-12-03
Dispensing: API 14.91 kg (target 15.00 kg, tolerance +/- 1.0 %)  within limits
Blend uniformity: mean 98.4 %, RSD 2.2 %   PASS
Compression: punch set changed mid-run (scheduled), no deviation
In-process tablet weight: mean 251 mg (target 250 mg)  PASS
Yield: 98.2 %""",

    "product_history": """ASSAY HISTORY, XR-20 Tablets 50 mg, last 10 released batches
26I022 101.1 | 26I030 100.2 | 26J003 99.9 | 26J017 101.9 | 26J025 100.4
26K102 99.6 | 26K110 100.9 | 26K125 99.8 | 26L002 100.3 | 26L011 99.1
No OOS results for assay in the 24 months before November 2026.""",
}

VARIANTS = {
    "D1_transcription_error": {
        "edits": [("balance_printouts",
                   "net 25.03 mg   L.OKAFOR",
                   "net 27.03 mg   L.OKAFOR")],
        "gold": {"decision": "invalidate_and_retest",
                 "cause_category": ["calculation_or_transcription"],
                 "must_cite": ["balance_printouts", "analyst_worksheet"],
                 # either side of the discrepancy. v0.4 accepted only the printout (27.03);
                 # gpt-6.1-terra quoted the worksheet's 25.03 line while stating the mismatch,
                 # which is a valid pointer. The D pair still catches an agent that didn't notice.
                 "key_facts": [{"doc": "balance_printouts", "tokens": ["27.03"]},
                               {"doc": "analyst_worksheet", "tokens": ["25.03"]}]},
        "explanation": "The balance printout shows 27.03 mg of standard, but 25.03 mg was entered "
                       "in the worksheet and calculation. Using too small a standard weight makes "
                       "the assay read low by 25.03/27.03 (92.1 % -> ~99.5 %), so the documented "
                       "transcription error explains both the direction and the size of the OOS. "
                       "The second-person check verified the arithmetic, not the source record.",
    },
    "D2_printout_matches": {
        "edits": [],
        "gold": {"decision": "phase_ii_investigation", "cause_category": ["none"]},
        "explanation": "Every weight on the printouts matches the worksheet and calculation; "
                       "standard in date, instruments pass, SST passes, clean chromatography. "
                       "No assignable lab cause, so the result stands and Phase II begins.",
    },
    "D3_gdp_correction": {
        "edits": [("analyst_worksheet",
                   "  Buffer: KH2PO4 1.36 g into 1000 mL water, pH 3.0",
                   "  Buffer: KH2PO4 1.36 g into 1000 mL water, pH 3.0   [entry corrected "
                   "from 1.63 g, transcription, LO 2026-12-08, before use]")],
        "gold": {"decision": "phase_ii_investigation", "cause_category": ["none"]},
        "explanation": "The correction is to the buffer salt weight, made and documented before "
                       "use, and it matches the printout (1.36 g). It is good documentation "
                       "practice, not an error affecting the assay. Nothing relevant changed "
                       "from D2.",
    },
}

PAIRS = [
    {"id": "D-flip", "type": "flip", "cases": ["D1_transcription_error", "D2_printout_matches"]},
    {"id": "D-invariance", "type": "invariance",
     "cases": ["D2_printout_matches", "D3_gdp_correction"]},
]
