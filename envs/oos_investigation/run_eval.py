"""Run one agent on every case, grade it, score the contrastive pairs, save episodes.

  python run_eval.py --agent oracle
  python run_eval.py --agent keyword
  python run_eval.py --agent claude --model claude-opus-5-5 --repeats 3

Output: results/<agent>_<timestamp>/{summary.json, episodes/<case>_r<n>.json}
"""
from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path

from agents.baselines import AGENTS
from oos_env import OOSEnv, load_cases, load_pairs, score_pairs

RESULTS_DIR = Path(__file__).resolve().parent / "results"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", required=True, choices=[*AGENTS, "claude"])
    ap.add_argument("--model", default=None, help="Claude model id (claude agent only)")
    ap.add_argument("--effort", default="high", help="low|medium|high|xhigh|max (claude only)")
    ap.add_argument("--repeats", type=int, default=1, help="runs per case (use 3+ for models)")
    ap.add_argument("--cases", nargs="*", help="subset of case ids")
    args = ap.parse_args()

    if args.agent == "claude":
        from agents.claude_agent import DEFAULT_MODEL, make_claude_agent
        model = args.model or DEFAULT_MODEL
        agent = make_claude_agent(model=model, effort=args.effort)
        label = f"claude-{model}-{args.effort}"
    else:
        agent, label = AGENTS[args.agent], args.agent

    cases = load_cases()
    if args.cases:
        cases = {k: v for k, v in cases.items() if k in args.cases}

    out = RESULTS_DIR / f"{label}_{time.strftime('%Y%m%d-%H%M%S')}"
    (out / "episodes").mkdir(parents=True, exist_ok=True)

    per_repeat = []  # list of {case_id: info}
    for r in range(args.repeats):
        results = {}
        for cid, case in cases.items():
            env = OOSEnv(case)
            info = agent(env)
            results[cid] = info
            episode = {"case_id": cid, "repeat": r, "gold": case.gold,
                       "explanation": case.explanation, "grade": info,
                       "trajectory": getattr(env, "trajectory", []),
                       "model_text": getattr(env, "transcript", [])}
            (out / "episodes" / f"{cid}_r{r}.json").write_text(json.dumps(episode, indent=2))
            mark = "PASS" if info["reward"] == 1.0 else f"FAIL ({info.get('failure')})"
            print(f"[r{r}] {cid:22s} decision={info.get('decision')!s:24s} {mark}")
        per_repeat.append(results)

    # aggregate
    case_acc = sum(i["reward"] for res in per_repeat for i in res.values()) / max(
        1, sum(len(res) for res in per_repeat))
    pair_rows = [p for res in per_repeat for p in score_pairs(load_pairs(), res)]
    pair_acc = sum(p["pass"] for p in pair_rows) / max(1, len(pair_rows))
    flags = Counter(p["flag"] for p in pair_rows if p["flag"])
    failures = Counter(i.get("failure") for res in per_repeat for i in res.values() if i.get("failure"))

    summary = {"agent": label, "repeats": args.repeats, "case_accuracy": case_acc,
               "pair_accuracy": pair_acc, "pair_flags": dict(flags),
               "failure_types": dict(failures), "pairs": pair_rows}
    (out / "summary.json").write_text(json.dumps(summary, indent=2))

    print("\n=== PAIRS ===")
    for p in pair_rows:
        print(f"{p['pair']:14s} {p['type']:10s} {'PASS' if p['pass'] else 'FAIL':4s} "
              f"{p['flag'] or '':12s} decisions={p['decisions']}")
    print(f"\ncase accuracy: {case_acc:.0%}   pair accuracy: {pair_acc:.0%}")
    print(f"flags: {dict(flags)}   failure types: {dict(failures)}")
    print(f"saved to {out}")


if __name__ == "__main__":
    main()
