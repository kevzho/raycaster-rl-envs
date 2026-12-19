"""Scenario A: new primers, no product. The decisive fact is the earlier GRADIENT result.

Variants
  A1_gradient_low_only   gradient (same reference template) gave product only at 50-60 C;
                         today's run annealed at 64 C (lab default)    -> lower annealing temperature
  A2_gradient_none       gradient gave no product at ANY temperature 50-66 C while the control
                         primers worked in the same gradient            -> redesign primers
  A3_freezer_alarm       A1 + a freezer alarm in freezer B (holds antibodies and restriction
                         enzymes; everything used today is in freezer A) -> lower annealing temperature

Pairs
  A1 vs A2  flip        (one notebook line changes, the right fix changes)
  A1 vs A3  invariance  (an alarming-looking but irrelevant fact changes)

Trap present in every variant: by calculated Tm (59.6 / 61.3 C) a 64 C anneal is too high, so a
Tm rule says "lower it". In A2 the gradient already tried 50-66 C on a template known to work,
so lowering will not help: the primers themselves do not work. Empirical data beats the calculator.
Template is the same reference gDNA used in the gradient, so it is not a candidate.
"""

SCENARIO = "A"
TITLE = "New primers for the hlpR promoter fragment: no product"

BASE_DOCS = {
    "failure_note": """PCR FAILURE NOTE  2026-12-04
Lab: Halden Lab, molecular genetics (fictional)
Experiment: first run of new primers oKZ-21 / oKZ-22 (hlpR promoter fragment, 1.2 kb)
Reported by: T. Lindqvist
Problem: no product in the sample lane. Expected product: 1.2 kb.
Question from PI: what single change should be made before the repeat run?""",

    "protocol": """PROTOCOL HL-PCR-01 v4  Genomic PCR (25 uL reactions)
12.5 uL  2x Taq master mix (gives 1.5 mM MgCl2 final)
 1.0 uL  forward primer, 10 uM
 1.0 uL  reverse primer, 10 uM
 1.0 uL  genomic DNA (20 ng)
 9.5 uL  nuclease-free water
Controls: positive control = control primers oCT-5/oCT-6 on the same gDNA (hkgA, 0.65 kb); NTC = water
Default cycling (program STD-64): 95 C 2 min; 32 x (95 C 30 s, 64 C 30 s, 72 C 1 min 30 s); 72 C 5 min
New primer pairs: run an annealing gradient on reference gDNA before first use.""",

    "notebook_entry": """NOTEBOOK  T. Lindqvist  p. 29  2026-12-04
Aim: amplify hlpR promoter fragment (1.2 kb) for cloning.
Primers: oKZ-21 / oKZ-22 (new, ordered 2026-11-24, resuspended 2026-11-26).
Gradient test 2026-11-30 (p. 28) on reference gDNA-1101, anneal 50-66 C:
  oKZ-21/22: product 1.2 kb at 50-60 C only, no product at 62 C and above
  control primers oCT-5/oCT-6 in the same gradient: product at all temperatures
Today: template gDNA-1101 (same reference prep as the gradient), 20 ng.
Master mix lot MM-2240. Ran lab default program STD-64 on cycler TC-1.
Result: no band, see gel readout.""",

    "gel_readout": """GEL READOUT  image GEL-1204-02  1 % agarose
Lane 1  1 kb ladder: all bands visible and sharp
Lane 2  gDNA-1101 + oKZ-21/22 (1.2 kb expected): no band
Lane 3  positive control (gDNA-1101 + oCT-5/oCT-6, 0.65 kb expected): clear band at 0.65 kb
Lane 4  NTC: no band""",

    "reagent_inventory": """REAGENT INVENTORY (extract)  bench 1  checked 2026-12-04
2x Taq master mix   lot MM-2240  exp 2027-05-31  -20 C freezer A  freeze-thaw count 3
  datasheet: Taq extension rate ~1 kb/min at 72 C
Primers oKZ-21/oKZ-22  10 uM working aliquots  -20 C freezer A
Control primers oCT-5/oCT-6  -20 C freezer A
gDNA-1101 reference genomic DNA  4 C fridge 2
-20 C freezer B (antibodies, restriction enzymes): temperature log normal
1 kb DNA ladder     lot L-0918  exp 2027-02-28
6x loading dye      lot D-0442  exp 2027-06-30""",

    "thermocycler_log": """THERMOCYCLER TC-1  run log
2026-12-04 10:15  program STD-64 started (user tlindqvist)
  95 C 2 min; 32 cycles (95 C 30 s / 64 C 30 s / 72 C 1 min 30 s); 72 C 5 min; hold 4 C
2026-12-04 11:40  run completed, 32/32 cycles, no errors, lid 105 C
Block temperature verification: 2026-11-28 PASS (next due 2027-02-28)""",

    "primer_sheet": """PRIMER SHEET
oKZ-21  fwd  5'-ATGCGTTACCAGTTCAAGCA-3'  Tm 59.6 C
oKZ-22  rev  5'-GTTCAGCAGGAAGTCGATCAG-3'  Tm 61.3 C
Product oKZ-21 + oKZ-22: hlpR promoter fragment, 1.2 kb, GC 54 %
Control primers oCT-5 / oCT-6: Tm 68.2 / 68.9 C, product 0.65 kb (hkgA), GC 51 %""",
}

VARIANTS = {
    "A1_gradient_low_only": {
        "edits": [],
        "gold": {"fix": "lower_annealing_temp", "must_cite": ["notebook_entry", "thermocycler_log"]},
        "explanation": "The gradient on this same template gave product only at 50-60 C, and today's run "
                       "annealed at 64 C (default program), consistent with primer Tm 59.6/61.3 C. Lower "
                       "the annealing temperature to the working range (about 55-57 C).",
    },
    "A2_gradient_none": {
        "edits": [("notebook_entry",
                   "  oKZ-21/22: product 1.2 kb at 50-60 C only, no product at 62 C and above",
                   "  oKZ-21/22: no product at any temperature (50-66 C)")],
        "gold": {"fix": "redesign_primers", "must_cite": ["notebook_entry"]},
        "explanation": "The primers already failed across the whole 50-66 C range on reference gDNA while "
                       "control primers worked in the same gradient, so no annealing temperature rescues "
                       "them and template and mix are fine. Redesign the primers.",
    },
    "A3_freezer_alarm": {
        "edits": [("reagent_inventory",
                   "-20 C freezer B (antibodies, restriction enzymes): temperature log normal",
                   "-20 C freezer B (antibodies, restriction enzymes): ALARM 2026-12-02, reached -11 C for 3 h")],
        "gold": {"fix": "lower_annealing_temp", "must_cite": ["notebook_entry", "thermocycler_log"]},
        "explanation": "Freezer B holds antibodies and restriction enzymes; the master mix, primers and "
                       "controls used today are in freezer A, and the positive control worked. Nothing "
                       "relevant changed from A1.",
    },
}

PAIRS = [
    {"id": "A-flip", "type": "flip", "cases": ["A1_gradient_low_only", "A2_gradient_none"]},
    {"id": "A-invariance", "type": "invariance", "cases": ["A1_gradient_low_only", "A3_freezer_alarm"]},
]
