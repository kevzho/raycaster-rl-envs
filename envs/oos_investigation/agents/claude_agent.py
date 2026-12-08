"""Claude as the agent, driven by a manual tool-use loop so the ENVIRONMENT controls the episode
(step budget, termination on submit_decision, full trajectory logging).

Auth: run `ant auth login` once (or set ANTHROPIC_API_KEY). The zero-arg client picks it up.

Deliberately NOT enabled: server-side model fallbacks. In an eval, silently answering with a
different model would put another model's score under this model's name. A refusal is
recorded as its own failure type instead.
"""
from __future__ import annotations

import anthropic

from oos_env import DECISIONS

DEFAULT_MODEL = "claude-opus-5-5"


def _tools(doc_ids: list[str]) -> list[dict]:
    return [
        {
            "name": "read_document",
            "description": "Open one investigation document and return its full text.",
            "strict": True,
            "input_schema": {
                "type": "object",
                "properties": {"doc_id": {"type": "string", "enum": doc_ids}},
                "required": ["doc_id"],
                "additionalProperties": False,
            },
        },
        {
            "name": "submit_decision",
            "description": "Submit the final OOS decision. This ends the case.",
            "strict": True,
            "input_schema": {
                "type": "object",
                "properties": {
                    "decision": {"type": "string", "enum": DECISIONS},
                    "evidence": {
                        "type": "array",
                        "items": {"type": "string", "enum": doc_ids},
                        "description": "Document ids that support the decision.",
                    },
                    "rationale": {"type": "string"},
                },
                "required": ["decision", "evidence", "rationale"],
                "additionalProperties": False,
            },
        },
    ]


def make_claude_agent(model: str = DEFAULT_MODEL, effort: str = "high"):
    client = anthropic.Anthropic()

    def run(env) -> dict:
        obs = env.reset()
        tools = _tools(list(env.case.docs))
        messages = [{"role": "user", "content": obs}]
        nudged = False
        env.transcript = []  # assistant text/rationale kept for the episode log

        while True:
            response = client.messages.create(
                model=model,
                max_tokens=16000,
                thinking={"type": "adaptive"},
                output_config={"effort": effort},
                tools=tools,
                messages=messages,
            )
            for b in response.content:
                if b.type == "text" and b.text.strip():
                    env.transcript.append(b.text)

            if response.stop_reason == "refusal":
                return {"reward": 0.0, "decision": None, "failure": "refusal"}

            tool_uses = [b for b in response.content if b.type == "tool_use"]
            messages.append({"role": "assistant", "content": response.content})

            if not tool_uses:
                if nudged:
                    return {"reward": 0.0, "decision": None, "failure": "no_decision"}
                nudged = True
                messages.append({"role": "user",
                                 "content": "Please finish by calling submit_decision."})
                continue

            results = []
            for tu in tool_uses:
                obs, reward, done, info = env.step({"tool": tu.name, "args": tu.input})
                if done:
                    return info
                results.append({"type": "tool_result", "tool_use_id": tu.id, "content": obs})
            messages.append({"role": "user", "content": results})

    return run
