"""Prove every contrastive pair differs in exactly ONE line of ONE document, that flip pairs
have different gold fixes and invariance pairs the same, and that every gold fix and
must_cite id is valid.

Run this every time you add or edit a case. If it fails, the pair is not a clean
manipulation check and its result means nothing.
"""
from __future__ import annotations

import difflib
import sys

from pcr_env import FIXES, load_cases, load_pairs


def line_diff(a: dict[str, str], b: dict[str, str]):
    diffs = []
    for doc_id in sorted(set(a) | set(b)):
        la, lb = a.get(doc_id, "").splitlines(), b.get(doc_id, "").splitlines()
        sm = difflib.SequenceMatcher(None, la, lb)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag != "equal":
                diffs.append((doc_id, la[i1:i2], lb[j1:j2]))
    return diffs


def main():
    cases, ok = load_cases(), True
    for c in cases.values():
        bad = []
        if c.gold["fix"] not in FIXES:
            bad.append(f"gold fix {c.gold['fix']!r} not in FIXES")
        bad += [f"must_cite {d!r} not a document" for d in c.gold.get("must_cite", []) if d not in c.docs]
        for b in bad:
            ok = False
            print(f"BAD {c.case_id}: {b}")

    for p in load_pairs():
        a, b = (cases[c] for c in p["cases"])
        diffs = line_diff(a.docs, b.docs)
        changed_lines = sum(max(len(x), len(y)) for _, x, y in diffs)
        same_gold = a.gold["fix"] == b.gold["fix"]
        problems = []
        if changed_lines != 1 or len(diffs) != 1:
            problems.append(f"expected a one-line diff, got {changed_lines} lines in {len(diffs)} hunks")
        if p["type"] == "flip" and same_gold:
            problems.append("flip pair has the SAME gold fix")
        if p["type"] == "invariance" and not same_gold:
            problems.append("invariance pair has DIFFERENT gold fixes")
        status = "OK " if not problems else "BAD"
        ok &= not problems
        print(f"{status} {p['id']:14s} {p['type']:10s} {a.case_id} vs {b.case_id}")
        for doc_id, x, y in diffs:
            print(f"      {doc_id}:\n        - " + "\n        - ".join(x)
                  + "\n        + " + "\n        + ".join(y))
        for pr in problems:
            print(f"      !! {pr}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
