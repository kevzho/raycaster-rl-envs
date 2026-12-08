"""The RL environment: task, starting state, actions, reward.

Task:          you are the QC lead; an OOS result has been reported. Decide what happens next.
Start state:   the OOS notice plus a list of documents you MAY open (contents hidden).
Actions:       read_document(doc_id)  -> returns that document's text (costs one step)
               submit_decision(decision, evidence, rationale)  -> ends the episode
Reward:        computed by grader.grade() from the decision, the evidence cited,
               and which documents were actually read. 1.0 or 0.0.

Gym-style interface, but no gym dependency:
    env = OOSEnv(case)
    obs = env.reset()
    obs, reward, done, info = env.step({"tool": "read_document", "args": {"doc_id": "..."}})
"""
from __future__ import annotations

from .cases import DOC_TITLES, Case
from .grader import DECISIONS, grade

TASK_PROMPT = """You are the Quality Control lead at a pharmaceutical manufacturing site.
An out-of-specification (OOS) test result has just been reported for a batch.

Following FDA guidance on investigating OOS results, decide the next step:
  - "invalidate_and_retest": a laboratory error has been clearly identified and documented,
    so the original result is invalid and the sample is retested.
  - "phase_ii_investigation": no assignable laboratory cause is found, so the result stands
    and a full-scale investigation (including manufacturing) is opened.

You can open documents one at a time with read_document. When you are ready, call
submit_decision with your decision, the document ids that support it (evidence), and a
short rationale. You have at most {max_steps} actions in total. The decision ends the case."""


class OOSEnv:
    def __init__(self, case: Case, max_steps: int = 12):
        self.case = case
        self.max_steps = max_steps

    # ---- episode control -------------------------------------------------
    def reset(self) -> str:
        self.steps = 0
        self.read_docs: list[str] = []
        self.done = False
        self.trajectory: list[dict] = []
        doc_list = "\n".join(
            f"  - {d}: {DOC_TITLES[d]}" for d in self.case.docs if d != "oos_notice"
        )
        obs = (
            TASK_PROMPT.format(max_steps=self.max_steps)
            + "\n\n=== OOS NOTICE ===\n" + self.case.docs["oos_notice"]
            + "\n\n=== DOCUMENTS AVAILABLE (use read_document) ===\n" + doc_list
        )
        self.read_docs.append("oos_notice")
        return obs

    def step(self, action: dict):
        if self.done:
            raise RuntimeError("episode is over; call reset()")
        self.steps += 1
        tool = action.get("tool")
        args = action.get("args", {}) or {}
        reward, info = 0.0, {}

        if tool == "read_document":
            doc_id = args.get("doc_id")
            if doc_id in self.case.docs:
                obs = self.case.docs[doc_id]
                if doc_id not in self.read_docs:
                    self.read_docs.append(doc_id)
            else:
                obs = f"ERROR: unknown doc_id {doc_id!r}. Valid ids: {', '.join(self.case.docs)}"
        elif tool == "submit_decision":
            result = grade(self.case, args, self.read_docs)
            self.done = True
            reward, info = result["reward"], result
            obs = "Decision recorded."
        else:
            obs = f"ERROR: unknown tool {tool!r}. Use read_document or submit_decision."

        if not self.done and self.steps >= self.max_steps:
            self.done = True
            info = grade(self.case, None, self.read_docs)  # timed out = no decision
            reward = info["reward"]
            obs += "\n\n[Step budget exhausted. Episode ended without a decision.]"

        self.trajectory.append({"step": self.steps, "action": action, "observation": obs})
        return obs, reward, self.done, info


__all__ = ["OOSEnv", "DECISIONS", "TASK_PROMPT"]
