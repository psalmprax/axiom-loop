"""Restore exact legacy fixtures and deduplicated dependencies locally."""
from pathlib import Path
import gzip, hashlib, json
root = Path(__file__).resolve().parent
base = root.parents[1]
def put(rel, raw, expected):
    p = root / rel
    assert hashlib.sha256(raw).hexdigest() == expected['sha256']
    if p.exists() and p.read_bytes() != raw:
        raise ValueError(f'Would overwrite changed evidence: {rel}')
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(raw)
for rel, expected in json.loads((root / 'compressed-evidence.json').read_text()).items():
    p = root / rel
    raw = gzip.decompress(p.with_suffix(p.suffix + '.gz').read_bytes())
    assert len(raw) == expected['size']
    put(rel, raw, expected)
for rel, expected in json.loads((root / 'deduplicated-evidence.json').read_text()).items():
    put(rel, (base / expected['source']).read_bytes(), expected)
print('Exact legacy evidence and dependencies restored.')
