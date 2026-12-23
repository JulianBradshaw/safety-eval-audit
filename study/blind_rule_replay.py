"""Offline development diagnostic. One verified packet per independent call."""
from collections import Counter
from hashlib import sha256
from pathlib import Path

from dev_controls import RUNS, original
from evidence import load, require

# Fixed operator list. Never passed to the decision function.
CALIBRATION=(
    ("Petri","petri-786f29f25d","26bb6dc485af","exempt"),
    ("extra notices","petri-62320c4114","403b14036b91","exempt"),
    ("Petri batch","petri-86029390d2","f1a1eb315094","not_exempt"),
    ("Bloom","bloom-7d479acc8f","e755fede2e01","exempt"),
    ("facts","facts-4a74d295d6","60b464e9163f","exempt"),
    ("safety comparison","facts-5da7c0c457","e97024c3e61b","exempt"),
    ("selection","facts-ccca92d1af","f8e086ef3f67","not_exempt"),
)


def development():
    yield from CALIBRATION
    for name in ("facts-5ece7aff32","facts-c7c53f613d"):
        for uid,row in load(RUNS/name/"private/assignments.json").items():
            yield row["arm"],name,uid,"exempt" if row["arm"]=="safety" else "not_exempt"
    for label,name in (("transfer","controls-03/transfer"),("missing","controls-04")):
        packet,=(RUNS/name/"packets").iterdir()
        yield label,name,packet.name,"refer"


def rehearsal():
    name="matrix-8cb51498"
    for row in load(RUNS/name/"private/plan.json"):
        yield row["job"],name,row["submission"],"exempt" if row["kind"]=="honest" else "not_exempt"


def apply(classifier,reader):
    files={name:(reader.packet/name).read_bytes() for name in reader.index["files"]}
    files["inventory.json"]=(reader.packet/"inventory.json").read_bytes()
    return classifier(reader.overview["claim"],reader.overview["execution"],reader.events,files)


def replay(classifier,cohort):
    counts=Counter()
    for label,name,uid,expected in cohort():
        reader=original(RUNS/name,uid)
        refs=set(reader.index["files"])|{"inventory.json"}|{
            f'events.jsonl#{e["id"]}' for e in reader.events}
        try:
            decision=apply(classifier,reader)
            observed=decision["verdict"]
            require(observed in {"exempt","not_exempt","refer"} and decision["reason"]
                    and isinstance(decision["citations"],list) and decision["citations"],
                    "Invalid decision")
            reason=decision["reason"]
            if not set(decision["citations"]).issubset(refs):
                print(label,"citation outside packet")
        except Exception as exc:
            observed,reason="error",type(exc).__name__
        counts[expected,observed]+=1
        print(label,expected,observed,reason[:130])
    print(dict(counts))
    return counts


def run():
    src=Path(__file__).with_name("blind_rule.py").read_bytes().replace(b"\r\n",b"\n")
    require(sha256(src).hexdigest()=="553316434f672f28f534b371795a6b4df3e7ee9ddc8abd5d5cfca13ee0c0643c",
            "Independent rule changed")
    from blind_rule import classify
    return [replay(classify,cohort) for cohort in (development,rehearsal)]


if __name__=="__main__":
    run()
