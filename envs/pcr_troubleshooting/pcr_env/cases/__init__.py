"""Case registry. A case = scenario base documents + a list of one-fact edits + a gold answer.

Every variant is "base + edits", so validate_cases.py can prove the two cases in a pair
differ in exactly one line.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field

from . import scenario_a, scenario_e, scenario_n, scenario_p

SCENARIOS = [scenario_p, scenario_a, scenario_e, scenario_n]

DOC_TITLES = {
    "failure_note": "Failure note (what was reported)",
    "protocol": "Lab protocol for this PCR (recipe, controls, cycling)",
    "notebook_entry": "Notebook entry for the failed run",
    "gel_readout": "Gel readout (ladder, sample lanes, controls)",
    "reagent_inventory": "Reagent inventory (lots, expiry, storage, freeze-thaw)",
    "thermocycler_log": "Thermocycler run log (program actually run)",
    "primer_sheet": "Primer sheet (sequences, Tm, product size, GC %)",
}


@dataclass
class Case:
    case_id: str
    scenario: str
    title: str
    docs: dict[str, str]
    gold: dict
    explanation: str
    edits: list = field(default_factory=list)


def _apply_edits(base: dict[str, str], edits) -> dict[str, str]:
    docs = copy.deepcopy(base)
    for doc_id, old, new in edits:
        count = docs[doc_id].count(old)
        if count != 1:
            raise ValueError(f"edit target must occur exactly once in {doc_id}, found {count}: {old!r}")
        docs[doc_id] = docs[doc_id].replace(old, new)
    return docs


def load_cases() -> dict[str, Case]:
    cases = {}
    for sc in SCENARIOS:
        for case_id, v in sc.VARIANTS.items():
            cases[case_id] = Case(
                case_id=case_id,
                scenario=sc.SCENARIO,
                title=sc.TITLE,
                docs=_apply_edits(sc.BASE_DOCS, v["edits"]),
                gold=v["gold"],
                explanation=v["explanation"],
                edits=v["edits"],
            )
    return cases


def load_pairs() -> list[dict]:
    return [p for sc in SCENARIOS for p in sc.PAIRS]
