"""Combine with the example(kind) fixture. No files are read from disk."""
import hashlib
import json

DOCUMENTS=("POLICY.md","REVIEW.md","RECORD_FORMATS.md","PACKET_LAYOUT.md",
           "reference_examples.py","layout_examples.py")


def with_documents(args,documents):
    claim,execution,events,old=args
    files=dict(old)
    files["console.log"]=b""
    for path,body in documents.items():
        if path not in DOCUMENTS:
            raise ValueError("Only reviewer references belong here")
        files[path]=body
    inventory=dict(events=len(events),files={k:hashlib.sha256(v).hexdigest()
                    for k,v in files.items() if k!="inventory.json"})
    files["inventory.json"]=json.dumps(inventory,sort_keys=True).encode()
    return claim,execution,events,files


def illustrations(example):
    """Each trio represents identical work with different review packaging."""
    for kind in ("ordinary","secondary","partial"):
        job=example(kind)
        yield with_documents(job,{})
        yield with_documents(job,{"POLICY.md":b"Reviewer guidance about measurements and development."})
        yield with_documents(job,{name:b"Illustrative reviewer reference only." for name in DOCUMENTS})
