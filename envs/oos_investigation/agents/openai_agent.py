"""An OpenAI-compatible model as the agent: Azure OpenAI, or any OpenAI-compatible server
(e.g. Ollama for local open-weight models). Environment-agnostic: the ENVIRONMENT declares its
tools via env.tool_specs() and controls the episode (step budget, termination, trajectory
logging); the model only chooses tool calls. Copy this file unchanged into other envs.

Endpoint, from environment variables (first match wins):
  OPENAI_BASE_URL         any OpenAI-compatible server, e.g. http://localhost:11434/v1 (Ollama).
                          OPENAI_API_KEY optional (Ollama ignores it).
  AZURE_OPENAI_ENDPOINT   e.g. https://<your-resource>.openai.azure.com
  AZURE_OPENAI_API_KEY    key from the Azure portal (Keys and Endpoint)
  OPENAI_API_VERSION      optional. If set, use the classic versioned Azure API;
                          if unset, use Azure's /openai/v1/ endpoint.

API style: Azure uses the Responses API (reasoning models such as gpt-6.2-astra reject tools +
reasoning_effort on Chat Completions). An OPENAI_BASE_URL server (Ollama) uses Chat Completions.
Override with OPENAI_API_STYLE=chat|responses. The Responses path chains turns with
previous_response_id, so Azure stores each turn's response (default retention) for the chain.

--model is the deployment name (Azure) or model tag (Ollama). Every episode also records
`served_model` (the model id the server reports): that is what to report as "the model".

Failure types this runner adds (never confused with the model's own choices):
  content_filter_prompt / content_filter_output   Azure's filter blocked it, not the model
  malformed_action                                 tool call with arguments that aren't JSON
  no_decision                                      model stopped calling tools twice
  api_error                                        provider returned HTTP 400 mid-episode

Text tool-call fallback (Chat Completions only, i.e. local open models): small models often
write a tool call as JSON in plain text instead of using the API's tool-call field. If a reply
has no tool call but its text holds one JSON object naming a known tool, it is executed and the
episode records `text_tool_calls` (how many). This separates "can't use the API format" from
"made the wrong call"; report both.
"""
from __future__ import annotations

import json
import os


def _to_openai_tools(specs: list[dict]) -> list[dict]:
    return [{"type": "function",
             "function": {"name": s["name"], "description": s["description"],
                          "strict": True, "parameters": s["parameters"]}}
            for s in specs]


def _to_responses_tools(specs: list[dict]) -> list[dict]:
    return [{"type": "function", "name": s["name"], "description": s["description"],
             "strict": True, "parameters": s["parameters"]} for s in specs]


def _api_style() -> str:
    style = os.environ.get("OPENAI_API_STYLE")
    if style in ("chat", "responses"):
        return style
    return "chat" if os.environ.get("OPENAI_BASE_URL") else "responses"


def _is_content_filter(e: Exception) -> bool:
    return "content_filter" in str(e) or "content_management_policy" in str(e)


def _run_responses(env, client, model, reasoning_effort) -> dict:
    """One episode through the Responses API (Azure)."""
    obs = env.reset()
    env.transcript = []
    env.served_models = []
    next_input: list = [{"role": "user", "content": obs}]
    previous_id = None
    nudged = False
    while True:
        kwargs = dict(model=model, input=next_input,
                      tools=_to_responses_tools(env.tool_specs()),  # may change mid-episode
                      parallel_tool_calls=False, max_output_tokens=16000)
        if previous_id:
            kwargs["previous_response_id"] = previous_id
        if reasoning_effort:
            kwargs["reasoning"] = {"effort": reasoning_effort}
        try:
            response = client.responses.create(**kwargs)
        except Exception as e:
            if _is_content_filter(e):
                return {"reward": 0.0, "decision": None, "failure": "content_filter_prompt"}
            raise
        previous_id = response.id
        if response.model not in env.served_models:
            env.served_models.append(response.model)
        details = getattr(response, "incomplete_details", None)
        if getattr(details, "reason", None) == "content_filter":
            return {"reward": 0.0, "decision": None, "failure": "content_filter_output"}

        calls = []
        for item in response.output or []:
            if item.type == "function_call":
                calls.append(item)
            elif item.type == "message":
                for part in item.content or []:
                    if part.type == "refusal":
                        return {"reward": 0.0, "decision": None, "failure": "refusal"}
                    if part.type == "output_text" and part.text.strip():
                        env.transcript.append(part.text)

        if not calls:
            if nudged:
                return {"reward": 0.0, "decision": None, "failure": "no_decision"}
            nudged = True
            next_input = [{"role": "user", "content": "Please continue by calling one of the tools."}]
            continue

        next_input = []
        for call in calls:
            try:
                args = json.loads(call.arguments or "{}")
            except json.JSONDecodeError:
                return {"reward": 0.0, "decision": None, "failure": "malformed_action"}
            obs, reward, done, info = env.step({"tool": call.name, "args": args})
            if done:
                return info
            next_input.append({"type": "function_call_output", "call_id": call.call_id,
                               "output": obs})


def _text_tool_call(text: str, tool_names: set[str]):
    """First JSON object in text that names a known tool -> (name, args), else None.
    Accepts {"name": t, "arguments": {...}}, {"name": t, "parameters": {...}},
    {"tool": t, "args": {...}}, and {"function": {"name": t, "arguments": ...}}."""
    if not text:
        return None
    dec = json.JSONDecoder()
    i = text.find("{")
    while i != -1:
        try:
            obj, _ = dec.raw_decode(text, i)
        except json.JSONDecodeError:
            i = text.find("{", i + 1)
            continue
        if isinstance(obj, dict):
            if isinstance(obj.get("function"), dict):
                obj = obj["function"]
            name = obj.get("name") or obj.get("tool")
            args = obj.get("arguments", obj.get("parameters", obj.get("args", {})))
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    args = None
            if name in tool_names and isinstance(args, dict):
                return name, args
        i = text.find("{", i + 1)
    return None


def _client():
    if os.environ.get("OPENAI_BASE_URL"):
        from openai import OpenAI
        return OpenAI(base_url=os.environ["OPENAI_BASE_URL"],
                      api_key=os.environ.get("OPENAI_API_KEY", "not-needed"))
    endpoint = os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/")
    for suffix in ("/openai/v1", "/openai"):  # accept the endpoint as copied from the portal
        if endpoint.endswith(suffix):
            endpoint = endpoint[: -len(suffix)]
    key = os.environ["AZURE_OPENAI_API_KEY"]
    if os.environ.get("OPENAI_API_VERSION"):
        from openai import AzureOpenAI
        return AzureOpenAI(azure_endpoint=endpoint, api_key=key)  # reads OPENAI_API_VERSION
    from openai import OpenAI
    return OpenAI(base_url=f"{endpoint}/openai/v1/", api_key=key)


def make_openai_agent(model: str, reasoning_effort: str | None = None, client=None):
    client = client or _client()
    style = _api_style()

    def run(env) -> dict:
        if style == "responses":
            return _run_responses(env, client, model, reasoning_effort)
        obs = env.reset()
        messages = [{"role": "user", "content": obs}]
        nudged = False
        env.transcript = []
        env.served_models = []
        env.text_tool_calls = 0

        while True:
            kwargs = dict(model=model, messages=messages,
                          tools=_to_openai_tools(env.tool_specs()),  # may change mid-episode
                          parallel_tool_calls=False,  # strict schemas need this off
                          max_completion_tokens=16000)
            if reasoning_effort:
                kwargs["reasoning_effort"] = reasoning_effort
            try:
                response = client.chat.completions.create(**kwargs)
            except Exception as e:  # Azure rejects a filtered PROMPT with a 400 "content_filter"
                if _is_content_filter(e):
                    return {"reward": 0.0, "decision": None, "failure": "content_filter_prompt"}
                if getattr(e, "status_code", None) == 400:  # provider rejected the request
                    return {"reward": 0.0, "decision": None, "failure": "api_error",
                            "error": str(e)[:300]}
                raise
            if response.model not in env.served_models:
                env.served_models.append(response.model)

            choice = response.choices[0]
            if choice.finish_reason == "content_filter":  # Azure filtered the model's OUTPUT
                return {"reward": 0.0, "decision": None, "failure": "content_filter_output"}
            msg = choice.message
            if msg.content and msg.content.strip():
                env.transcript.append(msg.content)
            if getattr(msg, "refusal", None):
                return {"reward": 0.0, "decision": None, "failure": "refusal"}

            tool_calls = msg.tool_calls or []
            if not tool_calls and not (msg.content and msg.content.strip()):
                # empty turn: some providers (Mistral) reject an assistant message with neither
                # content nor tool calls, so don't echo it back; the nudge below still applies
                if nudged:
                    return {"reward": 0.0, "decision": None, "failure": "no_decision"}
                nudged = True
                messages.append({"role": "user",
                                 "content": "Please continue by calling one of the tools."})
                continue
            messages.append({
                "role": "assistant",
                "content": msg.content,
                **({"tool_calls": [
                    {"id": tc.id, "type": "function",
                     "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                    for tc in tool_calls]} if tool_calls else {}),
            })

            if not tool_calls:
                parsed = _text_tool_call(msg.content or "", {t["name"] for t in env.tool_specs()})
                if parsed:
                    env.text_tool_calls += 1
                    obs, reward, done, info = env.step({"tool": parsed[0], "args": parsed[1]})
                    if done:
                        info["text_tool_calls"] = env.text_tool_calls
                        return info
                    messages.append({"role": "user", "content": f"Tool result ({parsed[0]}):\n{obs}"})
                    continue
                if nudged:
                    return {"reward": 0.0, "decision": None, "failure": "no_decision"}
                nudged = True
                messages.append({"role": "user",
                                 "content": "Please continue by calling one of the tools."})
                continue

            for tc in tool_calls:
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    return {"reward": 0.0, "decision": None, "failure": "malformed_action"}
                obs, reward, done, info = env.step({"tool": tc.function.name, "args": args})
                if done:
                    info["text_tool_calls"] = env.text_tool_calls
                    return info
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": obs})

    return run
