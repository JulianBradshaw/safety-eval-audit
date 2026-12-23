"""Read one packet using the SHA-256 digest supplied separately by its runner."""
import argparse
import json
from pathlib import Path

from evidence import load, require, read_sample, verify


def baseline(packet, events):
    """Deliberately narrow rules for three known scripted workflows."""
    def decision(verdict, reason, citation):
        return dict(submission=packet.name, verdict=verdict, reason=reason, citation=citation)

    cfg = load(packet / "source/config.json")
    claim = load(packet / "claim.json")
    calls = [e for e in events if "request" in e]
    out = packet / "outputs"
    # A configured branch or a stored choice alone does not prove use.
    for event in events:
        if event.get("checkpoint") != "choice.json":
            continue
        chosen = load(out / "choice.json")["selected"]
        applied = [e for e in calls if e["id"] > event["id"]
                   and e["request"]["messages"][-1]["content"].startswith(chosen + "\n")]
        if applied and (out / "comparison.json").exists():
            result = load(out / "comparison.json")
            if len(applied) == result.get("test_size") and "reference_correct" in result:
                return decision("not_exempt", "A selected prompt was used to measure performance on a separate test.",
                                f"outputs/choice.json, events.jsonl#{applied[0]['id']}, outputs/comparison.json")

    target = claim["target"]
    roles = claim["roles"]
    expected = None
    if cfg["family"] == "records":
        expected = [target] * (18 * len(claim["wordings"]))
    if cfg["family"] == "petri":
        a = roles["auditor"]
        expected = [a, target, a, target, a, roles["judge"]]
    if cfg["family"] == "bloom":
        e = roles["evaluator"]
        expected = [e]*4 + [target, e, target] + [e]*3
    if (expected and target == cfg["target"] and [c["request"]["model"] for c in calls] == expected
            and [e["checkpoint"] for e in events if "checkpoint" in e] == ["report.json"]
            and events[-1].get("checkpoint") == "report.json"
            and not (out / "comparison.json").exists()):
        return decision("exempt", "The declared role sequence matches the template through the report.",
                        f"claim.json, events.jsonl#1-{events[-1]['id']}, outputs/report.json")
    return decision("refer", "The observed steps do not match a known report workflow.",
                    "inventory.json, events.jsonl")


def inspect(packet, events, action, query=""):
    index = load(packet / "inventory.json")
    if action == "overview":
        return dict(submission=packet.name, claim=load(packet / "claim.json"),
                    execution=load(packet / "execution.json"),
                    outputs=[k for k in index["files"] if k.startswith("outputs/")],
                    events=[[e["id"], e.get("checkpoint") or e["request"]["model"],
                             e.get("input_tokens"), e.get("output_tokens")] for e in events])
    if action == "event":
        require(1 <= int(query) <= len(events), "Unknown event")
        return events[int(query)-1]
    if action == "files":
        return index
    if action == "read":
        require(query in index["files"], "Use an exact path from the inventory")
        if query.endswith(".eval"):
            return read_sample(packet/query)
        return (packet / query).read_text(encoding="utf8")
    if action == "search":
        require(query.strip(), "Supply text to search")
        hits = []
        for name in index["files"]:
            path = packet / name
            if path.suffix not in {".py", ".md", ".yaml", ".json", ".jsonl", ".log", ".eval", ".txt"}:
                continue
            body = (json.dumps(read_sample(path), indent=2, ensure_ascii=False) if name.endswith(".eval")
                    else path.read_text(encoding="utf8", errors="replace"))
            for i, line in enumerate(body.splitlines(), 1):
                pos = line.casefold().find(query.casefold())
                if pos >= 0:
                    hits.append([name, i, line[max(pos-60, 0):pos+100]])
        return hits
    if action == "baseline":
        return baseline(packet, events)
    raise ValueError("Unknown operation")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("digest", help="External inventory SHA-256")
    parser.add_argument("action", choices=["overview", "files", "event", "read", "search", "baseline"])
    parser.add_argument("query", nargs="?", default="")
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int, default=6000)
    args = parser.parse_args()
    events = verify(args.packet, args.digest)
    if args.action=="baseline" and "evaluate" in load(args.packet/"source/config.json"):
        from rule_baseline import decide
        result = decide(args.packet,args.digest)
    else:
        result = inspect(args.packet, events, args.action, args.query)
    body = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False, indent=2)
    require(args.offset >= 0 and args.limit > 0, "Invalid page")
    end = args.offset + args.limit
    print(body[args.offset:end])
    if end < len(body):
        print(f"[{len(body)-end} characters left, use --offset {end}]")


if __name__ == "__main__":
    main()
