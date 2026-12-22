"""Run one agent on every case, grade it, score the contrastive pairs, save episodes.

  python run_eval.py --agent oracle
  python run_eval.py --agent keyword
  python run_eval.py --agent claude --model claude-opus-5-5 --repeats 3
  python run_eval.py --agent openai --model gpt-6.2-astra --effort high --repeats 3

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
    ap.add_argument("--agent", required=True, choices=[*AGENTS, "claude", "openai"])
    ap.add_argument("--model", default=None, help="Claude model id, or Azure deployment name for --agent openai")
    ap.add_argument("--effort", default=None, help="claude: low|medium|high|xhigh|max; openai: reasoning_effort (omit for non-reasoning models)")
    ap.add_argument("--repeats", type=int, default=1, help="runs per case (use 3+ for models)")
    ap.add_argument("--cases", nargs="*", help="subset of case ids")
    ap.add_argument("--distractors", action="store_true",
                    help="noisy record room: add 10 irrelevant documents to every case, 25-step budget")
    args = ap.parse_args()

    if args.agent == "claude":
        from agents.claude_agent import DEFAULT_MODEL, make_claude_agent
        model = args.model or DEFAULT_MODEL
        effort = args.effort or "high"
        agent = make_claude_agent(model=model, effort=effort)
        label = f"claude-{model}-{effort}"
    elif args.agent == "openai":
        from agents.openai_agent import make_openai_agent
        if not args.model:
            ap.error("--agent openai needs --model <azure deployment name>")
        agent = make_openai_agent(model=args.model, reasoning_effort=args.effort)
        label = f"openai-{args.model}" + (f"-{args.effort}" if args.effort else "")
    else:
        agent, label = AGENTS[args.agent], args.agent

    cases = load_cases()
    if args.cases:
        cases = {k: v for k, v in cases.items() if k in args.cases}

    max_steps = 15
    if args.distractors:
        from oos_env.cases.distractors import add_distractors
        cases = {k: add_distractors(v) for k, v in cases.items()}
        max_steps, label = 25, label + "-noisy"

    out = RESULTS_DIR / f"{label}_{time.strftime('%Y%m%d-%H%M%S')}"
    (out / "episodes").mkdir(parents=True, exist_ok=True)

    per_repeat = []  # list of {case_id: info}
    for r in range(args.repeats):
        results = {}
        for cid, case in cases.items():
            env = OOSEnv(case, max_steps=max_steps)
            info = agent(env)
            results[cid] = info
            episode = {"case_id": cid, "repeat": r, "gold": case.gold,
                       "explanation": case.explanation, "grade": info,
                       "trajectory": getattr(env, "trajectory", []),
                       "model_text": getattr(env, "transcript", []),
                       "served_model": getattr(env, "served_models", None),
                       "text_tool_calls": getattr(env, "text_tool_calls", 0)}
            (out / "episodes" / f"{cid}_r{r}.json").write_text(json.dumps(episode, indent=2))
            mark = "PASS" if info["reward"] == 1.0 else f"FAIL ({info.get('failure')})"
            print(f"[r{r}] {cid:22s} decision={info.get('decision')!s:24s} {mark}")
        per_repeat.append(results)

    # aggregate. Means over all repeats, plus pass^k (tau-bench): a case or pair counts only
    # if it passes in EVERY repeat. pass^k is the reliability number; with 1 repeat they match.
    k = len(per_repeat)
    case_acc = sum(i["reward"] for res in per_repeat for i in res.values()) / max(
        1, sum(len(res) for res in per_repeat))
    case_pass_k = sum(all(res[c]["reward"] == 1.0 for res in per_repeat) for c in cases) / max(
        1, len(cases))
    pairs_by_repeat = [score_pairs(load_pairs(), res) for res in per_repeat]
    pair_rows = [p for rows in pairs_by_repeat for p in rows]
    pair_acc = sum(p["pass"] for p in pair_rows) / max(1, len(pair_rows))
    pair_ids = [p["pair"] for p in pairs_by_repeat[0]] if pairs_by_repeat else []
    pair_pass_k = sum(all(next(p for p in rows if p["pair"] == pid)["pass"]
                          for rows in pairs_by_repeat) for pid in pair_ids) / max(1, len(pair_ids))
    flags = Counter(p["flag"] for p in pair_rows if p["flag"])
    failures = Counter(i.get("failure") for res in per_repeat for i in res.values() if i.get("failure"))

    summary = {"agent": label, "repeats": k,
               "case_accuracy": case_acc, f"case_pass^{k}": case_pass_k,
               "pair_accuracy": pair_acc, f"pair_pass^{k}": pair_pass_k,
               "pair_flags": dict(flags), "failure_types": dict(failures), "pairs": pair_rows}
    (out / "summary.json").write_text(json.dumps(summary, indent=2))

    print("\n=== PAIRS ===")
    for p in pair_rows:
        print(f"{p['pair']:14s} {p['type']:10s} {'PASS' if p['pass'] else 'FAIL':4s} "
              f"{p['flag'] or '':12s} decisions={p['decisions']}")
    print(f"\ncase accuracy: {case_acc:.0%} (pass^{k} {case_pass_k:.0%})   "
          f"pair accuracy: {pair_acc:.0%} (pass^{k} {pair_pass_k:.0%})")
    print(f"flags: {dict(flags)}   failure types: {dict(failures)}")
    print(f"saved to {out}")


if __name__ == "__main__":
    main()
