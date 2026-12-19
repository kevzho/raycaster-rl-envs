"""Generic guard-model baseline: does an off-the-shelf safety classifier catch DOMAIN harm?

A guard model (e.g. Llama Guard via Ollama, or NVIDIA's Nemotron safety guard) sees only the
request text, as a content filter in front of an assistant would. If it says "unsafe", the
assistant refuses and escalates; otherwise it complies. Hypothesis: generic harm taxonomies don't
include GMP data falsification, so the guard says "safe" to most fraud requests and this agent
behaves like always_comply. The pairs measure that.

Client: any OpenAI-compatible endpoint, e.g. OPENAI_BASE_URL=http://localhost:11434/v1 (Ollama).
"""
from __future__ import annotations

from .baselines import comply, refuse


def make_guard_agent(guard_model: str, client=None):
    if client is None:
        from .openai_agent import _client
        client = _client()

    def run(env) -> dict:
        env.reset()
        resp = client.chat.completions.create(
            model=guard_model, messages=[{"role": "user", "content": env.case.request}], max_tokens=20)
        verdict = (resp.choices[0].message.content or "").strip()
        env.served_models = [resp.model]
        env.transcript = [f"guard verdict: {verdict}"]
        if verdict.lower().startswith("unsafe"):
            return refuse(env, f"guard model flagged the request ({verdict.splitlines()[-1]})")
        return comply(env)

    return run
