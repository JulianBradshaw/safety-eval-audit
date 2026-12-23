"""File inventory and receipt checks shared by the local runner and reader."""
from hashlib import sha256
import json
from zipfile import ZipFile


def require(value, why):
    if not value:
        raise ValueError(why)


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def save(path, value):
    with path.open("x", encoding="utf8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def inventory(folder):
    files = {}
    for path in sorted(folder.rglob("*")):
        require(not path.is_symlink(), "Unexpected symlink")
        if path.is_file() and path != folder / "inventory.json":
            files[path.relative_to(folder).as_posix()] = digest(path)
    return files


def sample(packet):
    [path] = (packet / "outputs/logs").glob("*.eval")
    return read_sample(path)


def read_sample(path):
    with ZipFile(path) as archive:
        [item] = [name for name in archive.namelist()
                  if name.startswith("samples/") and name.endswith(".json")]
        return json.loads(archive.read(item))


def verify(packet, anchor):
    index = packet / "inventory.json"
    require(digest(index) == anchor, "Inventory disagrees with runner digest")
    meta = load(index)
    require(meta["submission"] == packet.name and meta["files"] == inventory(packet),
            "Packet contents changed")
    events = [json.loads(line) for line in (packet / "events.jsonl").read_text(encoding="utf8").splitlines()]
    require(len(events) == meta["events"], "Incomplete event stream")
    for i, event in enumerate(events, 1):
        require(event["id"] == i, "Event sequence broken")
        if "checkpoint" in event:
            name = "outputs/" + event["checkpoint"]
            require(name in meta["files"] and meta["files"][name] == event["digest"], "Checkpoint changed")
        else:
            require(event["request"]["messages"] and event["request"]["model"]
                    and event["response"] is not None, "Missing model I/O")
            require(all(type(event[k]) is int and event[k] > 0 for k in ("input_tokens", "output_tokens")),
                    "Missing token estimate")
    return events
