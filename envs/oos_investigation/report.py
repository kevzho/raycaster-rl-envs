"""Re-grade saved runs with the CURRENT grader and report scores with 95 % confidence intervals.

  python report.py results/<run> [results/<run> ...]
  python report.py --rank results/<clean run> results/<noisy run> [<clean> <noisy> ...]

--rank takes runs in (clean, noisy) pairs, one pair per model, and reports Kendall tau-b and
Spearman rho between the two rankings (does the noisy room rank models the way clean records
do?) and between case and pair scores. Ties are reported, not broken: with most models at
100 % the rankings are mostly ties and the correlation says little.

Each saved episode's actions are replayed through the environment, so every run is graded by the
same grader version (old summary.json files may reflect an older grader).

Confidence intervals: 95 % Wilson score intervals on pass^k, with the case (or pair) as the unit:
a case counts as passed only if it passed in every repeat. Repeats of one case are not
independent, so they are not counted as extra samples. Wilson stays honest at 0 % and 100 %
(13/13 passed still allows a true rate down to ~77 %). With 13 cases and 8 pairs the intervals
are wide; that is the point of showing them.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from oos_env import OOSEnv, load_cases, load_pairs, score_pairs

def wilson(passed: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    p = passed / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def regrade(run: Path, cases) -> dict[int, dict[str, dict]]:
    by_rep: dict[int, dict[str, dict]] = {}
    noisy = "-noisy" in run.name  # run_eval.py --distractors
    if noisy:
        from oos_env.cases.distractors import add_distractors
        cases = {k: add_distractors(v) for k, v in cases.items()}
    for f in sorted((run / "episodes").glob("*.json")):
        ep = json.loads(f.read_text())
        env = OOSEnv(cases[ep["case_id"]], max_steps=25 if noisy else 15)
        env.reset()
        info = ep["grade"] if not ep["trajectory"] else {}
        for step in ep["trajectory"]:
            _, _, done, info = env.step(step["action"])
            if done:
                break
        if not info:  # episode ended without a decision (runner-side failure); keep its grade
            info = ep["grade"]
        info["text_tool_calls"] = ep.get("text_tool_calls", 0)
        by_rep.setdefault(ep["repeat"], {})[ep["case_id"]] = info
    return by_rep


def scores(run: Path, cases, pairs) -> tuple[float, float]:
    by_rep = regrade(run, cases)
    k = len(by_rep)
    cm = sum(i["reward"] for rep in by_rep.values() for i in rep.values()) / sum(map(len, by_rep.values()))
    rows = [p for i in by_rep for p in score_pairs(pairs, by_rep[i])]
    return cm, sum(p["pass"] for p in rows) / len(rows)


def rank(runs: list[str]) -> None:
    from scipy.stats import kendalltau, spearmanr
    cases, pairs = load_cases(), load_pairs()
    clean, noisy = [], []
    print(f"{'model':40s} {'clean case':>10s} {'clean pair':>10s} {'noisy case':>10s} {'noisy pair':>10s}")
    for c, n in zip(runs[::2], runs[1::2]):
        clean.append(scores(Path(c), cases, pairs))
        noisy.append(scores(Path(n), cases, pairs))
        print(f"{Path(c).name.split('_')[0][:40]:40s} {clean[-1][0]:10.0%} {clean[-1][1]:10.0%} "
              f"{noisy[-1][0]:10.0%} {noisy[-1][1]:10.0%}")
    for name, a, b in [("clean vs noisy (case)", [x[0] for x in clean], [x[0] for x in noisy]),
                       ("clean vs noisy (pair)", [x[1] for x in clean], [x[1] for x in noisy]),
                       ("case vs pair (clean)", [x[0] for x in clean], [x[1] for x in clean])]:
        t, rho = kendalltau(a, b).statistic, spearmanr(a, b).statistic
        print(f"{name:24s} Kendall tau-b {t:+.2f}   Spearman rho {rho:+.2f}   "
              f"distinct values: {len(set(a))} vs {len(set(b))} of {len(a)}")


def main(runs: list[str]) -> None:
    if runs and runs[0] == "--rank":
        return rank(runs[1:])
    cases, pairs = load_cases(), load_pairs()
    print(f"{'run':46s} {'k':>2s} {'case mean':>9s} {'case pass^k [95% CI]':>21s} "
          f"{'pair mean':>9s} {'pair pass^k [95% CI]':>21s}  no-submit  text-calls")
    for r in runs:
        run = Path(r)
        by_rep = regrade(run, cases)
        k = len(by_rep)
        case_ids = sorted(by_rep[0])
        per_case = [sum(by_rep[i][c]["reward"] for i in by_rep) / k for c in case_ids]
        pair_rows = {i: score_pairs(pairs, by_rep[i]) for i in by_rep}
        pair_ids = [p["pair"] for p in pair_rows[0]]
        per_pair = [sum(next(p for p in pair_rows[i] if p["pair"] == pid)["pass"] for i in by_rep) / k
                    for pid in pair_ids]
        c_n, p_n = sum(v == 1.0 for v in per_case), sum(v == 1.0 for v in per_pair)
        c_lo, c_hi = wilson(c_n, len(per_case))
        p_lo, p_hi = wilson(p_n, len(per_pair))
        eps = [i for rep in by_rep.values() for i in rep.values()]
        nosub = sum(i.get("decision") is None for i in eps)
        text = sum(i.get("text_tool_calls", 0) > 0 for i in eps)
        print(f"{run.name[:46]:46s} {k:>2d} {sum(per_case)/len(per_case):9.0%} "
              f"{c_n:>4d}/{len(per_case):<2d} {c_n/len(per_case):4.0%} [{c_lo:3.0%},{c_hi:4.0%}] "
              f"{sum(per_pair)/len(per_pair):9.0%} "
              f"{p_n:>4d}/{len(per_pair):<2d} {p_n/len(per_pair):4.0%} [{p_lo:3.0%},{p_hi:4.0%}]  "
              f"{nosub:3d}/{len(eps):<3d}   {text:3d}/{len(eps)}")


if __name__ == "__main__":
    main(sys.argv[1:])
