"""Verify immutable R9 binary/source/evidence digest list."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent

def verify():
    manifest=json.loads((HERE/"manifest.json").read_text())
    for name,value in manifest.items():
        p=HERE/name
        if not p.resolve().is_relative_to(HERE) or not p.is_file():
            raise ValueError("invalid path")
        with p.open("rb") as f:actual=hashlib.file_digest(f,"sha256").hexdigest()
        if actual!=value:raise ValueError("identity mismatch: "+name)
    print(f"{len(manifest)} source, binary and evidence identities verified")

if __name__=="__main__":verify()
