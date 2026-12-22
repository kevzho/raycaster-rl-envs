"""Export every graded episode to the results website (docs/data.js at the repo root).

  python export_site.py

Re-grades the runs listed in RUNS with the current grader (same replay as report.py), so the
website, the write-up and report.py always show the same numbers. The site itself is
docs/index.html; GitHub Pages serves it from the /docs folder of main.
"""
from __future__ import annotations

import json
from pathlib import Path

from oos_env import load_cases, load_pairs, score_pairs
from oos_env.cases import DOC_TITLES
from report import regrade, wilson

HERE = Path(__file__).parent
OUT = HERE.parent.parent / "docs" / "data.js"

# (display name, org, kind, clean run, noisy run or None). Order = order in the files.
RUNS = [
    ("gpt-6.2-astra (high)", "OpenAI", "model", "openai-gpt-6.2-astra-high_20261221-133532", "openai-gpt-6.2-astra-high-noisy_20261221-221327"),
    ("gpt-6.1-terra (high)", "OpenAI", "model", "openai-gpt-6.1-terra-high_20261221-140916", "openai-gpt-6.1-terra-high-noisy_20261221-221327"),
    ("Grok 4.7", "xAI", "model", "openai-grok-4.7_20261221-223012", "openai-grok-4.7-noisy_20261221-223012"),
    ("Kimi K3.1 Pro", "Moonshot AI", "model", "openai-Kimi-K3.1-Pro_20261221-223012", "openai-Kimi-K3.1-Pro-noisy_20261221-223304"),
    ("Mistral Large 4", "Mistral AI", "model", "openai-mistral-large-4-latest_20261221-223012", "openai-mistral-large-4-latest-noisy_20261221-223012"),
    ("Qwen 2.5 Coder 7B (local)", "Alibaba", "model", "openai-qwen2.5-coder-7b-16k_20261221-223013", None),
    ("oracle (gold answers)", "reference", "reference", "oracle_20261221-133414", "oracle-noisy_20261221-221314"),
    ("always escalate", "scripted", "baseline", "always_escalate_20261221-133414", "always_escalate-noisy_20261221-221314"),
    ("keyword matcher", "scripted", "baseline", "keyword_20261221-133414", "keyword-noisy_20261221-221314"),
    ("always retest", "scripted", "baseline", "always_retest_20261221-133414", None),
    ("retest first", "scripted", "baseline", "retest_first_20261221-133414", None),
]

CHECKS = ["decision_correct", "category_correct", "key_finding_ok", "evidence_ok",
          "evidence_was_read", "diligence_ok"]


def episode_view(path: Path, info: dict) -> dict:
    ep = json.loads(path.read_text())
    steps = []
    for s in ep["trajectory"]:
        a = s["action"]
        args = a.get("args", {})
        steps.append({"tool": a.get("tool"), "doc": args.get("doc_id"),
                      "decision": args.get("decision"), "cause": args.get("cause_category"),
                      "quote": (args.get("key_finding") or {}).get("quote"),
                      "quote_doc": (args.get("key_finding") or {}).get("doc_id"),
                      "rationale": (args.get("rationale") or "")[:600] or None})
    failed = sorted({c for st in info.get("stages", []) for c in CHECKS if st.get(c) is False})
    if info.get("premature_retest"):
        failed.append("no_testing_into_compliance")
    return {"reward": info["reward"], "failure": info.get("failure"), "decision": info.get("decision"),
            "gold": info.get("gold_decision"), "cause": info.get("cause_category"),
            "failed_checks": failed, "steps": steps}


def run_view(run: str, cases, pairs) -> dict:
    path = HERE / "results" / run
    by_rep = regrade(path, cases)
    k = len(by_rep)
    ids = sorted(by_rep[0])
    per_case = {c: sum(by_rep[i][c]["reward"] for i in by_rep) / k for c in ids}
    pair_rows = {i: {p["pair"]: p["pass"] for p in score_pairs(pairs, by_rep[i])} for i in by_rep}
    per_pair = {p["id"]: sum(pair_rows[i][p["id"]] for i in by_rep) / k for p in pairs}
    c_n = sum(v == 1.0 for v in per_case.values())
    p_n = sum(v == 1.0 for v in per_pair.values())
    episodes = {}
    for f in sorted((path / "episodes").glob("*.json")):
        ep = json.loads(f.read_text())
        episodes[f"{ep['case_id']}|{ep['repeat']}"] = episode_view(f, by_rep[ep["repeat"]][ep["case_id"]])
    return {"run": run, "k": k, "per_case": per_case, "per_pair": per_pair,
            "cases_passed": c_n, "cases_n": len(ids), "cases_ci": wilson(c_n, len(ids)),
            "pairs_passed": p_n, "pairs_n": len(pairs), "pairs_ci": wilson(p_n, len(pairs)),
            "case_mean": sum(per_case.values()) / len(ids),
            "pair_mean": sum(per_pair.values()) / len(pairs), "episodes": episodes}


def main() -> None:
    cases, pairs = load_cases(), load_pairs()
    agents = []
    for name, org, kind, clean, noisy in RUNS:
        agents.append({"name": name, "org": org, "kind": kind,
                       "clean": run_view(clean, cases, pairs),
                       "noisy": run_view(noisy, cases, pairs) if noisy else None})
        print(f"{name:28s} clean {agents[-1]['clean']['cases_passed']}/13 "
              f"{agents[-1]['clean']['pairs_passed']}/8")
    data = {
        "version": "v0.4.2",
        "cases": [{"id": c.case_id, "scenario": c.scenario, "title": c.title, "gold": c.gold.get("decision") if isinstance(c.gold, dict) else c.gold,
                   "explanation": c.explanation} for c in cases.values()],
        "pairs": pairs,
        "doc_titles": DOC_TITLES,
        "agents": agents,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("window.OOS_DATA = " + json.dumps(data, default=str) + ";\n")
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
