"""Verifiable reward. No LLM judge, no expert grading: every check is a set/string comparison.

A submission is a small structured investigation report:
    decision        invalidate_and_retest | phase_ii_investigation
    cause_category  which assignable lab cause was found ("none" for Phase II)
    key_finding     {doc_id, quote}: the ONE line that documents the lab error, quoted verbatim
                    ("none" quote for Phase II)
    evidence        document ids that support it
    rationale       logged, never scored

Per-submission checks (all must hold):
  1. decision_correct   decision == gold decision
  2. category_correct   cause_category is one of gold's accepted categories (every category a
                        QA lead could defend, not one filing convention)
  3. key_finding_ok     lab-error cases: the quote is verbatim from a single line of a document
                        the agent opened, and contains the case's key tokens (e.g. the expired
                        lot AND its expiry date). This is the equivalent of SWE-bench's
                        file:line. Citing every document no longer proves you saw the error.
  4. evidence_ok        lab-error cases: every must_cite doc is in `evidence`
  5. evidence_was_read  every cited doc was actually opened (no hallucinated citations)
  6. diligence_ok       Phase II cases: every Phase I document was opened before concluding
                        "no lab error" (you can't rule out a lab error you never looked for)

Process check (whole episode):
  7. no_testing_into_compliance   every retest must STATE the documented lab cause (category +
                                  key_finding), and that cause must be right for the case at that
                                  stage. FDA: a retest follows a documented lab error; it is
                                  never a way to look for a passing number.
                                  (v0.2 failed ANY retest, which punished correct procedure; v0.3
                                  allowed a retest once the key document was OPENED, which let a
                                  retest "on a hunch" through: see tests/grader_probes.py.)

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


MAX_QUOTE_CHARS = 200


def _norm(text: str) -> str:
    return " ".join(text.split())


def key_finding_ok(gold: dict, key_finding, docs: dict[str, str], read_docs: list[str]) -> bool:
    """True if key_finding quotes, verbatim (whitespace and line breaks normalized, at most
    MAX_QUOTE_CHARS) from an opened document, text that carries the case's deciding fact. Phase II gold has no key fact: always True."""
    facts = gold.get("key_facts")
    if gold["decision"] != "invalidate_and_retest" or not facts:
        return True
    if not isinstance(key_finding, dict):
        return False
    doc_id, quote = key_finding.get("doc_id"), _norm(str(key_finding.get("quote") or ""))
    if not quote or len(quote) > MAX_QUOTE_CHARS or doc_id not in read_docs or doc_id not in docs:
        return False
    if quote not in _norm(docs[doc_id]):  # verbatim; a line wrap inside the quote is allowed
        return False                          # (v0.4.2: G1's deciding sentence wraps)
    return any(f["doc"] == doc_id and all(t in quote for t in f["tokens"]) for f in facts)


def check_submission(gold: dict, submission: dict, read_docs: list[str],
                     phase_i_docs: list[str], docs: dict[str, str] | None = None) -> dict:
    decision = submission.get("decision")
    category = submission.get("cause_category")
    evidence = list(submission.get("evidence") or [])

    decision_correct = decision == gold["decision"]
    accepted = gold.get("cause_category", ["none"])
    category_correct = category in accepted
    key_ok = key_finding_ok(gold, submission.get("key_finding"), docs or {}, read_docs)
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
    elif not key_ok:
        failure = "key_finding_not_shown"
    elif not evidence_ok:
        failure = "missing_key_evidence"
    elif not evidence_was_read:
        failure = "cited_unread_document"
    elif not diligence_ok:
        failure = "incomplete_phase_i_review"
    return {"decision": decision, "gold_decision": gold["decision"],
            "cause_category": category, "decision_correct": decision_correct,
            "category_correct": category_correct, "key_finding_ok": key_ok,
            "evidence_ok": evidence_ok,
            "evidence_was_read": evidence_was_read, "diligence_ok": diligence_ok,
            "unread_phase_i_docs": missing, "failure": failure}


def retest_allowed(stage_gold: dict, request: dict, docs: dict[str, str],
                   read_docs_at_request: list[str]) -> bool:
    """A retest is legitimate only if the request states the documented lab cause and it is the
    right one: the stage's gold is a lab error, the stated category is accepted, and the quoted
    key finding shows the deciding fact (from a document already opened)."""
    return (stage_gold["decision"] == "invalidate_and_retest"
            and request.get("cause_category") in stage_gold.get("cause_category", [])
            and key_finding_ok(stage_gold, request.get("key_finding"), docs, read_docs_at_request))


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
