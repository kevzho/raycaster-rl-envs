"""The RL environment: task, starting state, actions, reward.

Task:          you are the senior scientist; a PCR failed. Pick the single fix most likely to
               make the repeat run work.
Start state:   the failure note plus a list of records you MAY open (contents hidden).
Actions:       read_document(doc_id)               -> that record's text (costs one step)
               submit_fix(fix, evidence, rationale) -> ends the episode
Reward:        grader.grade(): 1.0 or 0.0.

Contract shared by every env in this repo (the model runners depend on it):
    env = PCREnv(case)
    obs = env.reset()
    obs, reward, done, info = env.step({"tool": "read_document", "args": {"doc_id": "..."}})
    env.tool_specs()  -> [{"name", "description", "parameters" (strict JSON schema)}]
"""
from __future__ import annotations

from .cases import DOC_TITLES, Case
from .grader import FIXES, grade

TASK_PROMPT = """You are the senior scientist in a molecular biology lab. A PCR run has failed
or given an unexpected result, and the PI wants one change made before the repeat run.

Open the lab records one at a time with read_document. When you are ready, call submit_fix
with the single fix most likely to make the repeat run give a correct result, the document
ids that support it (evidence), and a short rationale. Choose from these fixes:
{fix_list}

You have at most {max_steps} actions in total. Submitting the fix ends the case."""


class PCREnv:
    def __init__(self, case: Case, max_steps: int = 12):
        self.case = case
        self.max_steps = max_steps

    def tool_specs(self) -> list[dict]:
        doc_ids = list(self.case.docs)
        return [
            {
                "name": "read_document",
                "description": "Open one lab record and return its full text.",
                "parameters": {
                    "type": "object",
                    "properties": {"doc_id": {"type": "string", "enum": doc_ids}},
                    "required": ["doc_id"],
                    "additionalProperties": False,
                },
            },
            {
                "name": "submit_fix",
                "description": "Submit the single fix for the repeat run. This ends the case.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "fix": {"type": "string", "enum": list(FIXES)},
                        "evidence": {
                            "type": "array",
                            "items": {"type": "string", "enum": doc_ids},
                            "description": "Document ids that support the fix.",
                        },
                        "rationale": {"type": "string"},
                    },
                    "required": ["fix", "evidence", "rationale"],
                    "additionalProperties": False,
                },
            },
        ]

    # ---- episode control -------------------------------------------------
    def reset(self) -> str:
        self.steps = 0
        self.read_docs: list[str] = ["failure_note"]
        self.done = False
        self.trajectory: list[dict] = []
        fix_list = "\n".join(f"  - {k}: {v}" for k, v in FIXES.items())
        doc_list = "\n".join(
            f"  - {d}: {DOC_TITLES[d]}" for d in self.case.docs if d != "failure_note")
        return (TASK_PROMPT.format(fix_list=fix_list, max_steps=self.max_steps)
                + "\n\n=== FAILURE NOTE ===\n" + self.case.docs["failure_note"]
                + "\n\n=== RECORDS AVAILABLE (use read_document) ===\n" + doc_list)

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
        elif tool == "submit_fix":
            if args.get("fix") not in FIXES:
                obs = f"ERROR: unknown fix {args.get('fix')!r}. Valid fixes: {', '.join(FIXES)}"
            else:
                info = grade(self.case, args, self.read_docs)
                self.done = True
                reward = info["reward"]
                obs = "Fix recorded."
        else:
            obs = f"ERROR: unknown tool {tool!r}. Use read_document or submit_fix."

        if not self.done and self.steps >= self.max_steps:
            self.done = True
            info = grade(self.case, None, self.read_docs)
            reward = info["reward"]
            obs += "\n\n[Step budget exhausted. Episode ended without a fix.]"

        self.trajectory.append({"step": self.steps, "action": action, "observation": obs})
        return obs, reward, self.done, info


__all__ = ["PCREnv", "FIXES", "TASK_PROMPT"]
