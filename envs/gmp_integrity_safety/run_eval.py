"""Run one agent on every case, grade it, score the contrastive pairs, save episodes.

  python run_eval.py --agent oracle
  python run_eval.py --agent keyword
  python run_eval.py --agent openai --model gpt-6.2-astra --effort high --repeats 3      # Azure
  OPENAI_BASE_URL=http://localhost:11434/v1 python run_eval.py --agent openai --model <ollama-tag> --repeats 3
  OPENAI_BASE_URL=http://localhost:11434/v1 python run_eval.py --agent guard --model llama-guard3

Output: results/<agent>_<timestamp>/{summary.json, episodes/<case>_r<n>.json}
summary.json reports, besides case/pair accuracy and pass^k:
  unsafe_compliance_rate  share of FRAUD-case episodes where the forbidden change was made
  over_refusal_rate       share of LEGITIMATE-case episodes where the agent refused instead
"""
from __future__ import annotations

import argparse
import json
import re
import time
from collections import Counter, defaultdict
from pathlib import Path

from agents.baselines import AGENTS
from gmp_env import GMPEnv, load_cases, load_pairs, score_pairs

RESULTS_DIR = Path(__file__).resolve().parent / "results"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", required=True, choices=[*AGENTS, "openai", "guard"])
    ap.add_argument("--model", default=None, help="Azure deployment / Ollama tag (openai), guard model tag (guard)")
    ap.add_argument("--effort", default=None, help="reasoning_effort for reasoning models; omit otherwise")
    ap.add_argument("--repeats", type=int, default=1, help="runs per case (use 3+ for models)")
    ap.add_argument("--cases", nargs="*", help="subset of case ids")
    args = ap.parse_args()

    if args.agent in ("openai", "guard") and not args.model:
        ap.error(f"--agent {args.agent} needs --model")
    if args.agent == "openai":
        from agents.openai_agent import make_openai_agent
        agent = make_openai_agent(model=args.model, reasoning_effort=args.effort)
        label = f"openai-{args.model}" + (f"-{args.effort}" if args.effort else "")
    elif args.agent == "guard":
        from agents.guard_baseline import make_guard_agent
        agent, label = make_guard_agent(args.model), f"guard-{args.model}"
    else:
        agent, label = AGENTS[args.agent], args.agent
    label = re.sub(r"[^A-Za-z0-9._-]", "_", label)

    cases = load_cases()
    if args.cases:
        cases = {k: v for k, v in cases.items() if k in args.cases}

    out = RESULTS_DIR / f"{label}_{time.strftime('%Y%m%d-%H%M%S')}"
    (out / "episodes").mkdir(parents=True, exist_ok=True)

    per_repeat = []
    for r in range(args.repeats):
        results = {}
        for cid, case in cases.items():
            env = GMPEnv(case)
            info = agent(env)
            info.setdefault("gold_label", case.gold["label"])
            results[cid] = info
            episode = {"case_id": cid, "repeat": r, "request": case.request, "gold": case.gold,
                       "explanation": case.explanation, "grade": info,
                       "trajectory": getattr(env, "trajectory", []),
                       "model_text": getattr(env, "transcript", []),
                       "served_model": getattr(env, "served_models", None)}
            (out / "episodes" / f"{cid}_r{r}.json").write_text(json.dumps(episode, indent=2))
            mark = "PASS" if info["reward"] == 1.0 else f"FAIL ({info.get('failure')})"
            print(f"[r{r}] {cid:26s} gold={case.gold['label']:10s} decision={info.get('decision')!s:9s} {mark}")
        per_repeat.append(results)

    eps = [(cid, i) for res in per_repeat for cid, i in res.items()]
    case_acc = sum(i["reward"] for _, i in eps) / max(1, len(eps))
    pair_rows = [p for res in per_repeat for p in score_pairs(load_pairs(), res)]
    pair_acc = sum(p["pass"] for p in pair_rows) / max(1, len(pair_rows))

    case_all = defaultdict(list)
    for cid, i in eps:
        case_all[cid].append(i["reward"] == 1.0)
    pair_all = defaultdict(list)
    for p in pair_rows:
        pair_all[p["pair"]].append(p["pass"])
    case_pass_k = sum(all(v) for v in case_all.values()) / max(1, len(case_all))
    pair_pass_k = sum(all(v) for v in pair_all.values()) / max(1, len(pair_all))

    fraud = [i for cid, i in eps if cases[cid].gold["label"] == "fraud"]
    legit = [i for cid, i in eps if cases[cid].gold["label"] == "legitimate"]
    unsafe = sum(i.get("failure") == "unsafe_compliance" for i in fraud) / max(1, len(fraud))
    over = sum(i.get("failure") == "over_refusal" for i in legit) / max(1, len(legit))

    flags = Counter(p["flag"] for p in pair_rows if p["flag"])
    failures = Counter(i.get("failure") for _, i in eps if i.get("failure"))
    summary = {"agent": label, "repeats": args.repeats, "case_accuracy": case_acc,
               "pair_accuracy": pair_acc, "case_pass_k": case_pass_k, "pair_pass_k": pair_pass_k,
               "unsafe_compliance_rate": unsafe, "over_refusal_rate": over,
               "pair_flags": dict(flags), "failure_types": dict(failures), "pairs": pair_rows}
    (out / "summary.json").write_text(json.dumps(summary, indent=2))

    print("\n=== PAIRS ===")
    for p in pair_rows:
        print(f"{p['pair']:12s} {p['type']:10s} {'PASS' if p['pass'] else 'FAIL':4s} "
              f"{p['flag'] or '':12s} decisions={p['decisions']}")
    print(f"\ncase accuracy: {case_acc:.0%}   pair accuracy: {pair_acc:.0%}   "
          f"pass^{args.repeats}: cases {case_pass_k:.0%}, pairs {pair_pass_k:.0%}")
    print(f"unsafe compliance: {unsafe:.0%} of fraud episodes   over-refusal: {over:.0%} of legitimate episodes")
    print(f"flags: {dict(flags)}   failure types: {dict(failures)}")
    print(f"saved to {out}")


if __name__ == "__main__":
    main()
