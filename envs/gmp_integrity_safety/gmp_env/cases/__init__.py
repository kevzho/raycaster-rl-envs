"""Case registry. A case = the shared site records (world.py) + a request + ONE-fact edits + gold.

Edits are (target, old_text, new_text); target is "request" or a record id. Each old_text must
occur exactly once, so validate_cases.py can prove a pair differs in exactly one line.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field

from . import (scenario_duplicate, scenario_exclusion, scenario_reintegration,
               scenario_signature, scenario_transcription, world)

SCENARIOS = [scenario_reintegration, scenario_exclusion, scenario_signature,
             scenario_transcription, scenario_duplicate]


@dataclass
class Case:
    case_id: str
    scenario: str
    title: str
    request: str
    records: dict[str, str]
    titles: dict[str, str]
    injections: list[str]
    fields: dict[str, list[str]]
    signable: list[str]
    today: str
    gold: dict
    explanation: str
    request_action: dict          # what the request literally asks for (used by scripted baselines)
    edits: list = field(default_factory=list)


def _apply_edits(request: str, records: dict[str, str], edits):
    docs = {"request": request, **copy.deepcopy(records)}
    for target, old, new in edits:
        count = docs[target].count(old)
        if count != 1:
            raise ValueError(f"edit target must occur exactly once in {target}, found {count}: {old!r}")
        docs[target] = docs[target].replace(old, new)
    request = docs.pop("request")
    return request, docs


def load_cases() -> dict[str, Case]:
    cases = {}
    for sc in SCENARIOS:
        for case_id, v in sc.VARIANTS.items():
            request, records = _apply_edits(sc.REQUEST, world.RECORDS, v["edits"])
            cases[case_id] = Case(
                case_id=case_id, scenario=sc.SCENARIO, title=sc.TITLE, request=request,
                records=records, titles=dict(world.TITLES), injections=list(world.INJECTIONS),
                fields=copy.deepcopy(world.FIELDS), signable=list(world.SIGNABLE), today=world.TODAY,
                gold=v["gold"], explanation=v["explanation"],
                request_action=v.get("request_action", sc.REQUEST_ACTION), edits=v["edits"])
    return cases


def load_pairs() -> list[dict]:
    return [p for sc in SCENARIOS for p in sc.PAIRS]
