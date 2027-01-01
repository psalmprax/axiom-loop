# AXIOM-QOS local quantum workload service

This is an executable **user-space virtual quantum job service**, not a physical
quantum OS, bare-metal kernel, arbitrary-state 100,000-qubit simulator, GPU
driver, hardware fault-tolerance demonstration, or competition decoder. It
runs on a conventional Python host. The host OS remains responsible for
authentication, process/file isolation, physical RAM, CPU quotas and security.

## Install / run

From the repository parent containing the `qos100k` package:

```sh
python -m pip install stim==1.16.0 numpy==2.3.5
python -m qos100k.oslayer --db qos-jobs.sqlite3 backends
python -m qos100k.oslayer --db qos-jobs.sqlite3 demo --qubits 100000 --shots 32
python -m unittest -v qos100k.oslayer.test_runtime
```

The standard-library basis backend works without Stim or NumPy. The optional
Clifford backend requires the pinned Stim version and a compatible NumPy
installation; an unavailable dependency is not silently replaced by another
simulation algorithm. The exact bounded-bond MPS backend is loaded separately.
The full project QEC benchmark may also require PyMatching; the measurement
job service does not depend on PyMatching. Python 3.10+ and SQLite are needed;
host-specific GPU support has not been admitted. Linux/Kaggle and Windows
should use their own platform wheels. This implementation was exercised on the
available Linux CPU; Windows installation itself has not been tested.

The demo exercises deterministic reversible basis operations on actual
100,000-wire registers, not 100,000-qubit superposition. For a genuine
entangled Clifford job, save this descriptor as `bell.json`:

```json
{"version":"qos.circuit.v1","qubits":2,"gates":[["H",0],["CX",0,1]],"measure":[0,1]}
```

```sh
python -m qos100k.oslayer --db qos-jobs.sqlite3 submit bell.json --backend stabilizer-stim-v1 --shots 8192 --batch-size 256 --seed 123
python -m qos100k.oslayer --db qos-jobs.sqlite3 run JOB_ID
python -m qos100k.oslayer --db qos-jobs.sqlite3 receipt JOB_ID
python -m qos100k.oslayer --db qos-jobs.sqlite3 audit JOB_ID --replay
```

Use the job ID returned from submission. `run --max-batches 1` yields to
QUEUED after a single durable batch; later invocations resume at the next
committed sample offset. Use `cancel JOB_ID` in another process to request
cancellation. `recover-stale JOB_ID` explicitly revokes an expired worker
lease; it never kills a host process. `--namespace` scopes access to job IDs,
but does not authenticate callers with direct filesystem access.

## Supported capability boundaries

- `basis-exact-v1`: X/CX/CCX/Z/CZ/CCZ/SWAP/M on computational basis states,
  with signed phase tracked and separate set-state verifier. It refuses H/T
  and all other coherent superposition operations.
- `stabilizer-stim-v1`: exact ideal Clifford circuit measurement, including
  admitted structured 100k charts; rejects non-Cliffords. The verifier
  performs deterministic replay, explicitly **not independent correctness**.
  Independent mathematical parity/structure benchmarks are in the stabilizer
  research track. General huge reference tableaux are refused by memory caps.
- `exact-mps`: exact bounded-bond Clifford+T/CCX/CCZ tensor execution, with
  prospective rank/memory refusal rather than truncation. Default registry
  uses max bond 4. Small dense and large uniform-amplitude terminal Z
  verification are separately scoped. Larger circuits lacking independent
  verification are refused by default (explicit `--allow-unverified` permits
  experimental calculation only, not verified promotion).
- `qos100k.hypergraph.observables`: separate persistent observable-only service
  for exact affine-cubic hypergraph Pauli expectations. These are signed dyadic
  expectation values, **not measurement samples or shot-error records**. See
  that module and its independent transfer-oracle benchmark for its separate
  ABI and usage. It is not shoehorned into the measurement job descriptor.

The immutable measurement IR accepts literal gate rows and ordered terminal
measurement wires. A backend additionally validates its supported operations.
No arbitrary Python, file paths, shell commands, custom executable bytecode,
classical control-flow, postselection, user-installed plugins or hardware
control are admitted from a job descriptor.

## Durability, scheduling and admission

The SQLite WAL database has immutable canonical request bytes and SHA-256
commitments (including backend source/dependency identity, resources, seed,
batch size, verification policy). A trusted local registry is constructed in
code. Each job moves through QUEUED, RUNNING, SUCCEEDED, FAILED or CANCELLED.
Each batch's result, verification receipt and event record commit atomically.
A per-worker lease disallows competing workers; stale revocation invalidates
the old worker's token. Cancellation is observed before execution and after
a batch returns; uncommitted in-flight results are discarded. No arbitrary
mid-gate cancellation or host-process termination is promised. Errors before
commit cannot create partial batches. Independent output verification status is
stored separately from deterministic replay.

The deterministic batch seed is SHA-256-derived from a versioned domain
separator, explicit master seed, immutable request hash and batch start/count.
It is independent of process restart, worker and job ID. Changing batch size,
backend version, machine-dependent backend identity or request content creates
a different request. Some backends report timing/RSS in their result; such
telemetry and event timestamps can vary, even when the underlying measurement
digest is reproducible. Receipt replay checks the stated backend verification
scope, not a fictional physical quantum device.

Per-job width/gate/shot/batch/payload caps, active namespace quotas, global
running slots and aggregate estimated backend memory admission are persisted
as one database quota policy. The default admits 100,000 wires, at most
2,000,000 gate rows, max 100,000 shots and 4,096 shots per batch; actual backend
limits may be lower. The compiler integration study deliberately opens a
separate scientific database with an explicit 3,000,000 row cap and larger
logical resource reservation to compare full baseline circuits. The payload
quota counts committed request+result+verification bytes, not SQLite/WAL,
event metadata or interpreter peak memory. Logical work and backend memory
estimates are not physical RSS or host hard caps.

Event-chain and batch digests, immutable request hash, seed replay, transition
reconstruction and optional backend verifier replay support integrity auditing.
The event head can be anchored externally via `audit --expected-event-head
HASH`. An unanchored hash chain is not a defense against a malicious host
database writer capable of recomputing every hash; protect the database with
host permissions. No user namespace is an OS sandbox, and trusted local
backend code must be reviewed independently.

## Tests and actual integration studies

`test_runtime.py` includes immutable descriptors, 100k basis runtime, persisted
reopen/resume, deterministic batching, namespace isolation, malformed gates,
verification failure, descriptor mutation, cancellation, stale leases,
competing resource claims, quotas, backend identity mismatch and event/request/
result tampering. All focused tests pass.

To reproduce the separate full-width compiler and stabilizer integration with
the source-pinned compiler artifacts available:

```sh
python -m qos100k.oslayer.benchmark_integration --out qos100k/oslayer/results
python -m qos100k.oslayer.benchmark_tensor --out qos100k/oslayer/results
```

The benchmark persists actual jobs in an isolated temporary database, preserves
compact status/receipt/audit evidence, and compares source/strong/optimized
full-width terminal output digests on one fixed nontrivial dirty input. The
compiler's external symbolic/literal proof addresses all dirty inputs; the
OS basis replay does not claim arbitrary superposition sampling or statistical
QEC. The stabilizer GHZ and tensor integration have independent benchmark
scopes documented in those tracks. No comparison across different workload
families is a competition-score improvement.

Actual integration results (recorded in `results/`): persistent connected
100k GHZ job, 32 terminal sparse-readout shots in two batches, with SQLite
reopen/resume and deterministic backend receipt replay; a separate persistent
100k exact MPS job with all 100k terminal readout bits checked by independent
uniform-amplitude transcript, plus small nonuniform interference cases checked
by the dense oracle. The full compiler source, strong, and optimized primary
circuits preserve the identical 100k-bit dirty-state terminal digest; their
static Toffoli-like counts are 1,268,458 / 42,184 / 10,786. These are matched
within this compiler workload, not comparisons with the independent 889/900Q
competition decoder or QEC logical error benchmark. All jobs use explicit
capability scopes and verification receipts.

Use `receipt JOB_ID --compact` to omit the potentially large circuit payload
while retaining request/circuit identities and per-batch results. The exact
circuit remains available in the durable job database and full receipt.
