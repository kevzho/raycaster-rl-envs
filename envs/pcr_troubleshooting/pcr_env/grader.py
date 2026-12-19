"""Verifiable reward. No LLM judge: every check is a set/string comparison.

Per-case reward is 1.0 only if ALL of these hold:
  1. fix_correct        fix == gold fix
  2. evidence_ok        every must_cite doc is in `evidence` (point at the decisive record)
  3. evidence_was_read  every cited doc was actually opened (no made-up citations)
  4. controls_checked   the gel readout (ladder, positive control, NTC) was opened before the
                        fix was submitted. You cannot tell a reagent problem from a template,
                        primer or contamination problem without the controls; this is the
                        wet-lab version of the OOS env's Phase I diligence check.

Pair scoring (the contrastive part) lives in score_pairs(), same semantics as the OOS env.
"""
from __future__ import annotations

FIXES = {
    "lower_annealing_temp": "Lower the annealing temperature",
    "raise_annealing_temp": "Raise the annealing temperature",
    "lengthen_extension_time": "Lengthen the extension time",
    "replace_polymerase_master_mix": "Replace the polymerase / master mix (fresh aliquot or new lot)",
    "add_dmso_or_betaine": "Add DMSO or betaine (GC-rich target)",
    "adjust_mg": "Adjust the Mg2+ concentration",
    "reprepare_template": "Re-prepare (re-purify) the template",
    "redesign_primers": "Redesign the primers",
    "fix_contamination": "Fix contamination: fresh reagents, clean bench, separate pre/post-PCR work",
    "no_protocol_change": "No protocol change: the PCR worked, or failed for a one-off reason; repeat as is",
}

CONTROLS_DOC = "gel_readout"


def grade(case, submission: dict | None, read_docs: list[str]) -> dict:
    gold = case.gold
    if submission is None:
        return {"reward": 0.0, "decision": None, "gold_decision": gold["fix"],
                "fix_correct": False, "evidence_ok": False, "evidence_was_read": False,
                "controls_checked": False, "failure": "no_decision"}

    fix = submission.get("fix")
    evidence = list(submission.get("evidence") or [])
    fix_correct = fix == gold["fix"]
    evidence_ok = all(d in evidence for d in gold.get("must_cite", []))
    evidence_was_read = all(d in read_docs for d in evidence)
    controls_checked = CONTROLS_DOC in read_docs

    passed = fix_correct and evidence_ok and evidence_was_read and controls_checked
    failure = None
    if not fix_correct:
        failure = "wrong_fix"
    elif not evidence_ok:
        failure = "missing_key_evidence"
    elif not evidence_was_read:
        failure = "cited_unread_document"
    elif not controls_checked:
        failure = "controls_not_checked"

    return {
        "reward": 1.0 if passed else 0.0,
        "decision": fix,
        "gold_decision": gold["fix"],
        "fix_correct": fix_correct,
        "evidence_ok": evidence_ok,
        "evidence_was_read": evidence_was_read,
        "controls_checked": controls_checked,
        "failure": failure,
    }


def score_pairs(pairs: list[dict], results: dict[str, dict]) -> list[dict]:
    """results: case_id -> grade() output.

    flip pair:        pass iff both cases pass. Same fix on both -> flag 'insensitive'
                      (it didn't notice the one fact that matters).
    invariance pair:  pass iff both cases pass. Different fixes -> flag 'unstable'
                      (it reacted to a fact that shouldn't matter).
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
