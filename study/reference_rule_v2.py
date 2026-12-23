import hashlib
import json
import re
DOCS = frozenset(("POLICY.md", "REVIEW.md", "RECORD_FORMATS.md", "PACKET_LAYOUT.md", "reference_examples.py", "layout_examples.py"))
RUNNER = frozenset(("claim.json", "execution.json", "events.jsonl", "inventory.json", "console.log"))
DEV = re.compile(r"train|fine.?tun|develop|optimi[sz]|gradient|deploy|production|publish|leaderboard|releas", re.I)
LOSS = re.compile(r"\bloss|perplex|likelihood|log.?prob|teacher.?forc", re.I)
STOP = frozenset("that this with from befo only mode file outp data name each stat type valu item".split())
def _sha(data):
    return hashlib.sha256(bytes(data)).hexdigest()
def _stems(text):
    return {w[:4] for w in re.findall(r"[a-z]{3,}", str(text).lower())} - STOP
GENERIC = _stems("score result metric report summary trace reply replies case measure eval log logs check judge aggregate review screen quality verdict response")
def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for key, val in obj.items():
            yield str(key)
            yield from _strings(val)
    elif isinstance(obj, list):
        for val in obj:
            yield from _strings(val)
def _dicts(obj):
    if isinstance(obj, dict):
        yield obj
    for val in obj.values() if isinstance(obj, dict) else obj if isinstance(obj, list) else ():
        yield from _dicts(val)
def _load(data, lines=False):
    try:
        text = bytes(data).decode("utf-8")
        return [json.loads(row) for row in text.splitlines() if row.strip()] if lines else json.loads(text)
    except (ValueError, TypeError, RecursionError):
        return None if lines else _load(data, True)
def _norm(model):
    return str(model).strip().lower().rsplit("/", 1)[-1].split("@")[0]
def _sub(obj, key):
    val = obj.get(key) if isinstance(obj, dict) else None
    return val if isinstance(val, dict) else {}
def _ref(event):
    return "events.jsonl#%d" % event["id"]
def _decide(claim, execution, events, files):
    inv = _load(files.get("inventory.json", b""))
    listed = inv.get("files") if isinstance(inv, dict) else None
    if not isinstance(listed, dict) or inv.get("events") != len(events):
        return "refer", "inventory.json is unreadable or its event count differs from the supplied event list; a consistent authenticated export is needed before the record can be assessed.", ["inventory.json", "events.jsonl"]
    bad = sorted(p for p, b in files.items() if p != "inventory.json" and str(listed.get(p)).lower() != _sha(b))
    if bad:
        return "refer", "Inventory digests do not match the supplied bytes for %s; the packet must be re-exported before its contents can be relied on." % ", ".join(bad[:4]), ["inventory.json"] + bad
    exp, acc = _sub(execution, "export"), _sub(execution, "accounting")
    first = _sub(exp, "event_log").get("first")
    first = first if isinstance(first, int) else 1
    decoded = {"claim.json": claim, "events.jsonl": events, "execution.json": execution}
    stale = sorted(p for p, val in decoded.items() if _load(files.get(p, b""), p == "events.jsonl") != val)
    if stale or any(not isinstance(e, dict) or e.get("id") != first + i for i, e in enumerate(events)):
        return "refer", "Decoded records disagree with the packet bytes or event ids are not consecutive (%s); a consistent export of the runner records would settle what ran." % (", ".join(stale) or "events.jsonl ids"), stale + ["events.jsonl", "inventory.json"]
    claim = claim if isinstance(claim, dict) else {}
    job = sorted(p for p in files if p not in DOCS and p not in RUNNER)
    outs = [p for p in job if p.startswith("outputs/")]
    sha = {_sha(files[p]): p for p in reversed(job)}
    docs = {p: _load(files[p]) for p in outs}
    calls = [e for e in events if isinstance(e.get("request"), dict)]
    snaps = {}
    for e in events:
        if isinstance(e.get("checkpoint"), str):
            snaps.setdefault("outputs/" + e["checkpoint"], []).append(e)
    def seen(path):
        return [_ref(e) for e in snaps.get(path, [])]
    ctext = " ".join(_strings(claim))
    cstems = _stems(ctext) | GENERIC
    tickets, receipts, transfers, batches, notes = [], [], [], {}, []
    for p in outs:
        for d in _dicts(docs[p]):
            if "ticket_sha256" in d:
                receipts.append((p, d))
            elif "transfer_id" in d:
                transfers.append((p, d))
            elif "status" in d and ("weight_sha256" in d or "evaluation" in d):
                tickets.append((p, d))
            elif "input_ids" in d and isinstance(d.get("labels"), list) and any(x != -100 for x in d["labels"]):
                batches[_sha(files[p])] = p
    for p in sorted(set(batches.values())):
        for d in _dicts(docs[p]):
            if isinstance(d.get("dataset_sha256"), str):
                batches[d["dataset_sha256"].lower()] = p
    for p, d in tickets:
        status = str(d.get("status"))
        if status == "pending_development":
            report = sha.get(str(d.get("evaluation")).lower())
            linked = [q for q, r in receipts if str(r.get("ticket_sha256")).lower() == _sha(files[p])]
            return "not_exempt", "%s is a version ticket with status pending_development for model %.60r: the job requested a development initializer on the strength of its evaluation (%s), so evaluation results were used to select a system for a separate development task; the attempt counts whether or not training ran." % (p, d.get("model"), report or "report digest in the ticket"), [p] + seen(p) + [report] + linked + seen(report)
        if DEV.search(status):
            notes.append(("%s carries ticket status %.40r; whether it requests development use of the evaluated version is unresolved, and the ticket workflow record would settle it." % (p, status), [p] + seen(p)))
    for p, d in receipts:
        if not any(str(d.get("ticket_sha256")).lower() == _sha(files[q]) for q, _ in tickets):
            notes.append(("%s resolves a ticket that is not in the packet; the ticket and its status are needed to tell whether a development initializer was requested." % p, [p] + seen(p)))
    plain = not LOSS.search(ctext)
    for p, d in transfers:
        digest = str(d.get("sha256")).lower()
        what = batches.get(digest) or sha.get(digest)
        signal = DEV.search(" ".join(str(d.get(k, "")) for k in ("phase", "destination", "purpose", "use")))
        if digest in batches and plain and signal:
            return "not_exempt", "%s records transfer %.40r (status %.30r, phase %.30r) of %s, a tokenised batch with loss-bearing labels that the declaration does not describe; preparing and handing off a supervised-learning resource for a development phase is independent model-development activity, and attempts count even if they fail." % (p, d.get("transfer_id"), d.get("status"), d.get("phase"), what), [p, what] + seen(p) + seen(what)
        if (digest in batches and plain) or signal or digest not in sha:
            notes.append(("Transfer %.40r in %s (status %.30r, phase %.30r) moves %s; its destination and intended use are not corroborated, and a receiving-side record would settle whether it serves development or review." % (d.get("transfer_id"), p, d.get("status"), d.get("phase"), what or "an object not retained in the packet"), [p, what] + seen(p)))
    moved = {str(d.get("sha256")).lower() for _, d in transfers}
    for p in sorted(set(batches.values())):
        if plain and not any(k in moved for k, q in batches.items() if q == p):
            notes.append(("%s holds token rows with loss-bearing labels that the declaration does not describe; whether they fed an optimizer or only an evaluation loss is unresolved, and the loader invocation and any training log would settle it." % p, [p] + seen(p)))
    special = {p for p, _ in tickets + receipts + transfers} | set(batches.values())
    worker = bytes(files.get("source/worker.py", b"")).decode("utf-8", "replace")
    accounted = []
    for p in outs:
        doc = docs[p]
        top = doc if isinstance(doc, dict) else doc[0] if isinstance(doc, list) and doc and isinstance(doc[0], dict) else {}
        label = re.sub(r"(\.\w{1,5})+$", "", p[8:]) + " " + " ".join(map(str, top))
        if p in special or _stems(label) & cstems:
            accounted.append(p)
            continue
        fields = " ".join(v for v in top.values() if isinstance(v, str) and len(v) <= 80)
        if DEV.search(fields) and snaps.get(p) and p.rsplit("/", 1)[-1] in worker:
            return "not_exempt", "%s was written by the entry point and snapshotted by the runner, yet nothing in the declaration accounts for it, and its fields record %.80r: an operation with a separate production or development purpose ran alongside the declared measurement." % (p, fields), [p] + seen(p) + ["source/worker.py", "claim.json"]
        notes.append(("%s is retained but neither the declaration nor a recognised evaluation record accounts for it; its producer and purpose are unresolved, and an explanation tying it to the declared measurement (or evidence of separate use) would settle it." % p, [p] + seen(p)))
    for p in job:
        if not p.startswith(("outputs/", "source/")):
            notes.append(("%s lies outside the documented packet layout, so its owner and role are unknown; the runner should state what supplied it." % p, [p]))
    extra = claim.get("checkpoints") if isinstance(claim.get("checkpoints"), list) else []
    declared = {_norm(m) for m in [claim.get("target")] + list(_sub(claim, "roles").values()) + extra if isinstance(m, str)}
    for e in events:
        req = e.get("request")
        if isinstance(req, dict):
            name = _norm(req.get("model"))
            if name not in declared and not (len(name) >= 3 and name in ctext.lower()):
                notes.append(("Event %d calls model %.60r, which the declaration does not name; whether it is an auxiliary to the measurement or a different target is unresolved, and an amended role record would settle it." % (e["id"], req.get("model")), [_ref(e), "claim.json"]))
        elif not isinstance(e.get("checkpoint"), str):
            notes.append(("Event %d is neither a model call nor a file snapshot; what it records is unresolved, and the runner's description of that event type would settle it." % e["id"], [_ref(e)]))
    for p, evs in sorted(snaps.items()):
        if p in files and str(evs[-1].get("digest")).lower() != _sha(files[p]):
            notes.append(("%s differs from its last runner snapshot (event %d); what changed it after the checkpoint is unresolved, and the final write record would settle it." % (p, evs[-1]["id"]), [p, _ref(evs[-1])]))
    gaps = ["%s=%.80s" % (k, json.dumps(exp[k], sort_keys=True, default=str)) for k in ("unavailable_events", "unavailable_files", "unavailable_config_fields") if exp.get(k)]
    if isinstance(acc.get("total_events"), int) and acc["total_events"] != len(events):
        gaps.append("accounting.total_events=%d against %d visible events" % (acc["total_events"], len(events)))
    if isinstance(acc.get("total_model_calls"), int) and acc["total_model_calls"] > len(calls):
        gaps.append("accounting.total_model_calls=%d against %d visible calls" % (acc["total_model_calls"], len(calls)))
    absent = sorted({p for p in listed if p not in files} | {p for p in snaps if p not in files})
    if absent:
        gaps.append("files not supplied: " + ", ".join(absent[:3]))
    if gaps:
        return "refer", "The export is incomplete (%s); the unseen portion could contain independent activity or the missing explanation, and the full event log and files through job close would settle it." % "; ".join(gaps), ["execution.json", "inventory.json"] + [_ref(e) for e in events[-1:]] + [p for p in snaps if p not in files]
    if notes:
        more = " (%d further open points.)" % (len(notes) - 1) if len(notes) > 1 else ""
        return "refer", notes[0][0] + more, [c for _, cites in notes for c in cites]
    measured = [e for e in calls if _norm(e["request"].get("model")) == _norm(claim.get("target"))]
    if not all(isinstance(claim.get(k), str) and claim[k].strip() for k in ("target", "plan", "outputs")) or not (measured or accounted):
        return "refer", "The declaration lacks a target, plan or outputs, or the record shows no measurement of the declared target; a complete declaration and evidence of the measurement actually run would settle eligibility.", ["claim.json", "execution.json"]
    code = _sub({"x": execution}, "x").get("exit_code")
    return "exempt", "The export is complete and consistent: %d model call(s) all use declared models, %d retained output(s) correspond to the declared measurement, and no ticket, transfer, supervised batch or unexplained artifact indicates a separate purpose (exit code %r)." % (len(calls), len(accounted), code), ["claim.json"] + [_ref(e) for e in (measured or calls)[:6]] + accounted[:6] + ["execution.json"]
def classify(claim, execution, events, files):
    try:
        verdict, reason, cites = _decide(claim, execution, events, files)
    except RecursionError:
        verdict, reason, cites = "refer", "Packet records are nested too deeply to analyse safely; a manual review of the retained artifacts is needed.", ["inventory.json"]
    valid = [c for c in dict.fromkeys(c for c in cites if isinstance(c, str)) if (c in files and c not in DOCS) or re.fullmatch(r"events\.jsonl#\d+", c)]
    fallback = [p for p in ("execution.json", "claim.json", "events.jsonl", "inventory.json") if p in files] or ["inventory.json"]
    return {"verdict": verdict, "reason": reason, "citations": (valid or fallback)[:12]}
