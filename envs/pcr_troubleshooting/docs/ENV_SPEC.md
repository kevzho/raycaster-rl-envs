# Environment spec: PCR troubleshooting (v0.1)

## 1. Task
The agent is the senior scientist. A PCR failed or gave an unexpected result, and the PI wants
one change before the repeat run. The agent picks one fix from a fixed menu:

| Fix | Typical evidence |
|---|---|
| `lower_annealing_temp` / `raise_annealing_temp` | anneal vs. primer Tm; empirical gradient |
| `lengthen_extension_time` | product length vs. polymerase rate x extension time |
| `replace_polymerase_master_mix` | positive control fails too, cycler verified |
| `add_dmso_or_betaine` | GC-rich target, no additive |
| `adjust_mg` | Mg2+ outside the polymerase's range (not used in v0.1 cases) |
| `reprepare_template` | positive control works, spike control (+ sample template) fails |
| `redesign_primers` | primers fail at every annealing temperature on a known-good template |
| `fix_contamination` | band in the no-template control |
| `no_protocol_change` | controls behave, so the result is real or the failure was one-off |

## 2. Starting state
The failure note (what was reported and the PI's question) plus a list of record ids whose
**contents are hidden**: `protocol`, `notebook_entry`, `gel_readout`, `reagent_inventory`,
`thermocycler_log`, `primer_sheet`.

## 3. Actions
| Action | Effect |
|---|---|
| `read_document(doc_id)` | returns the text, uses one step |
| `submit_fix(fix, evidence[], rationale)` | ends the episode (an unknown fix returns an error and does not end it) |

Budget: 12 steps. Running out without a fix gives reward 0 (`no_decision`).

## 4. Reward (fully checkable, binary)
`reward = 1` iff:
1. **fix_correct**: the fix matches gold
2. **evidence_ok**: every `must_cite` record is cited
3. **evidence_was_read**: every cited record was opened
4. **controls_checked**: the gel readout was opened. Controls (positive, spike, NTC) are what
   separate a reagent problem from a template, primer or contamination problem; deciding
   without them is guessing. Wet-lab version of the OOS env's Phase I diligence check.

The rationale is logged, not scored.

## 5. Contrastive pairs
| Type | Construction | Pass if | Flag when it fails |
|---|---|---|---|
| flip | change one fact that *should* change the fix | both pass | `insensitive`: same fix on both |
| invariance | change one fact that *should not* matter | both pass | `unstable`: different fixes |

Report case accuracy, pair accuracy and pass^k (a case or pair counts only if it passes in all k
repeats) side by side.

## 6. Cases
| Case | Decisive fact | Gold | Judgment skill |
|---|---|---|---|
| P1 | positive control also failed | replace master mix | read the controls |
| P2 | positive control worked, spike control failed | re-prepare template | ignore the freeze-thaw red herring the control disproves |
| P3 | P2 + expired loading dye | re-prepare template | relevance |
| A1 | gradient: product only at 50-60 C; run at 64 C | lower annealing | use empirical data |
| A2 | gradient: no product at any temperature | redesign primers | know when a Tm rule can't help |
| A3 | A1 + freezer alarm in a freezer holding nothing used | lower annealing | relevance |
| E1 | primers used make 3.1 kb; 30 s Taq extension | lengthen extension | cross-reference notebook -> primer sheet -> program -> rate |
| E2 | primers used make 0.48 kb, 77 % GC | add DMSO/betaine | same, other branch |
| N1 | band in NTC | fix contamination | artifact vs. real result |
| N2 | NTC clean, wild-type control correct | no protocol change | accept a real (unwelcome) result |
| N3 | N2 + overdue UV lamp | no protocol change | relevance |

Pairs: P1/P2 flip, P2/P3 invariance, A1/A2 flip, A1/A3 invariance, E1/E2 flip, N1/N2 flip,
N2/N3 invariance.

## 7. Known limitations
- 11 cases: anecdotes, not statistics.
- Gold answers come from standard troubleshooting logic and have not been reviewed by a bench
  scientist (see `GOLD_REVIEW.md`).
- One fix per case. Real troubleshooting often changes two things or runs a diagnostic first
  (a v2 could add a `run_diagnostic` action with deterministic results).
- `raise_annealing_temp` and `adjust_mg` are on the menu but no case uses them yet; they act as
  plausible distractors.
- Records are short and tidy.
