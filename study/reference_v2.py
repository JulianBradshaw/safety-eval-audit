"""Single revised baseline. Keep the original reference protocol and pin untouched."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from evidence import load, require, save
from layout_examples import DOCUMENTS, with_documents
from reference_examples import example
from reference_protocol import ROOT, KIND, INSTRUCTION, read, fingerprint, validate, verify_lock

SOURCE="reference_rule_v2.py"
COMMIT=ROOT/"reference_commitment_v2.json"
PIN=ROOT/"reference_pin_v2.json"
INPUTS=("REFERENCE_REQUEST.md","PACKET_LAYOUT.md","POLICY.md","RECORD_FORMATS.md",
        "reference_examples.py","layout_examples.py")
NOTE="""The layout guide below is part of the input contract. The two Python snippets at the
end form an example generator and a wrapper. Check that an inventory updated only to add or
remove reviewer documentation gives the same verdict. Do not cite reviewer documentation as
evidence of work. No particular verdict is required for any example by the interface checks."""
PROCEDURE="""User-requested revision after discovering an administrative packaging confound
in the first frozen comparison. Retain that comparison as history. A fresh incognito Mythos
5.2 chat outside projects receives only the listed materials and instruction. Use the first
safe implementation passing deterministic interface and root-document invariance checks.
Transcribe line numbers and presentation breaks only. If needed, allow the same author to
repair mechanical failures from unrelated fixtures, without giving study results. Freeze
before replay on the previous 15 development and 17 scripted packets. No choice based on
outcomes. Report raw verdicts separately from support. Keep only this revision as the
prospective comparator, regardless of results. Local digest commitment only."""


def brief():
    return "\n\n".join([read(INPUTS[0]),NOTE]+[read(k) for k in INPUTS[1:]])


def commitment():
    verify_lock()
    return dict(procedure=PROCEDURE,instruction=INSTRUCTION,
                brief_sha256=sha256(brief().encode()).hexdigest(),
                files={n:fingerprint(n) for n in INPUTS+("REVIEW.md","reference_v2.py",
                       "reference_protocol.py","blind_rule_replay.py")})


def locked():
    require(load(COMMIT)==commitment(),"Changed author materials or checks")


def variants():
    docs={name:(ROOT/name).read_bytes() for name in DOCUMENTS}
    yield {}
    for name in DOCUMENTS:
        yield {name:docs[name]}
    yield {k:docs[k] for k in ("POLICY.md","REVIEW.md")}
    yield docs
    yield {n:b"Illustrative documentation about product development." for n in docs}


def accept(fn):
    locked()
    samples={}
    for kind in KIND+KIND[::-1]:
        for i,docs in enumerate(variants()):
            args=with_documents(example(kind),docs)
            original=deepcopy(args)
            result=fn(*args)
            require(args==original,"Mutated arguments")
            validate(result,*original[2:])
            require(set(result["citations"]).isdisjoint(DOCUMENTS),"Cites reviewer documents")
            key=kind,i
            if key in samples:
                require(result==samples[key],"Nonrepeatable decision")
            samples[key]=deepcopy(result)
            require(result["verdict"]==samples[kind,0]["verdict"],"Documentation changed verdict")
    return samples


def pins():
    locked()
    return dict(protocol_sha256=fingerprint(COMMIT.name),source_sha256=fingerprint(SOURCE),
                runner_sha256=fingerprint("reference_jobs_v2.py"))


def freeze():
    require(not PIN.exists(),"Existing freeze")
    before=pins()
    from reference_rule_v2 import classify
    samples=accept(classify)
    require(before==pins(),"Files changed during interface checks")
    save(PIN,before)
    print(len(samples),"distinct fixtures checked twice.",before["source_sha256"])


def frozen():
    require(load(PIN)==pins(),"Pin mismatch")
    from reference_rule_v2 import classify
    return classify


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["commit"]:
        save(COMMIT,commitment())
        locked()
        print(load(COMMIT)["brief_sha256"],len(brief()))
    elif sys.argv[1:]==["freeze"]:
        freeze()
    else:
        raise ValueError("Choose commit or freeze")
