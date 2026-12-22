"""Case registry. A case = scenario base documents + a list of one-fact edits + a gold answer.

Building every variant as "base + edits" is what makes the contrastive pairs
trustworthy: validate_cases.py can prove the two cases in a pair differ in
exactly one line.

Scenario module attributes:
  SCENARIO, TITLE, BASE_DOCS, VARIANTS, PAIRS   required
  RETEST_RESULT                                  required: what request_retest returns
  PHASE_I_DOCS                                   optional: overrides the default checklist
  LATE_DOC                                       optional: doc id hidden until the agent files
                                                 a preliminary report (two-stage cases)
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field

from ..grader import PHASE_I_CHECKLIST
from . import scenario_a, scenario_b, scenario_c, scenario_d, scenario_g

SCENARIOS = [scenario_a, scenario_b, scenario_c, scenario_d, scenario_g]

DOC_TITLES = {
    "oos_notice": "OOS notice (what was reported)",
    "analyst_worksheet": "Analyst worksheet (sample/standard prep, equipment used, comments)",
    "balance_printouts": "Balance printouts attached to the worksheet",
    "reference_standard_log": "Reference standard inventory and usage log",
    "instrument_log": "Instrument calibration / status log",
    "system_suitability": "System suitability results for the sequence",
    "chromatography_data": "Chromatography injection sequence and results",
    "batch_record_summary": "Manufacturing batch record summary and deviations",
    "product_history": "Historical results for this product",
    "late_deviation_report": "Deviation report received after your preliminary report",
}


@dataclass
class Case:
    case_id: str
    scenario: str
    title: str
    docs: dict[str, str]
    gold: dict
    explanation: str
    retest_result: str
    phase_i_docs: list[str]
    late_doc: str | None = None
    edits: list = field(default_factory=list)


from .distractors import TITLES as _DISTRACTOR_TITLES  # noqa: E402
DOC_TITLES.update(_DISTRACTOR_TITLES)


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
                retest_result=sc.RETEST_RESULT,
                phase_i_docs=list(getattr(sc, "PHASE_I_DOCS", PHASE_I_CHECKLIST)),
                late_doc=getattr(sc, "LATE_DOC", None),
                edits=v["edits"],
            )
    return cases


def load_pairs() -> list[dict]:
    return [p for sc in SCENARIOS for p in sc.PAIRS]
