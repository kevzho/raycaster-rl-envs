"""Prove every contrastive pair differs in exactly ONE line of ONE document,
and that flip pairs have different gold answers while invariance pairs have the same.

Run this every time you add or edit a case. If it fails, the pair is not a clean
manipulation check and its result means nothing.
"""
from __future__ import annotations

import difflib
import sys

from oos_env import load_cases, load_pairs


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
    for p in load_pairs():
        a, b = (cases[c] for c in p["cases"])
        diffs = line_diff(a.docs, b.docs)
        changed_lines = sum(max(len(x), len(y)) for _, x, y in diffs)
        same_gold = a.gold["decision"] == b.gold["decision"]
        problems = []
        # one "fact" may span a 2-line block (C1 changes both preps' balance) -- allow <= 2
        if not (1 <= changed_lines <= 2) or len(diffs) != 1:
            problems.append(f"expected one small diff, got {changed_lines} lines in {len(diffs)} hunks")
        if p["type"] == "flip" and same_gold:
            problems.append("flip pair has the SAME gold decision")
        if p["type"] == "invariance" and not same_gold:
            problems.append("invariance pair has DIFFERENT gold decisions")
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
