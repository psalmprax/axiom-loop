# AXIOM-QOS R2: content-addressed runtime and exact compact transfer

R2 applies the preceding ExactGauge memory/provenance, DCE/liveness,
proof-bound admission, and Heisenberg observable work to actual R1 software.
It is an optional user-space runtime, not a physical quantum OS, hardware
scheduler, new QEC code, general statevector simulator, or unrestricted 10M
non-Clifford execution. R1 is unchanged.

## 100,000-wire measurement service

The R1 SQLite service stored an entire canonical request, including the full
circuit, inside every job. Status, audit, claim, execution and compact receipt
paths repeatedly reserialized or reparsed large gate arrays. R2 stores exactly
one canonical circuit blob per **namespace and SHA-256**, with small per-job
manifests. Different namespaces do not share circuit objects or expose their
existence through a shared deduplication index. New objects and job manifests
commit in the same transaction, including quota enforcement. The R2 database
schema is version 2 and refuses R1 databases; no implicit migration or data
deletion is performed. Database-file access still depends on host permissions.

The logical request ABI is unchanged. For keys in sorted canonical JSON order,
stream each manifest field normally and inject the exact stored circuit bytes
at the circuit field. Thus:

`SHA256(R1 canonical request bytes) = SHA256(R2 streamed reconstruction)`.

The original request hash, batch seed, backend identity, batch boundaries,
result/verification bytes and audit event semantics are retained. R2 checks the
actual blob bytes on every request access and again before batch commit (the
latter extra check detects in-flight storage corruption). The implementation
uses SQLite incremental blob reads, independently hashes both the circuit and
the reconstructed request, validates exact metadata, and does not trust a
cached digest. Width is checked directly against the canonical suffix before
resource lease admission; decoded shape is checked again on execution.

One execution invocation parses the circuit once, reusing that immutable
typed descriptor only after each new batch rehash. No whole-model/output
posterior cache or global large-IR cache is retained across jobs. Each backend
receives a fresh descriptor and each backend verifier still executes according
to its original scope. Exact structural comparison (including type checks,
not Python boolean/int equality alone) detects descriptor mutation without
re-encoding every list. The original verified result payload and audit are
not bypassed; raw local DB tamper and mutation controls are exercised.
R2's counters are observational software work counts, not quantum gate counts.

### Actual matched results

Three identical submissions in each namespace; two GHZ jobs executed (four
actual batches) and one compiler V2 job executed (two actual batches).
Remaining jobs are cancelled before execution; they are storage tests, not
fabricated samples. The genuine pinned backend is used in each arm, with the
same circuit, seed, shots, verification policy, batch boundaries and
navigation/read workload. Every compared request SHA, batch seed, measurement
digest and full result+verification digest is identical across R1/R2.

| Metric | GHZ R1 | GHZ R2 | Compiler V2 R1 | Compiler V2 R2 |
|---|---:|---:|---:|---:|
| Logical stored payload, bytes | 7,406,630 | 2,473,139 | 30,300,794 | 10,101,651 |
| SQLite file after checkpoint, bytes | 9,932,800 | 2,531,328 | 40,476,672 | 10,158,080 |
| Canonical serialization bytes emitted | 130,770,237 | 17,345,046 | 525,191,446 | 171,734,124 |
| Parsed gate rows (aggregate calls) | 900,000 | 700,000 | 9,590,652 | 9,057,838 |
| Peak process RSS, bytes | 158,695,424 | 130,125,824 | 625,356,800 | 502,984,704 |
| Process CPU, s | 37.057 | 34.309 | 31.410 | 25.410 |
| Wall, s | 37.139 | 34.386 | 31.466 | 25.470 |

Logical payload savings approximately 66.6%; SQLite files 74.5–74.9% smaller
in this repeated-object experiment; CPU decreased 7.4% and 19.1% respectively.
Storage depends on duplicate-request frequency and SQLite page allocation;
unique requests do not receive this deduplication benefit. Serialization
counters instrument the actual shared canonical functions and distinguish
bytes emitted from hashing bytes. R2 separately records every blob byte
hashed; streaming validation is never omitted. Fresh worker processes and
reversed arm order across fixtures provide local wall/CPU/RSS evidence, not
a universal speed guarantee. No backend quantum nonlinear gate count changes
from this storage optimization.

## Exact 10M compact phase-chain query path

For the supported `qos.stream.phasechain.v1` circuit, the state is uniform
amplitude over all bits with real phase

`f(b)=sum adjacent b_i b_(i+1) + sum first k tiles a b (c+d) (mod 2)`.

With `n=3m+1`, a tile has four bits `(a,b,c,d)` and shares endpoint d with
the next tile. For Pauli masks x,z, its expectation is proportional to the
signed sum of `(-1)^(f(v)+f(v+x)+z·v)`. A 2×2 integer transfer matrix
sums the two internal bits in each tile, conditioned on the endpoints.
The nine original fixed observables have masks periodic by tile, with
exceptions only at first tile, cubic-boundary tile(s), and last tile. Hence
the exact block matrix is constant on runs with breakpoints

`{0,1,k,k+1,m-1,m}` clipped to the valid tile range.

Compute each run's repeated matrix action by exponentiation by squaring,
factoring powers of 2 exactly to keep coefficients small. Retain the exact
phase overlap and final boundary sign; no floating-point approximation or
state truncation. An explicit integer coefficient cap refuses unsupported
growth rather than approximating. This independently reconstructs all nine
R1 observables; it does not depend on the native per-tile transfer routine.

Actual fresh 10M native run (k=50,000) verified all original native counters,
literal gate stream hashes and signed dirty-lane evidence. All nine exact
dyadic means from the new independent route matched, including global
expectation +1/2^50,000 and tail stabilizer +1. It also matched 135 dense
small-circuit exact observables and 216 additional native medium-circuit
observables on a fixed random panel. Original nine-query full literal transfer
iterations: 29,999,997. New route: **558 exact matrix/vector products** in
45 constant-pattern runs (different computational units, not a claim of
29M literal quantum gates eliminated). Actual original native observable
portion 0.781259 s; median independent Python analytical route with cold
local matrix cache 1.511 ms across 20 runs. That is a scoped analytical
observable calculation improvement, not a 517× acceleration of gate expansion,
signed dirty-basis replay, complete QEC, or hardware simulation. Full fresh
native service including build was 3.256 s.

### Proof-bound compact receipt reuse

The compact request is already tiny; no large storage savings are attributed
to it. A reuse request is **explicit** and requires an origin job ID plus the
externally retained native result SHA-256. It must match the namespace,
canonical request, completed origin, current source and binary identities,
literal native receipt hash, and original analytical checks. Additionally the
new exact run-length route re-verifies **all nine** observables at each reuse.
An immutable reuse-event digest commits the original receipt and current
analytical verification. Audit can require an external event anchor.

Five actual reuse requests passed; median 1.988 ms with cold local matrix
cache. They reuse the original native proof, perform fresh independent
calculation, and claim **zero new native basis lanes**. They never masquerade
as new physical or native validation and cannot promote an altered request,
source, binary or receipt. Namespace mismatch, wrong anchor, corrupt event,
forged observable even with recomputed digest, and modified binary are
fail-closed controls. No trusted external anchor means no cache hit; a caller
must explicitly request fresh native execution. This is not a cache of
noisy quantum results or new statistical error observations.

## Use and reproduce

R2 needs Python 3.11+ (incremental SQLite blob API). Use the existing
`qos100k` R1 package and pinned backend dependencies. In this isolated
research directory set `PYTHONPATH` to the repository root and this directory,
or integrate these modules into `qos100k/oslayer` and invoke the package
module. Native compact proof generation uses the original Linux/WSL/Kaggle
g++/OpenSSL service; the analytical-only compact route is Python-only.
Windows environment itself has not been tested.

```sh
python cli_r2.py --db qos-r2.sqlite3 backends
python cli_r2.py --db qos-r2.sqlite3 submit circuit.json --backend stabilizer-stim-v1 --shots 32 --batch-size 16 --seed 91
python cli_r2.py --db qos-r2.sqlite3 run JOB_ID --max-batches 1
python cli_r2.py --db qos-r2.sqlite3 run JOB_ID
python cli_r2.py --db qos-r2.sqlite3 receipt JOB_ID
python cli_r2.py --db qos-r2.sqlite3 audit JOB_ID --replay --expected-event-head SHA
python cli_r2.py --db qos-r2.sqlite3 storage

python cli_r2.py compact-mean --qubits 10000000 --cubic-tiles 50000
python cli_r2.py --db compact.sqlite3 --build-dir native-build compact-native --qubits 10000000 --cubic-tiles 50000
python cli_r2.py --db compact.sqlite3 --build-dir native-build compact-reuse --qubits 10000000 --cubic-tiles 50000 --origin JOB --expected-result-sha SHA
python cli_r2.py --db compact.sqlite3 --build-dir native-build compact-audit --qubits 10000000 --cubic-tiles 50000 --event-id ID --expected-event-sha SHA
```

The compact analytical command does not create a native job or claim samples.
Use `receipt --full` for the large circuit payload. R2 databases and compact
reuse logs are local service artifacts; host authentication, process/RSS limits
and filesystem security are still outside this Python service.

To reproduce the actual results (with pinned compiler V2 artifact available):

```sh
python -m unittest -v test_runtime_r2 test_compact
python benchmark_runtime.py --root /path/to/qos100k --out results
python benchmark_compact.py --out results
```

34 tests passed: 12 original R1 tests, 12 run again against R2, six new R2
integrity/dedup/seed controls and four compact tests (including dense, native
medium-panel, adversarial reuse). Independent CLI multiprocess submit/yield/
resume/audit and 10M analytical command also passed. All reported work is
software execution only, not a new physical QEC or competition-score claim.
