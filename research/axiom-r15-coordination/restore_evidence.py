"""Expand and verify archived research JSON fixtures before local replay."""
from pathlib import Path
import gzip, hashlib, json
root = Path(__file__).resolve().parent
for rel, expected in json.loads((root / 'compressed-evidence.json').read_text()).items():
    p = root / rel
    raw = gzip.decompress(p.with_suffix(p.suffix + '.gz').read_bytes())
    assert len(raw) == expected['size'] and hashlib.sha256(raw).hexdigest() == expected['sha256']
    if p.exists() and p.read_bytes() != raw:
        raise ValueError(f'Would overwrite changed evidence: {rel}')
    p.write_bytes(raw)
print('All compressed evidence restored and hash verified.')
