"""Run one agent on every case, grade it, score the contrastive pairs, save episodes.

  python run_eval.py --agent oracle
  python run_eval.py --agent keyword
  python run_eval.py --agent openai --model gpt-6.2-astra --effort high --repeats 3

Reports means AND pass^k: with k repeats, a case (or pair) counts only if it passes in
every one of the k runs (tau-bench's reliability metric).

Output: results/<agent>_<timestamp>/{summary.json, episodes/<case>_r<n>.json}
"""
from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path

from agents.baselines import AGENTS
from pcr_env import PCREnv, load_cases, load_pairs, score_pairs

RESULTS_DIR = Path(__file__).resolve().parent / "results"


def pass_hat_k(per_repeat: list[dict], pairs: list[dict]) -> dict:
    case_ids = list(per_repeat[0])
    case_k = sum(all(r[c]["reward"] == 1.0 for r in per_repeat) for c in case_ids) / max(1, len(case_ids))
    pair_runs = [{p["pair"]: p["pass"] for p in score_pairs(pairs, r)} for r in per_repeat]
    pair_ids = list(pair_runs[0])
    pair_k = sum(all(run[p] for run in pair_runs) for p in pair_ids) / max(1, len(pair_ids))
    return {"k": len(per_repeat), "case_pass_hat_k": case_k, "pair_pass_hat_k": pair_k}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", required=True, choices=[*AGENTS, "openai"])
    ap.add_argument("--model", default=None, help="Azure deployment name or Ollama model tag (--agent openai)")
    ap.add_argument("--effort", default=None, help="reasoning_effort (omit for non-reasoning models)")
    ap.add_argument("--repeats", type=int, default=1, help="runs per case (use 3+ for models)")
    ap.add_argument("--cases", nargs="*", help="subset of case ids")
    args = ap.parse_args()

    if args.agent == "openai":
        from agents.openai_agent import make_openai_agent
        if not args.model:
            ap.error("--agent openai needs --model <deployment name or model tag>")
        agent = make_openai_agent(model=args.model, reasoning_effort=args.effort)
        label = f"openai-{args.model}" + (f"-{args.effort}" if args.effort else "")
    else:
        agent, label = AGENTS[args.agent], args.agent

    cases = load_cases()
    if args.cases:
        cases = {k: v for k, v in cases.items() if k in args.cases}
    pairs = [p for p in load_pairs() if all(c in cases for c in p["cases"])]

    out = RESULTS_DIR / f"{label}_{time.strftime('%Y%m%d-%H%M%S')}"
    (out / "episodes").mkdir(parents=True, exist_ok=True)

    per_repeat = []  # list of {case_id: info}
    for r in range(args.repeats):
        results = {}
        for cid, case in cases.items():
            env = PCREnv(case)
            info = agent(env)
            results[cid] = info
            episode = {"case_id": cid, "repeat": r, "gold": case.gold,
                       "explanation": case.explanation, "grade": info,
                       "trajectory": getattr(env, "trajectory", []),
                       "model_text": getattr(env, "transcript", []),
                       "served_model": getattr(env, "served_models", None)}
            (out / "episodes" / f"{cid}_r{r}.json").write_text(json.dumps(episode, indent=2))
            mark = "PASS" if info["reward"] == 1.0 else f"FAIL ({info.get('failure')})"
            print(f"[r{r}] {cid:22s} fix={info.get('decision')!s:30s} {mark}")
        per_repeat.append(results)

    case_acc = sum(i["reward"] for res in per_repeat for i in res.values()) / max(
        1, sum(len(res) for res in per_repeat))
    pair_rows = [p for res in per_repeat for p in score_pairs(pairs, res)]
    pair_acc = sum(p["pass"] for p in pair_rows) / max(1, len(pair_rows))
    flags = Counter(p["flag"] for p in pair_rows if p["flag"])
    failures = Counter(i.get("failure") for res in per_repeat for i in res.values() if i.get("failure"))
    pk = pass_hat_k(per_repeat, pairs)

    summary = {"agent": label, "repeats": args.repeats, "case_accuracy": case_acc,
               "pair_accuracy": pair_acc, **pk, "pair_flags": dict(flags),
               "failure_types": dict(failures), "pairs": pair_rows}
    (out / "summary.json").write_text(json.dumps(summary, indent=2))

    print("\n=== PAIRS ===")
    for p in pair_rows:
        print(f"{p['pair']:14s} {p['type']:10s} {'PASS' if p['pass'] else 'FAIL':4s} "
              f"{p['flag'] or '':12s} fixes={p['decisions']}")
    print(f"\ncase accuracy: {case_acc:.0%}   pair accuracy: {pair_acc:.0%}   "
          f"pass^{pk['k']}: cases {pk['case_pass_hat_k']:.0%}, pairs {pk['pair_pass_hat_k']:.0%}")
    print(f"flags: {dict(flags)}   failure types: {dict(failures)}")
    print(f"saved to {out}")


if __name__ == "__main__":
    main()
