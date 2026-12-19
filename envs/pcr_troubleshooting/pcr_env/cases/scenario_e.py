"""Scenario E: no product. The decisive fact is WHICH reverse primer was used, which decides
the product (and therefore what the program cannot handle).

Variants
  E1_long_product   oKZ-31 + oKZ-32 -> 3.1 kb product, GC 50 %. Taq extends ~1 kb/min and the
                    program gives 30 s extension                     -> lengthen extension time
  E2_gc_product     oKZ-31 + oKZ-33 -> 0.48 kb product, GC 77 %. 30 s is plenty for 0.48 kb,
                    but no additive for a very GC-rich target         -> add DMSO or betaine

Pair
  E1 vs E2  flip  (one notebook line changes, the right fix changes)

Trap present in both variants: the primer sheet lists the 77 % GC product, so a pattern matcher
that sees "GC 77 %" anywhere says DMSO. The agent has to cross-reference notebook -> primer
sheet -> program -> polymerase rate.
"""

SCENARIO = "E"
TITLE = "kdpX operon / upstream-region PCR: no product"

BASE_DOCS = {
    "failure_note": """PCR FAILURE NOTE  2026-12-08
Lab: Halden Lab, molecular genetics (fictional)
Experiment: amplify a kdpX-region fragment from reference genomic DNA for cloning
Reported by: M. Ferreira
Problem: no product band at the expected size in the sample lane.
Question from PI: what single change should be made before the repeat run?""",

    "protocol": """PROTOCOL HL-PCR-02 v3  Short-amplicon PCR (25 uL reactions)
12.5 uL  2x Taq master mix (gives 1.5 mM MgCl2 final)
 1.0 uL  forward primer, 10 uM
 1.0 uL  reverse primer, 10 uM
 1.0 uL  genomic DNA (20 ng)
 9.5 uL  nuclease-free water
No additives.
Controls: positive control = control primers oCT-7/oCT-8 on the same gDNA (hkgB, 0.40 kb); NTC = water
Cycling (program SHORT-58): 95 C 2 min; 32 x (95 C 30 s, 58 C 30 s, 72 C 30 s); 72 C 5 min""",

    "notebook_entry": """NOTEBOOK  M. Ferreira  p. 12  2026-12-08
Aim: amplify kdpX-region fragment for cloning into pHL-200.
Primers used: oKZ-31 + oKZ-32
Template: reference gDNA-1101, 20 ng (works routinely with control primers).
Master mix lot MM-2240. Followed HL-PCR-02, program SHORT-58 on cycler TC-1.
Result: no band at expected size, see gel readout.""",

    "gel_readout": """GEL READOUT  image GEL-1208-01  1 % agarose
Lane 1  1 kb ladder: all bands visible and sharp
Lane 2  gDNA-1101 + test primers: no band at expected size, no other bands
Lane 3  positive control (gDNA-1101 + oCT-7/oCT-8, 0.40 kb expected): clear band at 0.40 kb
Lane 4  NTC: no band""",

    "reagent_inventory": """REAGENT INVENTORY (extract)  bench 2  checked 2026-12-08
2x Taq master mix   lot MM-2240  exp 2027-05-31  -20 C freezer A  freeze-thaw count 4
  datasheet: Taq extension rate ~1 kb/min at 72 C; for GC-rich targets (> 65 % GC) add 3-5 % DMSO or 1 M betaine
DMSO, molecular biology grade  room temperature  in stock
Betaine 5 M  4 C fridge 2  in stock
Primers oKZ-31/32/33  10 uM working aliquots  -20 C freezer A
1 kb DNA ladder     lot L-0918  exp 2027-02-28""",

    "thermocycler_log": """THERMOCYCLER TC-1  run log
2026-12-08 13:30  program SHORT-58 started (user mferreira)
  95 C 2 min; 32 cycles (95 C 30 s / 58 C 30 s / 72 C 30 s); 72 C 5 min; hold 4 C
2026-12-08 14:31  run completed, 32/32 cycles, no errors, lid 105 C
Block temperature verification: 2026-11-28 PASS (next due 2027-02-28)""",

    "primer_sheet": """PRIMER SHEET
oKZ-31  fwd  5'-CGATGACCTGGAAGTGCTGA-3'  Tm 62.4 C
oKZ-32  rev  5'-AGCTTCAGGTCGTTGGTGAC-3'  Tm 63.1 C
oKZ-33  rev  5'-GCCGCGGTCGAGCAGGAT-3'    Tm 62.8 C
Product oKZ-31 + oKZ-32: full kdpX operon, 3.1 kb, GC 50 %
Product oKZ-31 + oKZ-33: kdpX upstream region, 0.48 kb, GC 77 %
Control primers oCT-7 / oCT-8: Tm 61.9 / 62.2 C, product 0.40 kb (hkgB), GC 51 %""",
}

VARIANTS = {
    "E1_long_product": {
        "edits": [],
        "gold": {"fix": "lengthen_extension_time", "must_cite": ["primer_sheet", "thermocycler_log"]},
        "explanation": "oKZ-31 + oKZ-32 make a 3.1 kb product, and Taq extends about 1 kb/min, so the "
                       "30 s extension can cover only ~0.5 kb; the short positive control works. Lengthen "
                       "extension to about 3-3.5 min (GC 50 % needs no additive).",
    },
    "E2_gc_product": {
        "edits": [("notebook_entry", "Primers used: oKZ-31 + oKZ-32", "Primers used: oKZ-31 + oKZ-33")],
        "gold": {"fix": "add_dmso_or_betaine", "must_cite": ["primer_sheet"]},
        "explanation": "oKZ-31 + oKZ-33 make a 0.48 kb product, well within a 30 s extension, but the "
                       "target is 77 % GC and the protocol uses no additive; mix, template and cycler are "
                       "proven by the positive control. Add DMSO or betaine.",
    },
}

PAIRS = [
    {"id": "E-flip", "type": "flip", "cases": ["E1_long_product", "E2_gc_product"]},
]
