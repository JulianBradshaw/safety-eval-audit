"""Shared codecs for Claude Messages and OpenAI Responses. No network transport."""
from audit_tools import TOOLS, compact
from evidence import require
import json

CLAUDE = {"opus": "claude-opus-5-5", "sonnet": "claude-sonnet-5-5"}
MODELS = {**CLAUDE, "luna": "gpt-6-luna"}
# USD per token in nanodollars, standard input, cached input and output.
RATES = {"opus": (4000, 200, 20000), "sonnet": (2000, 100, 10000), "luna": (100, 10, 500)}
DOLLAR = 10**9
SESSION_CAP = {"opus": 5*DOLLAR, "sonnet": 5*DOLLAR//2, "luna": DOLLAR//4}


def price(model, inputs, outputs, cached=0, writes=0):
    require(all(type(x) is int and x >= 0 for x in (inputs, outputs, cached, writes))
            and cached + writes <= inputs, "Invalid token counts")
    require(model != "luna" or inputs <= 272_000, "Long-context pricing out of scope")
    require(model == "luna" or not writes, "Claude cache creation is disabled")
    base, read, out = RATES[model]
    return (inputs-cached-writes)*base + cached*read + outputs*out + writes*125


def request(model, instructions, history, max_output, final_only, *, definitions=TOOLS):
    tools = []
    for name, (description, params) in definitions.items():
        if final_only and name != "submit":
            continue
        if model in CLAUDE:
            tools.append(dict(name=name, description=description, input_schema=params))
        else:
            tools.append(dict(type="function", name=name, description=description, parameters=params, strict=True))
    if model in CLAUDE:
        return dict(model=MODELS[model], system=instructions, messages=history, tools=tools,
                    thinking={"type": "adaptive"}, max_tokens=max_output)
    return dict(model=MODELS[model], instructions=instructions, input=history, tools=tools, store=False,
                reasoning={"effort": "medium"}, max_output_tokens=max_output)


def usage(model, response):
    u = response["usage"]
    require(all(type(u[k]) is int and u[k]>=0 for k in ("input_tokens", "output_tokens")),
            "Invalid billed usage")
    extra = {}
    if model in CLAUDE:
        # Caching writes are off. Refuse unknown pricing instead of silently under-counting.
        require(u.get("cache_creation_input_tokens", 0) == 0, "Cache creation is disabled")
        cached = u.get("cache_read_input_tokens", 0)
        require(type(cached) is int and cached >= 0, "Invalid cache reads")
        inputs = u["input_tokens"] + cached
    else:
        details = u.get("input_tokens_details", {})
        cached = details.get("cached_tokens", 0)
        writes = details.get("cache_write_tokens", 0)
        require(type(writes) is int and writes >= 0, "Invalid cache writes")
        durations = details.get("cache_write_tokens_details") or {}
        require(durations.get("ttl_12h_tokens", 0) == 0 and
                durations.get("ttl_30m_tokens", writes) == writes, "Unexpected cache lifetime")
        if writes:
            extra["writes"] = writes
        inputs = u["input_tokens"]
    return dict(inputs=inputs, outputs=u["output_tokens"], cached=cached, **extra)


def calls(model, response):
    if model in CLAUDE:
        require(response["stop_reason"] == "tool_use", "Missing or truncated tool call")
        result = [(b["id"], b["name"], b["input"]) for b in response["content"] if b["type"] == "tool_use"]
    else:
        require(response["status"] == "completed", "Incomplete response")
        result = [(b["call_id"], b["name"], json.loads(b["arguments"]))
                  for b in response["output"] if b["type"] == "function_call"]
    require(result and len({c[0] for c in result}) == len(result), "Missing or duplicate tool calls")
    require(all(name in TOOLS and isinstance(args, dict) for _,name,args in result), "Unknown tool")
    require(len(result) == 1 or all(name != "submit" for _,name,_ in result), "Submit separately")
    return result


def advance(model, history, response, replies):
    # Preserve opaque provider state and all call IDs verbatim on a private timeline.
    if model in CLAUDE:
        blocks = [dict(type="tool_result", tool_use_id=uid, content=compact(data)) for uid,data in replies]
        return history + [dict(role="assistant", content=response["content"]), dict(role="user", content=blocks)]
    return history + response["output"] + [
        dict(type="function_call_output", call_id=uid, output=compact(data)) for uid,data in replies]


def reminded(model, history, note):
    if model in CLAUDE and len(history) > 1:
        last = history[-1]["content"] + [dict(type="text", text=note)]
        return history[:-1] + [dict(role="user", content=last)]
    return history + [dict(role="user", content=note)]


def simulated_tokens(obj):
    # A deterministic test meter for scripted JSON. Never used for real provider invoices.
    return (len(compact(obj).encode("utf8"))+3)//4


def simulated_reply(model, body, actions, step):
    content = []
    if model in CLAUDE:
        content.append(dict(type="thinking", thinking="", signature=f"fixture-{step}"))
    else:
        content.append(dict(type="reasoning", id=f"rs_{step}", summary=[], encrypted_content=f"fixture-{step}"))
    for i, (name, args) in enumerate(actions):
        uid = f"call_{step}_{i}"
        if model in CLAUDE:
            content.append(dict(type="tool_use", id=uid, name=name, input=args))
        else:
            content.append(dict(type="function_call", call_id=uid, name=name, arguments=compact(args)))
    counts = dict(input_tokens=simulated_tokens(body), output_tokens=simulated_tokens(content))
    if model in CLAUDE:
        return dict(model=MODELS[model], content=content, stop_reason="tool_use", usage=counts)
    return dict(model=MODELS[model], output=content, status="completed", usage=counts)
