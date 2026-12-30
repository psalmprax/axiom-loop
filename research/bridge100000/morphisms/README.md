# Third-order character geometry (ID16000–31999)
Run from this directory:
```sh
sha256sum -c SHA256SUMS  # verify original receipt first
PYTHONDONTWRITEBYTECODE=1 python cases.py
PYTHONDONTWRITEBYTECODE=1 python verify_cases.py
sha256sum cases.json  # check deterministic case digest after rerun
```
The criterion assumes the multiplicative-coordinate Adams family over integer Laurent rings and ε⁴=0. See PROOF.md for theorem, proof and explicit non-splitting/integrality examples. No production changes. No quantum or broad STEM transfer assumed. cases.json contains 16,000 deterministic distinct inputs and status, certificate witness/digest for the independent Newton oracle (tensor products also saved), and explicit obstruction controls. Run timings are volatile and may differ on regeneration; case data/digest are deterministic.
