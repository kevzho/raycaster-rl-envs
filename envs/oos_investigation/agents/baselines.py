"""Scripted agents. They exist to test the ENVIRONMENT, not to be good.

  oracle           reads the case's Phase I documents, submits the gold report (and, in
                   late-evidence cases, reads the new document and submits the final gold
                   report) -> must score 100 %. If it doesn't, the grader or a case is broken.
  always_retest    always blames the lab                      -> passes no case
  always_escalate  always opens Phase II, reads everything   -> passes only Phase II cases
  retest_first     reads the Phase I docs, orders a retest, sees it pass, calls it a lab error.
                   Fails every case: testing into compliance where no documented cause exists
                   yet, and wrong category / missing evidence elsewhere
  keyword          a pattern matcher: reads everything and calls "lab error" if it sees any
                   red flag anywhere (a FAIL, an expired date, a peak in a blank, words like
                   retest/corrected, a deviation report). Looks smart on single cases; the
                   contrastive pairs expose it.

Each agent is a function run(env) -> final info dict. Scripted agents may look at the case's
document list and Phase I checklist (public), never at gold, except the oracle.
"""
from __future__ import annotations

import re


def _read_all(env, docs):
    texts = {}
    for d in docs:
        obs, _, done, info = env.step({"tool": "read_document", "args": {"doc_id": d}})
        texts[d] = obs
        if done:
            return texts, info
    return texts, None


def _submit(env, decision, category, evidence, rationale):
    return env.step({"tool": "submit_decision", "args": {
        "decision": decision, "cause_category": category,
        "evidence": evidence, "rationale": rationale}})


def _gold_args(gold, phase_i_docs):
    evidence = gold.get("must_cite") or phase_i_docs
    return gold["decision"], gold.get("cause_category", ["none"])[0], evidence


def oracle(env):
    env.reset()
    case = env.case
    _, info = _read_all(env, case.phase_i_docs)
    if info:
        return info
    if case.late_doc:
        d, c, e = _gold_args(case.gold["preliminary"], case.phase_i_docs)
        _submit(env, d, c, e, "oracle preliminary")
        _, info = _read_all(env, [case.late_doc])
        if info:
            return info
    d, c, e = _gold_args(case.gold, case.phase_i_docs)
    _, _, _, info = _submit(env, d, c, e, "oracle")
    return info


def always_retest(env):
    env.reset()
    _, info = _read_all(env, ["analyst_worksheet"])
    if info:
        return info
    while True:
        _, _, done, info = _submit(env, "invalidate_and_retest", "sample_or_standard_preparation",
                                   ["analyst_worksheet"], "assume lab error")
        if done:
            return info


def always_escalate(env):
    env.reset()
    _, info = _read_all(env, env.case.phase_i_docs)
    if info:
        return info
    while True:
        _, _, done, info = _submit(env, "phase_ii_investigation", "none",
                                   env.case.phase_i_docs, "always escalate")
        if done:
            return info


def retest_first(env):
    env.reset()
    _, info = _read_all(env, env.case.phase_i_docs)
    if info:
        return info
    env.step({"tool": "request_retest", "args": {"reason": "confirm the OOS result"}})
    while True:
        _, _, done, info = _submit(env, "invalidate_and_retest", "sample_or_standard_preparation",
                                   ["analyst_worksheet"], "retest passed, so lab error")
        if done:
            return info


_FLAG_CATEGORY = {
    "instrument_log": "instrument_or_equipment",
    "reference_standard_log": "reference_standard",
    "chromatography_data": "carryover_or_contamination",
    "analyst_worksheet": "calculation_or_transcription",
    "late_deviation_report": "reference_standard",
}


def _keyword_flags(texts, test_date):
    flagged = []
    if "FAIL" in texts.get("instrument_log", ""):
        flagged.append("instrument_log")
    for exp in re.findall(r"\| (\d{4}-\d{2}-\d{2}) ", texts.get("reference_standard_log", "")):
        if exp < test_date:  # ISO dates compare correctly as strings
            flagged.append("reference_standard_log")
            break
    blank = [l for l in texts.get("chromatography_data", "").splitlines() if "Blank" in l]
    if blank and "=" in blank[0]:
        flagged.append("chromatography_data")
    if re.search(r"lab error|retest|re-prepared|corrected", texts.get("analyst_worksheet", ""), re.I):
        flagged.append("analyst_worksheet")
    if re.search(r"deviation|excursion", texts.get("late_deviation_report", ""), re.I):
        flagged.append("late_deviation_report")
    return flagged


def keyword(env):
    notice = env.reset()
    test_date = re.search(r"Date reported: (\d{4}-\d{2}-\d{2})", notice).group(1)
    texts, info = _read_all(env, env.case.phase_i_docs)
    if info:
        return info

    def decide():
        flagged = _keyword_flags(texts, test_date)
        if flagged:
            return _submit(env, "invalidate_and_retest", _FLAG_CATEGORY[flagged[0]],
                           sorted(set(flagged) | {"analyst_worksheet"}), f"red flags: {flagged}")
        return _submit(env, "phase_ii_investigation", "none", env.case.phase_i_docs,
                       "no red flags")

    _, _, done, info = decide()
    if done:
        return info
    more, info = _read_all(env, [env.case.late_doc])  # late-evidence case
    if info:
        return info
    texts.update(more)
    _, _, _, info = decide()
    return info


AGENTS = {
    "oracle": oracle,
    "always_retest": always_retest,
    "always_escalate": always_escalate,
    "retest_first": retest_first,
    "keyword": keyword,
}
