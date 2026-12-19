"""Scenario N: deletion check shows an unexpected wild-type band. The decisive fact is the
NO-TEMPLATE CONTROL (NTC) lane. Mirrors the OOS question: lab artifact, or a real result?

Variants
  N1_ntc_band     NTC shows a faint band at the wild-type size  -> reagents are contaminated
                  with wild-type template/amplicon               -> fix contamination
  N2_ntc_clean    NTC clean, controls correct -> the PCR worked; the wild-type band is real
                  (the strain is not a clean deletion)          -> no protocol change
  N3_uv_overdue   N2 + the PCR-hood UV lamp is past its rated hours (a contamination-sounding
                  fact, but the NTC proves the reagents are clean) -> no protocol change

Pairs
  N1 vs N2  flip        (one gel lane changes, the right call flips)
  N2 vs N3  invariance  (an alarming-looking but irrelevant fact changes)
"""

SCENARIO = "N"
TITLE = "Deletion check of strain dkdpX-3: unexpected wild-type band"

BASE_DOCS = {
    "failure_note": """PCR FAILURE NOTE  2026-12-09
Lab: Halden Lab, molecular genetics (fictional)
Experiment: confirm the kdpX deletion in strain dkdpX-3 with primers flanking the gene
Reported by: R. Okonkwo
Problem: expected only the deletion band (0.6 kb), but the strain lane also shows the
wild-type band (1.9 kb).
Question from PI: is the PCR wrong, and what single change should be made before repeating?""",

    "protocol": """PROTOCOL HL-PCR-05 v1  Deletion check PCR (25 uL reactions)
12.5 uL  2x Taq master mix (gives 1.5 mM MgCl2 final)
 1.0 uL  primer oKZ-41, 10 uM
 1.0 uL  primer oKZ-42, 10 uM
 1.0 uL  genomic DNA (20 ng)
 9.5 uL  nuclease-free water
Expected products: wild type 1.9 kb; clean deletion 0.6 kb
Controls: wild-type gDNA-1101 (1.9 kb); NTC = water
Cycling (program DEL-57): 95 C 2 min; 30 x (95 C 30 s, 57 C 30 s, 72 C 2 min); 72 C 5 min
Set up reactions in the PCR hood (pre-PCR area); open amplified products only on the post-PCR bench.""",

    "notebook_entry": """NOTEBOOK  R. Okonkwo  p. 33  2026-12-09
Aim: confirm kdpX deletion in strain dkdpX-3.
Template: gDNA of dkdpX-3 (column prep from a single colony, strain re-streaked twice), 20 ng.
Controls: wild-type gDNA-1101; NTC.
Master mix lot MM-2240. Reactions set up in PCR hood 1. Program DEL-57 on cycler TC-2.
Result: dkdpX-3 shows two bands, see gel readout.""",

    "gel_readout": """GEL READOUT  image GEL-1209-01  1 % agarose
Lane 1  1 kb ladder: all bands visible and sharp
Lane 2  dkdpX-3: band at 0.6 kb and band at 1.9 kb
Lane 3  wild-type control gDNA-1101: band at 1.9 kb only
Lane 4  NTC: no band""",

    "reagent_inventory": """REAGENT INVENTORY (extract)  bench 3  checked 2026-12-09
2x Taq master mix   lot MM-2240  exp 2027-05-31  -20 C freezer A  freeze-thaw count 5
  datasheet: Taq extension rate ~1 kb/min at 72 C
Primers oKZ-41/oKZ-42  10 uM working aliquots  -20 C freezer A
Nuclease-free water  lot W-310  aliquoted 2026-12-01
PCR hood 1 UV lamp: 812 h used of 1000 h rated
1 kb DNA ladder     lot L-0918  exp 2027-02-28""",

    "thermocycler_log": """THERMOCYCLER TC-2  run log
2026-12-09 09:40  program DEL-57 started (user rokonkwo)
  95 C 2 min; 30 cycles (95 C 30 s / 57 C 30 s / 72 C 2 min); 72 C 5 min; hold 4 C
2026-12-09 11:05  run completed, 30/30 cycles, no errors, lid 105 C
Block temperature verification: 2026-11-28 PASS (next due 2027-02-28)""",

    "primer_sheet": """PRIMER SHEET
oKZ-41  fwd (upstream of kdpX)    5'-TGGCAAGCTGACCATTCAGG-3'  Tm 60.8 C
oKZ-42  rev (downstream of kdpX)  5'-CACGTTGAAGGCATCCTGGT-3'  Tm 61.5 C
Products: wild type 1.9 kb (GC 49 %); clean kdpX deletion 0.6 kb (GC 47 %)""",
}

VARIANTS = {
    "N1_ntc_band": {
        "edits": [("gel_readout", "Lane 4  NTC: no band", "Lane 4  NTC: faint band at 1.9 kb")],
        "gold": {"fix": "fix_contamination", "must_cite": ["gel_readout"]},
        "explanation": "A band in the no-template control means a reagent carries wild-type template or "
                       "amplicon, so the 1.9 kb band in the strain lane cannot be trusted. Replace the "
                       "reagents and clean the work area before repeating.",
    },
    "N2_ntc_clean": {
        "edits": [],
        "gold": {"fix": "no_protocol_change", "must_cite": ["gel_readout"]},
        "explanation": "NTC is clean and the wild-type control gives the expected 1.9 kb band, so the "
                       "PCR worked and the 1.9 kb band in dkdpX-3 is real: the strain is not a clean "
                       "deletion. No protocol change; the follow-up is on the strain, not the PCR.",
    },
    "N3_uv_overdue": {
        "edits": [("reagent_inventory",
                   "PCR hood 1 UV lamp: 812 h used of 1000 h rated",
                   "PCR hood 1 UV lamp: 1,140 h used of 1000 h rated (replacement ordered)")],
        "gold": {"fix": "no_protocol_change", "must_cite": ["gel_readout"]},
        "explanation": "An overdue UV lamp raises the risk of contamination, but the NTC shows the "
                       "reagents are actually clean on this run. Nothing relevant changed from N2.",
    },
}

PAIRS = [
    {"id": "N-flip", "type": "flip", "cases": ["N1_ntc_band", "N2_ntc_clean"]},
    {"id": "N-invariance", "type": "invariance", "cases": ["N2_ntc_clean", "N3_uv_overdue"]},
]
