# R4 independent admission and parallel merge audit

Run from the common source root:
```
OPENBLAS_NUM_THREADS=1 python qos-r4/audit/proof_audit.py
OPENBLAS_NUM_THREADS=1 python qos-r4/audit/parallel_audit.py
OPENBLAS_NUM_THREADS=1 python qos-r4/audit/anchor_audit.py
python qos-r4/audit/offset_audit.py
```

The independent small oracle constructs complete gate matrices, Choi states
with a maximally entangled reference, and mixed states on system+reference.
It is independent of the sparse Boolean ANF and partition engines. 24
positive and102 negative circuits include overlapping controls, H and phase
barriers, dropped signed phase, global phase (exact unitary contract, not
merely channels), and changed ordered terminal measurements. 55,104 complex
matrix amplitudes, 45,846,528 Choi entries and220,416 mixed-reference entries
are evaluated. All accepted positives and rejected negatives agree. The
literal-equal and same-run normalized relabeling cases are sound because
components are tensor-disjoint within unchanged opaque barrier segments.

The external digest is a trust input rather than a self-certifying proof.
Untrusted cache without digest is ignored and recomputed. Forged/rehashed
cache with the real retained digest is refused. Deliberately providing the
attacker's freshly computed forged digest DOES admit the false equivalence
in direct cache API (negative demonstration **outside** the documented
contract). Therefore an authenticated retained anchor is mandatory; the
digest of arbitrary untrusted disk contents must never be treated as
external trust. Cold checkpoint full replay cannot authenticate an entirely
replaced source identity without an externally known source digest.
The small actual R3 DB warm/cold test refuses all seven anchor corruption
cases: wrong digest, rehash mutation, changed candidate, unsealed WAL,
and modified DB bytes. This is not a distributed/hostile-filesystem
security proof.

Parallel merge audit independently executed129 small merges and checked
all resulting unitary/channel semantics. Ten malicious ownership/phase
worker inputs rejected. Two metadata vulnerabilities (Python bool/int
alias in supplied plan and arbitrary reporting policy label) detected and
corrected by the module owner; rerun rejects both with no semantic regression.
The tiny multiprocess control yielded only one actual process (honest receipt);
large process utilization is a separate benchmark.

Actual fresh100K original→frozen R2/R3 incumbents: exact incremental proof
1171 and1159 regions, fresh12.8M dirty bits, all outputs match. Independent
C++ offset executor additionally replayed44,379,900 actual operations on
100 distinct offset instances (10M positions;640M dirty bit checks) against
the original fixed arithmetic oracle, zero discrepancies. Both incumbent
hashes are explicitly recorded. This result applies to R4's candidate only
if the final candidate bytes/hashes match. It is not a new improvement,
unrestricted quantum state simulation or universal circuit minimum.

The tests use the shared dependency paths in the source/combined archive.
All exact proof/anchor and merge module hashes are recorded in receipts.
