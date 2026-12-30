# Arbitrary-order rank/morphism character validation
IDs160000–319999 only. Exact theorem and proof in PROOF.md; engine.py primary diagonal moments algorithm; oracle.py independent literal Newton arithmetic; cases.py deterministic streaming case generation; verify_cases.py separate serialized replay with no primary engine import. Tested ε⁵ through ε⁸, theorem arbitrary finite ε-depth in the specified target. No production changes.
Run from this directory:
```sh
sha256sum -c SHA256SUMS     # check original receipt first
PYTHONDONTWRITEBYTECODE=1 python cases.py
PYTHONDONTWRITEBYTECODE=1 python verify_cases.py
sha256sum cases.jsonl.gz  # deterministic compressed case digest; timings vary
```
Cases compressed with deterministic gzip mtime 0, JSONL including family, exact input, status, witness/forced coefficient, and independent results. Summary contains compressed and raw SHA256. Every counted input is distinct (no ID nonce), and all arithmetic is exact.
