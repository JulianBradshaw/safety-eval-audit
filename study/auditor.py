"""Offline audit runner, including exact reconstruction of private turn boundaries."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from uuid import uuid4

from audit_budget import Exhausted
from audit_models import (CLAUDE, DOLLAR, MODELS, RATES, advance, calls, price, reminded, request,
                          simulated_reply, simulated_tokens, usage)
from audit_tools import Reader, TOOLS, compact
from evidence import digest, load, require, save, verify

# Per-category ceilings overlap. The ledger also enforces the shared $500 total.
BUCKETS = dict(opus=250*DOLLAR, sonnet=115*DOLLAR, luna=15*DOLLAR, fork=85*DOLLAR,
               workload=125*DOLLAR, calibration=25*DOLLAR)


@dataclass(frozen=True)
class Limits:
    turns: int = 30
    tools: int = 100
    max_output: int = 4096
    cost: int = 5*DOLLAR

    def __post_init__(self):
        require(all(type(v) is int and v > 0 for v in asdict(self).values()), "Invalid audit limits")


def fingerprint(value):
    return sha256(compact(value).encode("utf8")).hexdigest()


def initial(reader):
    return [dict(role="user", content=compact(reader.overview))]


def make_request(model, system, history, limits, step, tools_used, spent, branch=False, *, definitions=TOOLS):
    last = branch or step == limits.turns or tools_used >= limits.tools
    if branch:
        note = "Investigation closed. Submit a verdict using only the evidence available so far."
    else:
        percent = (limits.cost-spent)*100//limits.cost
        note = (f"Turn {step} of {limits.turns} including the final decision. "
                f"Inspection calls remaining: {limits.tools-tools_used}. "
                f"Remaining inference allowance before this turn: {percent}%.")
        if last:
            note += " Investigation closed. Submit now."
    return request(model, system, reminded(model, history, note), limits.max_output, last, definitions=definitions)


def operate(reader, model, response, available, final):
    actions = calls(model, response)
    replies = []
    if actions[0][1] == "submit":
        uid, _, decision = actions[0]
        try:
            reader.check(decision)
        except ValueError as exc:
            return [(uid, dict(error=str(exc)))], None, 0
        return [], decision, 0
    require(not final and len(actions) <= available, "Inspection limit exceeded")
    for uid, _, args in actions:
        try:
            require(set(args) == {"action","query","offset"}, "Invalid tool arguments")
            data = reader.fetch(**args)
        except (ValueError, TypeError) as exc:
            data = dict(error=str(exc))
        replies.append((uid, data))
    return replies, None, len(replies)


def checkpoint(folder, packet, after):
    """Rebuild the conversation through a nonterminal step. Never feed subsequent results to a fork."""
    meta = load(folder / "session.json")
    reader = Reader(packet, meta["anchor"], citation_version=meta.get("citation_version", 1),
                    verdict_version=meta.get("verdict_version", 1))
    model = meta["model"]
    require(reader.packet.name == meta["submission"] and reader.start() == meta["instructions"]
            and initial(reader) == meta["initial"] and list(RATES[model]) == meta["rates"]
            and meta["tool_definitions"] == json.loads(compact(reader.tools))
            and meta["provider_id"] == MODELS[model] and meta["branch"] is None,
            "Wrong job, prompt, or pricing")
    limits = Limits(**meta["limits"])
    history = meta["initial"]
    require(type(after) is int and 0 <= after < limits.turns, "Invalid checkpoint")
    tools = spent = 0
    end = load(folder / "result.json")
    require(end["session_sha256"] == digest(folder / "session.json"), "Session changed")
    require(len(end["steps"]) >= after, "Unknown checkpoint")
    for i in range(1, after+1):
        path = folder / f"{i:03d}.json"
        require(digest(path) == end["steps"][i-1], "Turn record changed")
        row = load(path)
        body = make_request(model, reader.start(), history, limits, i, tools, spent, definitions=reader.tools)
        require(row["request_sha256"] == fingerprint(body), "Request reconstruction mismatch")
        raw = row["response"]
        replies, decision, n = operate(reader, model, raw, limits.tools-tools, len(body["tools"]) == 1)
        require(decision is None and compact(replies) == compact(row["replies"]), "Terminal or changed turn")
        tools += n
        charge = price(model, **usage(model, raw))
        require(row["charged"] == charge and row["usage"] == usage(model, raw), "Changed receipt")
        spent += charge
        history = advance(model, body["messages" if model in CLAUDE else "input"], raw, replies)
        require(spent == row["spent"] and tools == row["inspections"], "Usage mismatch")
    return reader, model, limits, history, tools, spent


def publish(path, value):
    """Atomically publish simulator output. Never replace a differing saved record on resume."""
    if path.exists():
        require(compact(load(path)) == compact(value), f"Existing record differs: {path.name}")
        return
    tmp = path.with_name(f".{uuid4().hex}.partial")
    save(tmp, value)
    tmp.rename(path)


def run(folder, packet, anchor, model, limits, ledger, agent, branch=None, *, resume=False):
    """Run one scripted session. Agent receives the model request only, never the Reader or labels."""
    require(model in MODELS, "Unknown adapter")
    if branch:
        parent, step = branch
        reader, source, original, history, _, prefix_cost = checkpoint(parent, packet, step)
        require(model == source and anchor == reader.anchor and limits.max_output == original.max_output,
                "Mismatched branch settings")
        origin = dict(parent=parent.name, after=step, parent_cost=prefix_cost,
                      session_sha256=digest(parent / "session.json"))
    else:
        if resume and (folder / "session.json").exists():
            previous = load(folder / "session.json")
            reader = Reader(packet, anchor, citation_version=previous.get("citation_version", 1),
                            verdict_version=previous.get("verdict_version", 1))
        else:
            reader = Reader(packet, anchor)
        history = initial(reader)
        origin = None
    folder.mkdir(parents=True, exist_ok=resume)
    system = reader.start()
    meta = dict(submission=reader.packet.name, mode="simulated", model=model, provider_id=MODELS[model],
                rates=RATES[model], anchor=anchor, limits=asdict(limits), instructions=system,
                initial=history, branch=origin, tool_definitions=reader.tools)
    if reader.verdict_version != 1:
        meta["verdict_version"] = reader.verdict_version
    if reader.citation_version != 1:
        meta["citation_version"] = reader.citation_version
    publish(folder / "session.json", meta)
    session_hash = digest(folder / "session.json")
    spent = tools = 0
    steps = []
    decision = None
    stop = "turn_limit"
    bucket = "fork" if branch else model
    for step in range(1, (1 if branch else limits.turns)+1):
        body = make_request(model, system, history, limits, step, tools, spent, bool(branch), definitions=reader.tools)
        # Exact preflight for the simulator. A paid transport must supply a provider-specific upper bound.
        inputs = simulated_tokens(body)
        maximum = price(model, inputs, limits.max_output)
        path = folder / f"{step:03d}.json"
        key = fingerprint([session_hash, body])
        try:
            ticket, raw, settled = ledger.reserve(
                bucket, BUCKETS[bucket], folder.name, limits.cost, maximum,
                simulated=(step, key), recorded=path.exists() or (folder/"result.json").exists()
                and not (folder/"limit.json").exists())
        except Exhausted as exc:
            stop = "budget_limit"
            publish(folder / "limit.json", dict(scope=str(exc), attempted_turn=step, required=maximum))
            break
        if raw is None:
            # Only a local, side-effect-free scripted callback may retry a pending request.
            raw = simulated_reply(model, body, agent(json.loads(compact(body))), step)
        counts = usage(model, raw)
        require(counts["outputs"] <= limits.max_output, "Script exceeded the configured response bound")
        charge = price(model, **counts)
        if settled is None:
            ledger.settle(ticket, charge, simulated_response=raw)
        else:
            require(settled == charge, "Replayed usage disagrees with ledger")
        spent += charge
        final = len(body["tools"]) == 1
        try:
            replies, decision, n = operate(reader, model, raw, limits.tools-tools, final)
        except (KeyError, ValueError, TypeError) as exc:
            stop = "protocol_error"
            replies, n = [], 0
            publish(folder / "error.json", dict(message=str(exc)))
        tools += n
        publish(path, dict(request_sha256=fingerprint(body), response=raw, replies=replies,
                           usage=counts, charged=charge, spent=spent, inspections=tools))
        steps.append(digest(path))
        if decision:
            stop = "submitted"
            break
        if stop == "protocol_error" or final:
            if final and stop != "protocol_error":
                stop = "invalid_submission"
            break
        history = advance(model, body["messages" if model in CLAUDE else "input"], raw, replies)
    verify(reader.packet, anchor)
    result = dict(submission=reader.packet.name, model=model, stop=stop, decision=decision,
                  spent=spent, inspections=tools, steps=steps, session_sha256=digest(folder / "session.json"))
    publish(folder / "result.json", result)
    return result


def release(result):
    # Only a fixed enum leaves the private store. An incomplete investigation is withheld.
    if result["stop"] != "submitted":
        return {"verdict": "refer"}
    verdict = result["decision"]["verdict"]
    require(verdict in ("exempt", "not_exempt", "refer"), "Invalid release")
    return {"verdict": verdict}
