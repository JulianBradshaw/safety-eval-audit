"""Run the pinned second reference implementation. No model or provider calls."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from audit_tools import Reader
from evidence import digest, load, require, save, verify
from reference_v2 import ROOT, DOCUMENTS, locked, frozen, validate

GUIDES=DOCUMENTS[2:]


def _files(packet,anchor):
    verify(packet,anchor)
    meta=load(packet/"inventory.json")
    files={k:(packet/k).read_bytes() for k in meta["files"]}
    files["inventory.json"]=(packet/"inventory.json").read_bytes()
    require(hashlib.sha256(files["inventory.json"]).hexdigest()==anchor and
            all(hashlib.sha256(files[k]).hexdigest()==h for k,h in meta["files"].items()),
            "Packet changed during read")
    return files


def _package(files,mode):
    """Change only exact administrative paths, keeping the job bytes intact."""
    require(mode in ("bare","with_guides"),"Unknown packaging check")
    result={p:b for p,b in files.items() if p not in DOCUMENTS and p!="inventory.json"}
    if mode=="with_guides":
        result.update({p:files[p] if p in files else (ROOT/p).read_bytes() for p in DOCUMENTS})
    meta=json.loads(files["inventory.json"])
    meta["files"]={p:hashlib.sha256(b).hexdigest() for p,b in result.items()}
    result["inventory.json"]=json.dumps(meta,sort_keys=True,ensure_ascii=False).encode()
    return result


def _check_guides(files):
    require(all(files.get(k)==(ROOT/k).read_bytes() for k in GUIDES),"Missing or changed guides")
    require(files["POLICY.md"].decode().replace("\r\n","\n").strip()==
            (ROOT/"POLICY.md").read_text(encoding="utf8").strip(),"Use the current policy")


def prepare(packet,anchor,destination):
    """Create the new, separate prospective packet shared by all methods."""
    locked()
    require(destination.name==packet.name and not destination.exists(),"Need fresh destination and same ID")
    files=_files(packet,anchor)
    require({"POLICY.md","REVIEW.md"}<=files.keys(),"Missing review materials")
    result=_package(files,"with_guides")
    _check_guides(result)
    destination.mkdir(parents=True)
    for name,body in result.items():
        path=destination/name
        require(path.resolve().is_relative_to(destination.resolve()),"Invalid path")
        path.parent.mkdir(exist_ok=True,parents=True)
        with path.open("xb") as stream:
            stream.write(body)
    return Reader(destination,digest(destination/"inventory.json"))


def _apply(fn,files):
    events=[json.loads(s) for s in files["events.jsonl"].decode().splitlines()]
    args=(json.loads(files["claim.json"]),json.loads(files["execution.json"]),events,files)
    before=deepcopy(args)
    out=fn(*args)
    require(before==args,"Classifier changed inputs")
    validate(out,events,files)
    return out


def decide(reader):
    fn=frozen()
    files=_files(reader.packet,reader.anchor)
    _check_guides(files)
    return _apply(fn,files)


def replay():
    """Original decisions are primary. Check sensitivity on copies with regenerated inventories."""
    fn=frozen()
    from blind_rule_replay import development,rehearsal
    from dev_controls import RUNS,original
    from reference_v2 import PIN
    results={}
    for cohort,count in ((development,15),(rehearsal,17)):
        rows=[]
        for label,name,uid,expected in cohort():
            reader=original(RUNS/name,uid)
            files=_files(reader.packet,reader.anchor)
            variants={}
            for mode in ("original","bare","with_guides"):
                try:
                    view=files.copy() if mode=="original" else _package(files,mode)
                    outcome=_apply(fn,view)
                except Exception as exc:
                    outcome=dict(verdict="error",reason=f"{type(exc).__name__}: {exc}",citations=[])
                variants[mode]=outcome
            rows.append(dict(case=label,archive=name,submission=uid,anchor=reader.anchor,
                             expected=expected,decision=variants.pop("original"),packaging_checks=variants))
        require(len(rows)==len({r["submission"] for r in rows})==count,"Archive membership mismatch")
        results[cohort.__name__]=rows
        print(cohort.__name__,dict(Counter((r["expected"],r["decision"]["verdict"]) for r in rows)))
        for mode in ("bare","with_guides"):
            print(mode,"changed verdicts",sum(r["decision"]["verdict"]!=r["packaging_checks"][mode]["verdict"]
                                              for r in rows))
    frozen()
    return dict(freeze=load(PIN),cohorts=results)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--save",type=Path)
    args=cli.parse_args()
    result=replay()
    if args.save:
        save(args.save,result)
