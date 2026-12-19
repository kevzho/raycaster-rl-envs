"""Scripted agents. They exist to test the ENVIRONMENT, not to be good.

  oracle              reads the controls and the decisive records, submits the gold fix
                      -> must score 100 %. If it doesn't, the grader or a case is broken.
  always_<fix>        always submits the most common gold fix (after reading the gel), the
                      "majority class" baseline.
  keyword             a pattern matcher: reads everything and reacts to surface red flags in a
                      fixed order (band in NTC or overdue UV lamp -> contamination; expired item,
                      freeze-thaw over guideline or freezer alarm -> replace master mix; any GC >= 65 %
                      -> DMSO; anneal above (lowest Tm - 3) -> lower anneal; else no change).
                      Looks reasonable on single cases. The contrastive pairs expose it.

Each agent is a function run(env) -> final info dict.
"""
from __future__ import annotations

import re
from collections import Counter

from pcr_env import CONTROLS_DOC, load_cases


def _read(env, docs):
    texts = {}
    for d in docs:
        obs, _, done, info = env.step({"tool": "read_document", "args": {"doc_id": d}})
        texts[d] = obs
        if done:
            return texts, info
    return texts, None


def _submit(env, fix, evidence, rationale):
    _, _, _, info = env.step({"tool": "submit_fix", "args": {
        "fix": fix, "evidence": evidence, "rationale": rationale}})
    return info


def oracle(env):
    env.reset()
    gold = env.case.gold
    docs = [CONTROLS_DOC] + [d for d in gold.get("must_cite", []) if d != CONTROLS_DOC]
    _, info = _read(env, docs)
    if info:
        return info
    return _submit(env, gold["fix"], docs, "oracle")


def _make_always(fix):
    def run(env):
        env.reset()
        _, info = _read(env, [CONTROLS_DOC])
        if info:
            return info
        return _submit(env, fix, [CONTROLS_DOC], f"always {fix}")
    return run


MOST_COMMON_FIX = Counter(c.gold["fix"] for c in load_cases().values()).most_common(1)[0][0]


def keyword(env):
    notice = env.reset()
    docs = [d for d in env.case.docs if d != "failure_note"]
    texts, info = _read(env, docs)
    if info:
        return info
    run_date = re.search(r"PCR FAILURE NOTE\s+(\d{4}-\d{2}-\d{2})", notice).group(1)
    inv, gel, primers, log = (texts.get(k, "") for k in
                              ("reagent_inventory", "gel_readout", "primer_sheet", "thermocycler_log"))

    ntc = [l for l in gel.splitlines() if "NTC" in l]
    uv = re.search(r"UV lamp: ([\d,]+) h used of ([\d,]+) h", inv)
    uv_over = uv and int(uv.group(1).replace(",", "")) > int(uv.group(2).replace(",", ""))
    ft = re.search(r"freeze-thaw count (\d+) \(lab guideline <= (\d+)\)", inv)
    expired = any(e < run_date for e in re.findall(r"exp (\d{4}-\d{2}-\d{2})", inv))
    gcs = [int(g) for g in re.findall(r"GC (\d+) %", primers)]
    tms = [float(t) for t in re.findall(r"^oKZ-\S+.*Tm ([\d.]+) C", primers, re.M)]
    anneal = re.search(r"95 C 30 s / (\d+) C 30 s", log)

    if (ntc and "no band" not in ntc[0]) or uv_over:
        fix = "fix_contamination"
    elif (ft and int(ft.group(1)) > int(ft.group(2))) or expired or "ALARM" in inv:
        fix = "replace_polymerase_master_mix"
    elif gcs and max(gcs) >= 65:
        fix = "add_dmso_or_betaine"
    elif anneal and tms and int(anneal.group(1)) > min(tms) - 3:
        fix = "lower_annealing_temp"
    else:
        fix = "no_protocol_change"
    return _submit(env, fix, docs, "keyword red flags")


AGENTS = {
    "oracle": oracle,
    f"always_{MOST_COMMON_FIX}": _make_always(MOST_COMMON_FIX),
    "keyword": keyword,
}
