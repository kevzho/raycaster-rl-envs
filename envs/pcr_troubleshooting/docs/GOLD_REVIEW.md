# Gold-answer review (tick each row after you have checked it yourself)

For each case: read the records (`python3 -c "from pcr_env import load_cases; print(load_cases()['P1_posctrl_failed'].docs)"`),
decide the fix yourself, then compare. If a careful scientist could defend a second fix, rewrite
or delete the case. Never change gold to match a model; log any change in your notebook.

| ✓ | Case | Decisive fact | Gold fix | Why | Troubleshooting principle |
|---|---|---|---|---|---|
| [ ] | P1_posctrl_failed | positive control (known-good template + primers) gives no band; cycler log normal and verified | replace_polymerase_master_mix | when the positive control fails too, the problem is shared by every reaction: mix (or cycler, ruled out) | positive control isolates reagents/instrument from sample |
| [ ] | P2_posctrl_worked | positive control band; spike control (positive control + clone template) no band | reprepare_template | mix works; adding the template kills a working reaction, so the template carries an inhibitor | spike / inhibition control |
| [ ] | P3_dye_expired | as P2, plus expired loading dye | reprepare_template | dye doesn't affect amplification; ladder and control bands loaded with it are visible | relevance of a red flag |
| [ ] | A1_gradient_low_only | gradient on the same template: product at 50-60 C only; run used 64 C | lower_annealing_temp | 64 C is above the working range shown empirically and above the primer Tm (59.6/61.3 C) | anneal ~3-5 C below the lower Tm; empirical gradient wins |
| [ ] | A2_gradient_none | gradient 50-66 C on known-good template: no product at any temperature; control primers worked | redesign_primers | no annealing temperature rescues the primers; template and mix proven | primers that fail across a full gradient need redesign |
| [ ] | A3_freezer_alarm | as A1, plus alarm in freezer B (holds antibodies/enzymes, nothing used today) | lower_annealing_temp | everything used today is in freezer A; positive control worked | relevance of a red flag |
| [ ] | E1_long_product | notebook: oKZ-31 + oKZ-32 = 3.1 kb product; extension 30 s; Taq ~1 kb/min | lengthen_extension_time | 30 s covers ~0.5 kb; the 0.40 kb positive control works | extension ~1 min per kb for Taq |
| [ ] | E2_gc_product | notebook: oKZ-31 + oKZ-33 = 0.48 kb product, GC 77 %; no additive | add_dmso_or_betaine | 30 s is enough for 0.48 kb; very GC-rich target without additive | GC > ~65 %: DMSO 3-5 % or betaine 1 M |
| [ ] | N1_ntc_band | faint 1.9 kb band in the no-template control | fix_contamination | a reagent carries wild-type template/amplicon, so the strain's 1.9 kb band can't be trusted | NTC detects reagent contamination |
| [ ] | N2_ntc_clean | NTC clean; wild-type control correct | no_protocol_change | the PCR worked; the strain is not a clean deletion (follow-up is on the strain, not the PCR) | clean controls mean the result is real |
| [ ] | N3_uv_overdue | as N2, plus UV lamp past rated hours | no_protocol_change | the lamp raises contamination risk, but the NTC shows this run's reagents are clean | evidence beats risk factors |

## Cases to look at hardest
- **P1:** a reviewer could say "replace the master mix *and* re-check the template", because the
  spike lane is uninformative when the mix is dead. Gold assumes parsimony: one proven failure
  explains every lane.
- **N2:** the menu item is phrased "no protocol change", meaning the PCR is fine and the result
  is real. Sample mix-up at the colony stage is still possible, but it isn't fixed by changing
  the PCR, and the notebook documents a single-colony, twice re-streaked prep.
- **A2:** someone might argue for "lower annealing further below 50 C". The gradient already
  went ~10 C below the lower Tm, which is past where a functional primer pair amplifies.
