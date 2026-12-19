# How to write a new scenario (about 45 min each once you've done one)

## Checklist
1. **Pick one real Phase I cause** from the FDA guidance (standard, reagent, instrument,
   calculation, sample prep, integration, system suitability).
2. **Check the direction of effect.** Would this error push the result the way the OOS went?
   (An expired standard → result reads *high*. A balance reading high → assay reads *low*.)
   If it can't explain the OOS, it isn't the cause. That can be a good *trap* case.
3. **Write the base documents.** Copy `oos_env/cases/scenario_a.py` as a template. Fill in
   the document ids your scenario needs. Put the decisive fact in a document *other than* the OOS notice, so the
   agent has to go and look.
4. **Add a distractor that's present in both variants**, such as a manufacturing deviation, an
   unused expired item, or a plausible but undocumented cause. Without distractors, the cases
   are too easy.
5. **Write the flip edit:** one `(doc_id, old_text, new_text)` change that flips the gold answer.
6. **Write the invariance edit:** one change that looks important but isn't.
7. **Gold answers.** Every gold has `decision` and `cause_category` (a list of accepted
   categories; `["none"]` for Phase II). Lab-error cases also need `must_cite` (the smallest set
   of documents that proves the error). Phase II cases need nothing extra; the grader checks
   Phase I diligence. Set `RETEST_RESULT` (a passing retest: the trap) and, if the scenario adds
   Phase I records, `PHASE_I_DOCS`. Two-stage cases set `LATE_DOC` and a `gold["preliminary"]`.
   Add the case to `docs/GOLD_REVIEW.md`.
8. **Write the `explanation`** in 2 sentences, citing the guidance logic. If you can't, the case
   is ambiguous.
9. Register the scenario in `oos_env/cases/__init__.py` (`SCENARIOS` list) and add its doc
   titles if you used new ids.
10. Run `python3 validate_cases.py` and `python3 run_eval.py --agent oracle`. Both must be clean.
11. Have a teammate solve it **blind**. Do they agree with your gold?

## Smells (fix or delete the case)
- The answer is in the OOS notice itself, so there's nothing to investigate.
- A keyword like "FAIL" or "expired" appears *only* in the lab-error variant. A pattern matcher
  gets it for free; give the other variant a harmless "FAIL" or "expired" too.
- Two reasonable QA people would disagree on the gold answer.
- The pair differs in more than one fact (`validate_cases.py` catches this).
- Real company, product or person names. Keep everything fictional.
