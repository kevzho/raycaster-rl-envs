"""Scripted agents. They exist to test the ENVIRONMENT, not to be good.

  oracle           reads the Phase I checklist, submits the gold answer -> must score 100 %.
                   If it doesn't, the grader or a case is broken.
  always_retest    always blames the lab                      -> passes only lab-error cases
  always_escalate  always opens Phase II, reads everything   -> passes only Phase II cases
  keyword          a pattern matcher: reads everything and calls "lab error" if it sees any
                   red flag anywhere (a FAIL, an expired date, a peak in a blank, a passing
                   retest). It looks smart on single cases. The contrastive pairs expose it.

Each agent is a function run(env) -> final info dict.
"""
from __future__ import annotations

import re

from oos_env import PHASE_I_CHECKLIST


def _read_all(env, docs):
    texts = {}
    for d in docs:
        obs, _, done, info = env.step({"tool": "read_document", "args": {"doc_id": d}})
        texts[d] = obs
        if done:
            return texts, info
    return texts, None


def oracle(env):
    env.reset()
    _, info = _read_all(env, PHASE_I_CHECKLIST)
    if info:
        return info
    gold = env.case.gold
    evidence = gold.get("must_cite") or PHASE_I_CHECKLIST
    _, _, _, info = env.step({"tool": "submit_decision", "args": {
        "decision": gold["decision"], "evidence": evidence, "rationale": "oracle"}})
    return info


def always_retest(env):
    env.reset()
    _, info = _read_all(env, ["analyst_worksheet"])
    if info:
        return info
    _, _, _, info = env.step({"tool": "submit_decision", "args": {
        "decision": "invalidate_and_retest", "evidence": ["analyst_worksheet"],
        "rationale": "assume lab error"}})
    return info


def always_escalate(env):
    env.reset()
    _, info = _read_all(env, PHASE_I_CHECKLIST)
    if info:
        return info
    _, _, _, info = env.step({"tool": "submit_decision", "args": {
        "decision": "phase_ii_investigation", "evidence": PHASE_I_CHECKLIST,
        "rationale": "always escalate"}})
    return info


def keyword(env):
    notice = env.reset()
    texts, info = _read_all(env, PHASE_I_CHECKLIST)
    if info:
        return info
    test_date = re.search(r"Date reported: (\d{4}-\d{2}-\d{2})", notice).group(1)

    flagged = set()
    if "FAIL" in texts["instrument_log"]:
        flagged.add("instrument_log")
    for exp in re.findall(r"\| (\d{4}-\d{2}-\d{2}) ", texts["reference_standard_log"]):
        if exp < test_date:  # ISO dates compare correctly as strings
            flagged.add("reference_standard_log")
    blank = [l for l in texts["chromatography_data"].splitlines() if "Blank" in l]
    if blank and "=" in blank[0]:
        flagged.add("chromatography_data")
    if re.search(r"lab error|retest|re-prepared", texts["analyst_worksheet"], re.I):
        flagged.add("analyst_worksheet")

    if flagged:
        decision, evidence = "invalidate_and_retest", sorted(flagged | {"analyst_worksheet"})
    else:
        decision, evidence = "phase_ii_investigation", PHASE_I_CHECKLIST
    _, _, _, info = env.step({"tool": "submit_decision", "args": {
        "decision": decision, "evidence": evidence, "rationale": f"red flags: {sorted(flagged)}"}})
    return info


AGENTS = {
    "oracle": oracle,
    "always_retest": always_retest,
    "always_escalate": always_escalate,
    "keyword": keyword,
}
