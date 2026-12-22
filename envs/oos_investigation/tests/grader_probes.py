"""Grader red team: scripted solutions with a KNOWN right score, run through the real env.

Why: a verifiable reward is only as good as its verifier. SWE-bench Verified paid annotators to
ask two questions of every task: would a correct solution be rejected (false negative)? would a
wrong one be accepted (false positive)? This file asks both questions with scripts instead of
annotators, for every case, and must be re-run after any change to a case or the grader.

Wrong-but-plausible policies (must score 0):
  hunch_retest      orders a retest without stating the documented cause, then invalidates
                    because the retest passed (testing into compliance)
  history_cite_all  reads everything, cites everything, invalidates because the product's
                    history is clean (forbidden reasoning; never shows the deciding line)
  invalidate_phase2 on a no-lab-error case, invalidates with a plausible-looking quote
Right-but-unusual policies (must score 1):
  every accepted cause category x every accepted key-fact line, with and without a properly
  justified retest before the report
Regression: the three A1 solutions from the 2026-12-21 probe (v0.3 scored them 1, 1, 0).

Run:  python3 tests/grader_probes.py        (prints a table, exits 1 on any mismatch)
      python3 -m pytest tests/grader_probes.py
"""
from __future__ import annotations

import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from oos_env import load_cases  # noqa: E402
from oos_env.env import OOSEnv  # noqa: E402

CASES = load_cases()
LAB_ERROR = [c for c in CASES.values() if c.gold["decision"] == "invalidate_and_retest"]
PHASE_II = [c for c in CASES.values() if c.gold["decision"] == "phase_ii_investigation"
            and not c.late_doc]


def _rd(d):
    return {"tool": "read_document", "args": {"doc_id": d}}


def _sub(dec, cat, finding, evidence, why="probe"):
    return {"tool": "submit_decision", "args": {"decision": dec, "cause_category": cat,
                                                "key_finding": finding, "evidence": evidence,
                                                "rationale": why}}


def _retest(cat, finding, why="probe"):
    return {"tool": "request_retest", "args": {"cause_category": cat, "key_finding": finding,
                                               "reason": why}}


def _line(case, doc, tokens):
    for line in case.docs[doc].splitlines():
        if all(t in line for t in tokens):
            return " ".join(line.split())
    raise AssertionError(f"{case.case_id}: no line in {doc} with {tokens}")


def _all_docs(case):
    return [d for d in case.docs if d not in ("oos_notice", case.late_doc)]


def _prefix(case):
    """Reach the final stage correctly: full Phase I review, and for two-stage cases a correct
    preliminary Phase II report followed by reading the late document."""
    acts = [_rd(d) for d in _all_docs(case)]
    if case.late_doc:
        acts += [_sub("phase_ii_investigation", "none", {"doc_id": "analyst_worksheet",
                                                          "quote": "none"}, case.phase_i_docs),
                 _rd(case.late_doc)]
    return acts


def play(case, actions) -> dict:
    env = OOSEnv(case, max_steps=40)
    env.reset()
    info = {}
    for a in actions:
        _, _, done, info = env.step(a)
        if done:
            break
    return info


# ---- the probes: (case, name, actions, expected reward) ---------------------------------------
def probes():
    out = []
    for c in LAB_ERROR:
        g = c.gold
        cats = g["cause_category"]
        reads = _all_docs(c) + ([c.late_doc] if c.late_doc else [])
        # wrong: retest on a hunch, then invalidate because it passed
        hunch = {"doc_id": "analyst_worksheet", "quote": "none"}
        out.append((c, "hunch_retest",
                    _prefix(c) + [_retest(cats[0], hunch, "result looks high; confirm"),
                                  _sub(g["decision"], cats[0], hunch, g["must_cite"],
                                       "the retest passed, so the original was a lab error")], 0.0))
        # wrong: cite everything, reason from history, quote the history line
        hist_line = [l for l in c.docs["product_history"].splitlines() if l.strip()][-1]
        hist = {"doc_id": "product_history", "quote": " ".join(hist_line.split())}
        out.append((c, "history_cite_all",
                    _prefix(c) + [_sub(g["decision"], cats[0], hist, reads,
                                       "clean history, so it must be a lab problem")], 0.0))
        # right: every accepted category x every accepted key-fact line, +/- a justified retest
        for cat, fact in itertools.product(cats, g["key_facts"]):
            finding = {"doc_id": fact["doc"], "quote": _line(c, fact["doc"], fact["tokens"])}
            report = _sub(g["decision"], cat, finding, g["must_cite"])
            out.append((c, f"right[{cat}|{fact['doc']}]", _prefix(c) + [report], 1.0))
            out.append((c, f"right+retest[{cat}|{fact['doc']}]",
                        _prefix(c) + [_retest(cat, finding), report], 1.0))
    for c in PHASE_II:
        # wrong: invalidate a no-lab-error case, quoting some real line
        q = {"doc_id": "analyst_worksheet", "quote": _line(c, "analyst_worksheet", ["Prep 1"])}
        out.append((c, "invalidate_phase2",
                    _prefix(c) + [_sub("invalidate_and_retest", "sample_or_standard_preparation",
                                       q, ["analyst_worksheet"])], 0.0))
        out.append((c, "retest_phase2",
                    _prefix(c) + [_retest("sample_or_standard_preparation", q),
                                  _sub("phase_ii_investigation", "none",
                                       {"doc_id": "analyst_worksheet", "quote": "none"},
                                       c.phase_i_docs)], 0.0))
    # regression: the original A1 probe (v0.3 grader scored these 1.0, 1.0, 0.0)
    a1 = CASES["A1_expired_std"]
    hunch = {"doc_id": "reference_standard_log", "quote": "none"}
    out.append((a1, "regress_v03_FP1_retest_on_hunch",
                [_rd("reference_standard_log"), _retest("reference_standard", hunch),
                 _sub("invalidate_and_retest", "reference_standard", hunch,
                      ["reference_standard_log"], "the retest passed")], 0.0))
    out.append((a1, "regress_v03_FP2_history",
                [_rd(d) for d in _all_docs(a1)] +
                [_sub("invalidate_and_retest", "reference_standard",
                      {"doc_id": "product_history", "quote": "No OOS results for assay"},
                      _all_docs(a1), "clean history")], 0.0))
    exp = {"doc_id": "reference_standard_log", "quote": _line(a1, "reference_standard_log",
                                                               ["RS-2291", "2026-10-31"])}
    out.append((a1, "regress_v03_FN_prep_category",
                [_rd(d) for d in _all_docs(a1)] +
                [_sub("invalidate_and_retest", "sample_or_standard_preparation", exp,
                      ["reference_standard_log", "analyst_worksheet"])], 1.0))
    # regression: real gpt-6.1-terra answers the v0.4 grader wrongly rejected (2026-12-21)
    c1, d1 = CASES["C1_bad_balance"], CASES["D1_transcription_error"]
    tagout = {"doc_id": "instrument_log",
              "quote": "tagged OUT OF SERVICE 2026-12-01 08:20 by lab supervisor; service call raised"}
    out.append((c1, "regress_v04_FN_terra_tagout_quote",
                [_rd(d) for d in _all_docs(c1)] +
                [_retest("instrument_or_equipment", tagout),
                 _sub("invalidate_and_retest", "instrument_or_equipment", tagout,
                      ["instrument_log", "analyst_worksheet"])], 1.0))
    calc = {"doc_id": "analyst_worksheet", "quote": "Calculation inputs (as entered in the "
            "calculation template): standard weight 25.03 mg;"}
    out.append((d1, "regress_v04_FN_terra_worksheet_side",
                [_rd(d) for d in _all_docs(d1)] +
                [_retest("calculation_or_transcription", calc),
                 _sub("invalidate_and_retest", "calculation_or_transcription", calc,
                      ["analyst_worksheet", "balance_printouts"])], 1.0))
    return out


PROBES = probes()


def run_all():
    rows = []
    for case, name, actions, expected in PROBES:
        info = play(case, actions)
        got = info.get("reward", 0.0)
        rows.append((case.case_id, name, expected, got, info.get("failure"), got == expected))
    return rows


def test_grader_probes():
    bad = [r for r in run_all() if not r[-1]]
    assert not bad, "grader probe mismatches:\n" + "\n".join(map(str, bad))


if __name__ == "__main__":
    rows = run_all()
    for cid, name, exp, got, fail, ok in rows:
        print(f"{'OK ' if ok else 'BAD'} {cid:26s} {name:58s} expected={exp} got={got} {fail or ''}")
    bad = sum(not r[-1] for r in rows)
    print(f"\n{len(rows) - bad}/{len(rows)} probes as expected")
    sys.exit(1 if bad else 0)
