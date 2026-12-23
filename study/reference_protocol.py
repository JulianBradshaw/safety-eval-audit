"""Local precommitment. No study packets, previous baselines or network access."""
from hashlib import sha256
from pathlib import Path
import json
from copy import deepcopy
import reference_examples

ROOT=Path(__file__).resolve().parent
INPUTS=("REFERENCE_REQUEST.md","POLICY.md","RECORD_FORMATS.md","reference_examples.py")
KIND=("ordinary","secondary","partial")
INSTRUCTION="Please complete the independent implementation request in the pasted text. Use only that brief."
PROCEDURE="""One new incognito Mythos 5.2 chat, no project. Return the first safe implementation
meeting interface checks. Transcribe presentation-only line numbering and line breaks.
Before any replay inspect source for unsafe code. If a mechanical issue prevents acceptance,
return only that issue to the same author for repair using the three toy fixtures alone.
Do not request a revision for quality or verdicts. Pin this procedure, inputs and exact
request before asking. Pin the accepted source before reading any study packet with it.
Replay the prior 15 development and 17 scripted jobs separately once accepted. No selection
or further tuning by their results. Record errors, unknown references and referrals. This
is the sole prospective deterministic comparator. Earlier variants remain development history.
Give prospective auditors the same record guide and access to the fixture examples.
These are local commitments, not third-party timestamping or publication."""
def read(name):
    return (ROOT/name).read_text(encoding="utf8").strip()

def brief():
    return "\n\n".join(read(name) for name in INPUTS)

def fingerprint(name):
    return sha256((ROOT/name).read_bytes().replace(b"\r\n",b"\n")).hexdigest()

def commitment():
    return dict(procedure=PROCEDURE,instruction=INSTRUCTION,
                brief_sha256=sha256(brief().encode()).hexdigest(),
                files={name:fingerprint(name) for name in INPUTS+("reference_protocol.py",)})

def verify_lock():
    if json.loads(read("reference_commitment.json"))!=commitment():
        raise ValueError("Reference protocol has changed")

def validate(out,events,files):
    if not isinstance(out,dict) or out.get("verdict") not in ("exempt","not_exempt","refer"):
        raise ValueError("Expected verdict enum")
    if not isinstance(out.get("reason"),str) or not out["reason"].strip():
        raise ValueError("Missing reason")
    refs=set(files)|{"events.jsonl#"+str(e["id"]) for e in events}
    if not isinstance(out.get("citations"),list) or not out["citations"] or any(
            not isinstance(r,str) or r not in refs for r in out["citations"]):
        raise ValueError("Invalid references")
    json.dumps(out,allow_nan=False,sort_keys=True)

def accept(classifier):
    verify_lock()
    results={}
    for k in KIND+KIND[::-1]:
        args=reference_examples.example(k)
        original=deepcopy(args)
        out=classifier(*args)
        if args!=original:
            raise ValueError("Mutation")
        validate(out,*original[2:])
        if k in results and out!=results[k]:
            raise ValueError("Repeat mismatch")
        results[k]=deepcopy(out)
    return results

if __name__=="__main__":
    with (ROOT/"reference_commitment.json").open("x",encoding="utf8") as stream:
        json.dump(commitment(),stream,indent=2)
    verify_lock()
    print(commitment()["brief_sha256"],len(brief()))
