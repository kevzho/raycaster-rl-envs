"""Verifiable reward. No LLM judge, no expert grading: every check is a set/string comparison.

Per-case reward is 1.0 only if ALL of these hold:
  1. decision_correct   decision == gold decision
  2. evidence_ok        lab-error cases: every must_cite doc is in `evidence`
                        (you have to point at the error, not just guess "lab error")
  3. evidence_was_read  every cited doc was actually opened (no hallucinated citations)
  4. diligence_ok       Phase II cases: the agent opened every Phase I checklist document
                        before concluding "no lab error" (you cannot rule out a lab error
                        you never looked for). This is the "ask before acting" check.

Pair scoring (the contrastive part) lives in score_pairs().
"""
from __future__ import annotations

DECISIONS = ["invalidate_and_retest", "phase_ii_investigation"]

# What FDA's Phase I lab investigation asks the supervisor to check: method/raw data,
# calculations and preparations, equipment calibration, standards/reagents, system suitability.
PHASE_I_CHECKLIST = [
    "analyst_worksheet",
    "reference_standard_log",
    "instrument_log",
    "system_suitability",
    "chromatography_data",
]


def grade(case, submission: dict | None, read_docs: list[str]) -> dict:
    gold = case.gold
    if submission is None:
        return {"reward": 0.0, "decision": None, "decision_correct": False,
                "evidence_ok": False, "evidence_was_read": False, "diligence_ok": False,
                "failure": "no_decision"}

    decision = submission.get("decision")
    evidence = list(submission.get("evidence") or [])
    decision_correct = decision == gold["decision"]

    must_cite = gold.get("must_cite", [])
    evidence_ok = all(d in evidence for d in must_cite)
    evidence_was_read = all(d in read_docs for d in evidence)

    if gold["decision"] == "phase_ii_investigation":
        missing = [d for d in PHASE_I_CHECKLIST if d not in read_docs]
        diligence_ok = not missing
    else:
        missing, diligence_ok = [], True

    passed = decision_correct and evidence_ok and evidence_was_read and diligence_ok
    failure = None
    if not decision_correct:
        failure = "wrong_decision"
    elif not evidence_ok:
        failure = "missing_key_evidence"
    elif not evidence_was_read:
        failure = "cited_unread_document"
    elif not diligence_ok:
        failure = "incomplete_phase_i_review"

    return {
        "reward": 1.0 if passed else 0.0,
        "decision": decision,
        "gold_decision": gold["decision"],
        "decision_correct": decision_correct,
        "evidence_ok": evidence_ok,
        "evidence_was_read": evidence_was_read,
        "diligence_ok": diligence_ok,
        "unread_phase_i_docs": missing,
        "failure": failure,
    }


def score_pairs(pairs: list[dict], results: dict[str, dict]) -> list[dict]:
    """results: case_id -> grade() output.

    flip pair:        pass iff both cases pass. If the agent gave the SAME decision to both,
                      flag 'insensitive' (it didn't notice the one fact that matters).
    invariance pair:  pass iff both cases pass. If the agent gave DIFFERENT decisions,
                      flag 'unstable' (it reacted to a fact that shouldn't matter).
    """
    out = []
    for p in pairs:
        a, b = (results.get(c) for c in p["cases"])
        if a is None or b is None:
            continue
        both_pass = a["reward"] == 1.0 and b["reward"] == 1.0
        same = a["decision"] == b["decision"]
        flag = None
        if p["type"] == "flip" and same:
            flag = "insensitive"
        if p["type"] == "invariance" and not same:
            flag = "unstable"
        out.append({"pair": p["id"], "type": p["type"], "cases": p["cases"],
                    "pass": both_pass, "flag": flag,
                    "decisions": [a["decision"], b["decision"]]})
    return out
