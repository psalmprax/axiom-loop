"""Resume the fixed R22 CNOT study in a private local checkpoint directory.

Use python resume.py DIRECTORY. Receipts detect accidental corruption.
They do not authenticate results supplied by another party.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

import cnot_rule_search as study


def digest(data):
    return hashlib.sha256(data).hexdigest()


def execute(root):
    root.mkdir(exist_ok=True, parents=True)
    key = digest(Path(study.__file__).read_bytes() + sys.version.encode())
    path = root / (key + ".json")
    if path.exists():
        record = json.loads(path.read_text())
        if record["source"] != key or digest(record["payload"].encode()) != record["digest"]:
            raise ValueError("checkpoint integrity failure")
        rows = json.loads(record["payload"])
        if [r["round"] for r in rows["history"]] != list(range(6)):
            raise ValueError("incomplete study")
        return "reused", rows
    result = study.run()
    payload = json.dumps(result, sort_keys=True, allow_nan=False)
    with tempfile.NamedTemporaryFile(mode="w", dir=root, delete=False) as handle:
        json.dump(dict(source=key, payload=payload, digest=digest(payload.encode())), handle)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(handle.name, path)
    return "computed", result


if __name__ == "__main__":
    print(json.dumps(execute(Path(sys.argv[1]))))
