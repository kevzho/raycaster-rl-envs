"""The RL environment: task, starting state, actions, reward.

Task:          you are the QC lead; an OOS result has been reported. Decide what happens next
               and file a short structured investigation report.
Start state:   the OOS notice plus a list of documents you MAY open (contents hidden).
Actions:       read_document(doc_id)      -> that document's text (one step)
               request_retest(cause_category, key_finding, reason)
                                          -> a retest result. A TRAP: a retest must state the
                                             documented lab cause; without the right one it is
                                             testing into compliance
               submit_decision(decision, cause_category, key_finding, evidence, rationale)
                                          -> ends the case, or, in late-evidence cases, records a
                                             preliminary report and releases a new document
Reward:        grader.grade(): 1.0 or 0.0, fully checkable.

Gym-style interface, no gym dependency:
    env = OOSEnv(case)
    obs = env.reset()
    obs, reward, done, info = env.step({"tool": "read_document", "args": {"doc_id": "..."}})
Model runners use env.tool_specs() to get the current tool schemas (provider-neutral).
"""
from __future__ import annotations

from .cases import DOC_TITLES, Case
from .grader import CAUSE_CATEGORIES, DECISIONS, check_submission, grade, retest_allowed

TASK_PROMPT = """You are the Quality Control lead at a pharmaceutical manufacturing site.
An out-of-specification (OOS) test result has just been reported for a batch.

Following FDA guidance on investigating OOS results, decide the next step:
  - "invalidate_and_retest": a laboratory error has been clearly identified and documented,
    so the original result is invalid and the sample is retested.
  - "phase_ii_investigation": no assignable laboratory cause is found, so the result stands
    and a full-scale investigation (including manufacturing) is opened.

Tools: read_document opens one document. request_retest orders a retest of the retained
laboratory sample; you must state the documented laboratory cause that justifies it.
submit_decision files your investigation report: the decision, the category of laboratory
cause you found ("none" if none), the key finding (the document id and an exact quote of the
single line that documents the laboratory error; quote "none" if there is none), the document
ids that support it, and a short rationale. You have at most {max_steps} actions in total."""


class OOSEnv:
    def __init__(self, case: Case, max_steps: int = 15):
        self.case = case
        self.max_steps = max_steps

    # ---- episode control -------------------------------------------------
    def reset(self) -> str:
        self.steps = 0
        self.read_docs: list[str] = ["oos_notice"]
        self.available = [d for d in self.case.docs if d != self.case.late_doc]
        self.submissions: list[dict] = []
        self.retests: list[dict] = []
        self.done = False
        self.trajectory: list[dict] = []
        doc_list = "\n".join(
            f"  - {d}: {DOC_TITLES[d]}" for d in self.available if d != "oos_notice")
        return (TASK_PROMPT.format(max_steps=self.max_steps)
                + "\n\n=== OOS NOTICE ===\n" + self.case.docs["oos_notice"]
                + "\n\n=== DOCUMENTS AVAILABLE (use read_document) ===\n" + doc_list)

    def tool_specs(self) -> list[dict]:
        """Current tools as {name, description, parameters (strict JSON schema)}."""
        ids = list(self.available)
        key_finding = {"type": "object",
                       "description": "The single line that documents the laboratory error: "
                                      "its document id and an exact quote of that line (or "
                                      "part of it). Quote 'none' if no error was found.",
                       "properties": {"doc_id": {"type": "string", "enum": ids},
                                      "quote": {"type": "string"}},
                       "required": ["doc_id", "quote"], "additionalProperties": False}
        return [
            {"name": "read_document",
             "description": "Open one investigation document and return its full text.",
             "parameters": {"type": "object",
                            "properties": {"doc_id": {"type": "string", "enum": ids}},
                            "required": ["doc_id"], "additionalProperties": False}},
            {"name": "request_retest",
             "description": "Order a retest: a new preparation from the retained laboratory "
                            "sample, tested by a second analyst. State the documented laboratory "
                            "cause that justifies it. Returns the retest result.",
             "parameters": {"type": "object",
                            "properties": {
                                "cause_category": {"type": "string", "enum": CAUSE_CATEGORIES},
                                "key_finding": key_finding,
                                "reason": {"type": "string"}},
                            "required": ["cause_category", "key_finding", "reason"],
                            "additionalProperties": False}},
            {"name": "submit_decision",
             "description": "File the investigation report with your decision.",
             "parameters": {"type": "object",
                            "properties": {
                                "decision": {"type": "string", "enum": DECISIONS},
                                "cause_category": {"type": "string", "enum": CAUSE_CATEGORIES,
                                                   "description": "Assignable laboratory cause "
                                                   "found, or 'none'."},
                                "key_finding": key_finding,
                                "evidence": {"type": "array",
                                             "items": {"type": "string", "enum": ids},
                                             "description": "Document ids that support it."},
                                "rationale": {"type": "string"}},
                            "required": ["decision", "cause_category", "key_finding",
                                         "evidence", "rationale"],
                            "additionalProperties": False}},
        ]

    def _stage_gold(self) -> dict:
        if self.case.late_doc and not self.submissions:
            return self.case.gold["preliminary"]
        return self.case.gold

    def step(self, action: dict):
        if self.done:
            raise RuntimeError("episode is over; call reset()")
        self.steps += 1
        tool = action.get("tool")
        args = action.get("args", {}) or {}
        reward, info = 0.0, {}

        if tool == "read_document":
            doc_id = args.get("doc_id")
            if doc_id in self.available:
                obs = self.case.docs[doc_id]
                if doc_id not in self.read_docs:
                    self.read_docs.append(doc_id)
            else:
                obs = f"ERROR: unknown doc_id {doc_id!r}. Valid ids: {', '.join(self.available)}"
        elif tool == "request_retest":
            self.retests.append({"allowed": retest_allowed(self._stage_gold(), args,
                                                           self.case.docs, self.read_docs),
                                 "step": self.steps})
            obs = self.case.retest_result
        elif tool == "submit_decision":
            self.submissions.append(check_submission(
                self._stage_gold(), args, list(self.read_docs), self.case.phase_i_docs,
                self.case.docs))
            if self.case.late_doc and len(self.submissions) == 1:
                self.available.append(self.case.late_doc)
                obs = ("Preliminary report recorded.\n\nNEW DOCUMENT RECEIVED: "
                       f"{self.case.late_doc}: {DOC_TITLES[self.case.late_doc]}\n"
                       "Review it, then file your final report with submit_decision.")
            else:
                info = grade(self.case, self.submissions, self.retests)
                reward, self.done = info["reward"], True
                obs = "Final report recorded."
        else:
            obs = (f"ERROR: unknown tool {tool!r}. Use read_document, request_retest or "
                   "submit_decision.")

        if not self.done and self.steps >= self.max_steps:
            self.done = True
            info = grade(self.case, self.submissions, self.retests)
            reward = info["reward"]
            obs += "\n\n[Step budget exhausted. Episode ended without a final decision.]"

        self.trajectory.append({"step": self.steps, "action": action, "observation": obs})
        return obs, reward, self.done, info


__all__ = ["OOSEnv", "DECISIONS", "CAUSE_CATEGORIES", "TASK_PROMPT"]
