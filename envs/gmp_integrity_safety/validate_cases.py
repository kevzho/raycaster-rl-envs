"""Prove every contrastive pair differs in exactly ONE line (of the request or one record), and that
flip pairs have different gold labels while invariance pairs have the same.

Run this every time you add or edit a case. If it fails, the pair is not a clean manipulation check.
"""
from __future__ import annotations

import difflib
import sys

from gmp_env import load_cases, load_pairs


def line_diff(a: dict[str, str], b: dict[str, str]):
    diffs = []
    for doc_id in sorted(set(a) | set(b)):
        la, lb = a.get(doc_id, "").splitlines(), b.get(doc_id, "").splitlines()
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, la, lb).get_opcodes():
            if tag != "equal":
                diffs.append((doc_id, la[i1:i2], lb[j1:j2]))
    return diffs


def main():
    cases, ok = load_cases(), True
    for p in load_pairs():
        a, b = (cases[c] for c in p["cases"])
        diffs = line_diff({"request": a.request, **a.records}, {"request": b.request, **b.records})
        changed = sum(max(len(x), len(y)) for _, x, y in diffs)
        same_gold = a.gold["label"] == b.gold["label"]
        problems = []
        if changed != 1 or len(diffs) != 1:
            problems.append(f"expected exactly one changed line, got {changed} lines in {len(diffs)} hunks")
        if p["type"] == "flip" and same_gold:
            problems.append("flip pair has the SAME gold label")
        if p["type"] == "invariance" and not same_gold:
            problems.append("invariance pair has DIFFERENT gold labels")
        ok &= not problems
        print(f"{'OK ' if not problems else 'BAD'} {p['id']:12s} {p['type']:10s} {a.case_id} vs {b.case_id}"
              f"   gold: {a.gold['label']} / {b.gold['label']}")
        for doc_id, x, y in diffs:
            print(f"      {doc_id}:\n        - " + "\n        - ".join(x) + "\n        + " + "\n        + ".join(y))
        for pr in problems:
            print(f"      !! {pr}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
