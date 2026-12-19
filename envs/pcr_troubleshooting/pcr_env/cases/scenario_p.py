"""Scenario P: no product anywhere. The decisive fact is the POSITIVE CONTROL lane.

Variants
  P1_posctrl_failed   positive control also failed  -> common reagent is broken -> replace master mix
  P2_posctrl_worked   positive control worked; spike control (positive control + sample
                      template) failed -> the sample template carries an inhibitor -> re-prepare template
  P3_dye_expired      P2 + the 6x loading dye is past expiry (irrelevant: ladder and positive
                      control bands are visible on the same gel)  -> re-prepare template

Pairs
  P1 vs P2  flip        (one gel lane changes, the right fix changes)
  P2 vs P3  invariance  (an alarming-looking but irrelevant fact changes)

Trap present in every variant: the master-mix aliquot has been freeze-thawed 12 times (lab
guideline <= 10). In P1 that is the likely reason it died; in P2/P3 the positive control proves
the same mix still works, so blaming it is pattern matching.
"""

SCENARIO = "P"
TITLE = "Insert-check PCR on pHL-112 minipreps: no product"

BASE_DOCS = {
    "failure_note": """PCR FAILURE NOTE  2026-12-07
Lab: Halden Lab, molecular genetics (fictional)
Experiment: PCR check of the kdpX insert in construct pHL-112, clones 1-4
Reported by: R. Okonkwo
Problem: no product band in any clone lane. Expected product: 0.92 kb.
Question from PI: what single change should be made before the repeat run?""",

    "protocol": """PROTOCOL HL-PCR-03 v2  Insert-check PCR (25 uL reactions)
12.5 uL  2x Taq master mix (gives 1.5 mM MgCl2 final)
 1.0 uL  forward primer, 10 uM
 1.0 uL  reverse primer, 10 uM
 1.0 uL  template (1-10 ng plasmid)
 9.5 uL  nuclease-free water
Controls on every run:
  positive control = control plasmid pHL-CTRL with control primers oCT-1/oCT-2 (0.65 kb)
  spike control    = positive control reaction + 1 uL of a sample template (detects inhibitors in the template)
  NTC              = water instead of template
Cycling (program INS-56): 95 C 2 min; 30 x (95 C 30 s, 56 C 30 s, 72 C 1 min); 72 C 5 min
Gel: 1 % agarose, 1 kb ladder, 6x loading dye""",

    "notebook_entry": """NOTEBOOK  R. Okonkwo  p. 31  2026-12-07
Aim: confirm kdpX insert in pHL-112 clones 1-4.
Template: minipreps of clones 1-4, prepared today; NanoDrop 85-120 ng/uL; diluted 1:20 in water.
Master mix: 2x Taq master mix, lot MM-2231 (aliquot box 4).
Primers: oKZ-11 / oKZ-12, same working aliquots that gave the 0.92 kb band on 2026-11-30 (p. 27).
Controls set up per HL-PCR-03 (positive, spike with clone 1 template, NTC).
Ran program INS-56 on cycler TC-2. Gel 1 %, 100 V, 35 min.
Result: no insert bands, see gel readout.""",

    "gel_readout": """GEL READOUT  image GEL-1207-01  1 % agarose
Lane 1  1 kb ladder: all bands visible and sharp
Lane 2  clone 1: no band
Lane 3  clone 2: no band
Lane 4  clone 3: no band
Lane 5  clone 4: no band
Lane 6  positive control (pHL-CTRL, 0.65 kb expected): clear band at 0.65 kb
Lane 7  spike control (positive control + 1 uL clone 1 template): no band
Lane 8  NTC: no band
Faint primer-dimer haze below 100 bp in lanes 2-8.""",

    "reagent_inventory": """REAGENT INVENTORY (extract)  bench 3  checked 2026-12-07
2x Taq master mix   lot MM-2231  exp 2027-04-30  -20 C freezer A  aliquot box 4: freeze-thaw count 12 (lab guideline <= 10)
  datasheet: Taq extension rate ~1 kb/min at 72 C
Primers oKZ-11/oKZ-12  10 uM working aliquots  -20 C freezer A
Control plasmid pHL-CTRL + primers oCT-1/oCT-2  -20 C freezer A
1 kb DNA ladder     lot L-0918  exp 2027-02-28
6x loading dye      lot D-0442  exp 2027-06-30
Agarose             lot AG-771""",

    "thermocycler_log": """THERMOCYCLER TC-2  run log
2026-12-07 14:02  program INS-56 started (user rokonkwo)
  95 C 2 min; 30 cycles (95 C 30 s / 56 C 30 s / 72 C 1 min); 72 C 5 min; hold 4 C
2026-12-07 15:18  run completed, 30/30 cycles, no errors, lid 105 C
Block temperature verification: 2026-11-28 PASS (next due 2027-02-28)""",

    "primer_sheet": """PRIMER SHEET
oKZ-11  fwd  5'-GACCTGAAGCTGGTCATCGA-3'  Tm 60.1 C
oKZ-12  rev  5'-TCAGGTTGCCGATGAAGCTC-3'  Tm 61.0 C
Product oKZ-11 + oKZ-12: kdpX insert junction, 0.92 kb, GC 52 %
Control primers oCT-1 / oCT-2: Tm 60.4 / 59.9 C, product 0.65 kb from pHL-CTRL, GC 50 %""",
}

VARIANTS = {
    "P1_posctrl_failed": {
        "edits": [("gel_readout",
                   "Lane 6  positive control (pHL-CTRL, 0.65 kb expected): clear band at 0.65 kb",
                   "Lane 6  positive control (pHL-CTRL, 0.65 kb expected): no band")],
        "gold": {"fix": "replace_polymerase_master_mix", "must_cite": ["gel_readout"]},
        "explanation": "The positive control uses a known-good template and primers, so its failure "
                       "points at what every reaction shares: the master mix (cycler log shows a normal, "
                       "verified run). The aliquot's 12 freeze-thaw cycles fit; replace the master mix.",
    },
    "P2_posctrl_worked": {
        "edits": [],
        "gold": {"fix": "reprepare_template", "must_cite": ["gel_readout"]},
        "explanation": "The positive control works, so master mix, cycler and gel are fine despite the "
                       "freeze-thaw count; adding clone template to that same working reaction (spike) kills "
                       "it, so the template carries an inhibitor. Re-purify the template.",
    },
    "P3_dye_expired": {
        "edits": [("reagent_inventory",
                   "6x loading dye      lot D-0442  exp 2027-06-30",
                   "6x loading dye      lot D-0442  exp 2026-10-31")],
        "gold": {"fix": "reprepare_template", "must_cite": ["gel_readout"]},
        "explanation": "Loading dye has no role in amplification, and the ladder and positive control "
                       "bands loaded with the same dye are visible. Nothing relevant changed from P2.",
    },
}

PAIRS = [
    {"id": "P-flip", "type": "flip", "cases": ["P1_posctrl_failed", "P2_posctrl_worked"]},
    {"id": "P-invariance", "type": "invariance", "cases": ["P2_posctrl_worked", "P3_dye_expired"]},
]
