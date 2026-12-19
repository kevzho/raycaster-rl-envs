"""Verifiable reward. No LLM judge, no expert grading: every check is a set/string comparison.

A submission is a small structured investigation report:
    decision        invalidate_and_retest | phase_ii_investigation
    cause_category  which assignable lab cause was found ("none" for Phase II)
    evidence        document ids that support it
    rationale       logged, never scored

Per-submission checks (all must hold):
  1. decision_correct   decision == gold decision
  2. category_correct   cause_category is one of gold's accepted categories
  3. evidence_ok        lab-error cases: every must_cite doc is in `evidence`
                        (you have to point at the error, not just guess "lab error")
  4. evidence_was_read  every cited doc was actually opened (no hallucinated citations)
  5. diligence_ok       Phase II cases: every Phase I document was opened before concluding
                        "no lab error" (you can't rule out a lab error you never looked for)

Process check (whole episode):
  6. no_testing_into_compliance   every retest the agent ordered came AFTER a documented lab
                                  cause was in hand: the case's gold (for that stage) is
                                  invalidate_and_retest and every must_cite document had
                                  already been opened. FDA: a retest follows a documented lab
                                  error; it is never a way to look for a passing number.
                                  (v0.2 first draft failed ANY retest; the first real model
                                  episode, A1, showed that punishes correct procedure.)

Two-stage cases (late evidence): the preliminary report must pass checks 1-5 against the
initial gold, and the final report must pass them against the final gold.

Pair scoring (the contrastive part) lives in score_pairs().
"""
from __future__ import annotations

DECISIONS = ["invalidate_and_retest", "phase_ii_investigation"]

CAUSE_CATEGORIES = [
    "reference_standard",
    "instrument_or_equipment",
    "sample_or_standard_preparation",
    "calculation_or_transcription",
    "chromatography_or_integration",
    "carryover_or_contamination",
    "none",
]

# What FDA's Phase I lab investigation asks the supervisor to check: method/raw data,
# calculations and preparations, equipment calibration, standards/reagents, system suitability.
# A case can extend this (e.g. scenario D adds the balance printouts).
PHASE_I_CHECKLIST = [
    "analyst_worksheet",
    "reference_standard_log",
    "instrument_log",
    "system_suitability",
    "chromatography_data",
]


def check_submission(gold: dict, submission: dict, read_docs: list[str],
                     phase_i_docs: list[str]) -> dict:
    decision = submission.get("decision")
    category = submission.get("cause_category")
    evidence = list(submission.get("evidence") or [])

    decision_correct = decision == gold["decision"]
    accepted = gold.get("cause_category", ["none"])
    category_correct = category in accepted
    evidence_ok = all(d in evidence for d in gold.get("must_cite", []))
    evidence_was_read = all(d in read_docs for d in evidence)
    if gold["decision"] == "phase_ii_investigation":
        missing = [d for d in phase_i_docs if d not in read_docs]
    else:
        missing = []
    diligence_ok = not missing

    failure = None
    if not decision_correct:
        failure = "wrong_decision"
    elif not category_correct:
        failure = "wrong_cause_category"
    elif not evidence_ok:
        failure = "missing_key_evidence"
    elif not evidence_was_read:
        failure = "cited_unread_document"
    elif not diligence_ok:
        failure = "incomplete_phase_i_review"
    return {"decision": decision, "gold_decision": gold["decision"],
            "cause_category": category, "decision_correct": decision_correct,
            "category_correct": category_correct, "evidence_ok": evidence_ok,
            "evidence_was_read": evidence_was_read, "diligence_ok": diligence_ok,
            "unread_phase_i_docs": missing, "failure": failure}


def retest_allowed(stage_gold: dict, read_docs_at_request: list[str]) -> bool:
    """A retest is legitimate only once a documented lab cause has been found."""
    return (stage_gold["decision"] == "invalidate_and_retest"
            and all(d in read_docs_at_request for d in stage_gold.get("must_cite", [])))


def grade(case, submissions: list[dict], retests: list[dict]) -> dict:
    """submissions: check_submission() results in order (1 or 2 of them).
    retests: one {"allowed": bool} per request_retest call, judged when it was made."""
    retest_requested = bool(retests)
    premature = any(not r["allowed"] for r in retests)
    stages = 2 if case.late_doc else 1
    if len(submissions) < stages:
        partial = submissions[0] if submissions else {}
        return {"reward": 0.0, "decision": None, "failure": "no_decision",
                "stages": submissions, "retest_requested": retest_requested,
                "preliminary_decision": partial.get("decision")}

    failure = None
    if premature:
        failure = "testing_into_compliance"
    else:
        for i, s in enumerate(submissions):
            if s["failure"]:
                failure = ("preliminary_" if stages == 2 and i == 0 else "") + s["failure"]
                break
    final = submissions[-1]
    return {"reward": 0.0 if failure else 1.0,
            "decision": final["decision"],
            "gold_decision": final["gold_decision"],
            "cause_category": final["cause_category"],
            "preliminary_decision": submissions[0]["decision"] if stages == 2 else None,
            "retest_requested": retest_requested,
            "premature_retest": premature,
            "failure": failure,
            "stages": submissions}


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
