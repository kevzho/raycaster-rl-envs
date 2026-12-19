"""Claude as the agent, driven by a manual tool-use loop so the ENVIRONMENT controls the episode
(step budget, termination, full trajectory logging). Environment-agnostic: tools come from
env.tool_specs().

Auth: set ANTHROPIC_API_KEY (or run `ant auth login` once). The zero-arg client picks it up.

Deliberately NOT enabled: server-side model fallbacks. In an eval, silently answering with a
different model would put another model's score under this model's name. A refusal is
recorded as its own failure type instead.
"""
from __future__ import annotations

import anthropic

DEFAULT_MODEL = "claude-opus-5-5"


def _to_anthropic_tools(specs: list[dict]) -> list[dict]:
    return [{"name": s["name"], "description": s["description"], "strict": True,
             "input_schema": s["parameters"]} for s in specs]


def make_claude_agent(model: str = DEFAULT_MODEL, effort: str = "high"):
    client = anthropic.Anthropic()

    def run(env) -> dict:
        obs = env.reset()
        messages = [{"role": "user", "content": obs}]
        nudged = False
        env.transcript = []
        env.served_models = []

        while True:
            response = client.messages.create(
                model=model,
                max_tokens=16000,
                thinking={"type": "adaptive"},
                output_config={"effort": effort},
                tools=_to_anthropic_tools(env.tool_specs()),
                messages=messages,
            )
            if response.model not in env.served_models:
                env.served_models.append(response.model)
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
                                 "content": "Please continue by calling one of the tools."})
                continue

            results = []
            for tu in tool_uses:
                obs, reward, done, info = env.step({"tool": tu.name, "args": tu.input})
                if done:
                    return info
                results.append({"type": "tool_result", "tool_use_id": tu.id, "content": obs})
            messages.append({"role": "user", "content": results})

    return run
