import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent


def verify():
    manifest=json.loads((HERE/"manifest.json").read_text())
    for name,digest in manifest.items():
        p=HERE/name
        if not p.resolve().is_relative_to(HERE) or not p.is_file():
            raise ValueError("invalid evidence path")
        if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
            raise ValueError("source/evidence changed: "+name)
    print(f"{len(manifest)} source and evidence identities verified")


if __name__=="__main__":
    verify()
