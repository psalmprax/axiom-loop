# AXIOM-QOS R1: virtual quantum workload OS, 100K and 10M structured challengers

**An executable user-space quantum workload service on a conventional CPU.** The project supports actual 100,000-wire circuits and separate exact compact 10,000,000-wire families. It does NOT supply physical quantum hardware, a bare-metal OS, quantum advantage for arbitrary tasks, unlimited entanglement, or an efficient arbitrary 10M-qubit statevector simulator. Unsupported resources, gates or verification scopes are refused.

## Install (Linux / Kaggle / Windows Python)

Use Python 3.12 and platform-specific wheels. Linux CPU is the tested environment; Windows installation itself is untested. From the directory containing this package:

```bash
python -m venv .venv
# Linux/Kaggle:
source .venv/bin/activate
# Windows PowerShell alternative: .venv\Scripts\Activate.ps1
python -m pip install -r QOS-requirements.txt
python -m qos100k --help
python -m qos100k.run_tests
```

The compact native 10M phase-chain command also requires Linux/WSL or Kaggle, g++ (C++17) and OpenSSL development headers/libcrypto. It builds the bundled source automatically; no untrusted script or arbitrary command is accepted in a circuit descriptor. The 100K Python backends do not require g++ for ordinary execution.

## Quick start: run and inspect quantum jobs

```bash
python -m qos100k jobs --db qos-jobs.sqlite3 backends
python -m qos100k jobs --db qos-jobs.sqlite3 demo --qubits 100000 --shots 32
```

The demo is a limited basis-state smoke test, not the entanglement benchmark. To run a programmable Clifford job, save as `bell.json`:

```json
{"version":"qos.circuit.v1","qubits":2,"gates":[["H",0],["CX",0,1]],"measure":[0,1]}
```

```bash
python -m qos100k jobs --db qos-jobs.sqlite3 submit bell.json --backend stabilizer-stim-v1 --shots 8192 --batch-size 256 --seed 123
python -m qos100k jobs --db qos-jobs.sqlite3 run JOB_ID
python -m qos100k jobs --db qos-jobs.sqlite3 audit JOB_ID --replay
```

Replace JOB_ID by the returned job identifier. The main measurement scheduler provides persistent batches, cancellation, bounded admission, cooperative resume, stale-lease recovery, namespace lookup and receipt integrity. Host OS remains responsible for authentication/hard resource isolation. See oslayer/README.md.

## Exact observables (no fabricated shots)

The exact hypergraph backend is a *separate* observable job type, with immutable request hashes, bounded resources, persisted leases/results, cancellation at query boundaries, replay. Example:

```json
{"version":"qos.observable.v1","qubits":3,"gates":[["H",0],["H",1],["H",2],["CCZ",0,1,2]],"queries":[{"x":[0],"z":[]}]}
```

```bash
python -m qos100k observe --db qos-jobs.sqlite3 submit observable.json
python -m qos100k observe --db qos-jobs.sqlite3 run JOB_ID
python -m qos100k observe --db qos-jobs.sqlite3 receipt JOB_ID --replay
python -m qos100k hypergraph hypergraph-receipt.json
```

Pauli expectations are exact signed integer numerator / 2^exponent. No sampling count or shot error is attached to exact symbolic observable computation. Arbitrary interleaved Hadamards are rejected by this representation; use bounded-bond MPS where independently admitted.

## 10M compact quantum service

```bash
python -m qos100k stream --db qos-jobs.sqlite3 submit --qubits 10000000 --cubic-tiles 50000
python -m qos100k stream --db qos-jobs.sqlite3 run JOB_ID
python -m qos100k stream --db qos-jobs.sqlite3 receipt JOB_ID
```

This descriptor admits **only** the exact connected H preparation, CZ chain and bounded sequence of shared-control cubic tiles. It expands each gate to a canonical literal stream hash, runs 64 full-width dirty basis phase lanes, computes exact whole-state observables including a nonzero global 10M-wire witness, and verifies independent analytic identities. It is not a generic 10M gate-array API. The 100K general IR caps are preserved.

## Models of protected memory

```bash
python -m qos100k qec css --logical-blocks 100000 --p 1/1000 --levels 2 --runs 1
python -m qos100k qec surface --basis x --distance 7 --p 0.001 --shots 200000
python -m qos100k qec graph-bound --logical-blocks 10000000 --distance 15
```

These are explicitly different scopes: concatenated CSS perfect-recovery model with exact joint bound, and actual noisy circuit-level one-logical-qubit surface-memory sampling. Graphlike phenomenological X/Z memory proof includes independent data and readout faults, ideal gates/reset, uniform minimum-cardinality decoding, both-basis union. It does not certify arbitrary logical gates, magic state distillation, correlated noise, or full device execution.

## Actual verified benchmarks

| Workload | Virtual wires | Toffoli-like | Total logical gates | Evidence scope |
|---|---:|---:|---:|---|
| 889Q decoder R3 (prior, different task) | 889 | 334,685 | 63,533,127 | Complete specialized native DQI score |
| 100K exact GHZ Z | 100,000 | 0 | 100,000 | 8,192 actual full-wire shots |
| 100K compiler V2 primary | 100,000 | 10,786 | 482,736 | Exact fixed-function minimum in measurement-free reversible library, full dirty trajectories |
| 100K compiler V2 heldout | 100,000 | 12,142 | 543,704 | Same scoped proof on independent workload |
| 100K affine-cubic hypergraph | 100,000 | 33,333 | 199,999 | Full genuinely multipartite state; global Pauli means exact |
| 100K tensor state | 100,000 | 33,333 CCX + 33,333 T | 266,665 | Exact bounded bond4, 99,999 cuts entangled |
| 10M compact phase chain | 10,000,000 | 50,000 CCZ | 20,149,999 | Full gate stream hashes, 640M dirty wire bits, exact global means |
| 10M interned-tensor state | 10,000,000 | 3,333,333 CCX + 3,333,333 T | 29,999,998 | Exact structured repeated bond tensors; 10M measured, 3.33M nonuniform conditionals |
| 10M literal GHZ Z / X | 10,000,000 | 0 | 10,000,000 / 20,000,000 | Actual Stim literal full measurements, small native panel; larger exact support sampler separately |

Gate counts exclude measurement instructions, host compiler work and physical QEC overhead. Counts across **different** tasks do not demonstrate speed or universal superiority. The primary/heldout compiler comparisons do compare identical functions, and exact nonlinear minimum proof is limited to X/CX/SWAP/CCX measurement-free Boolean permutations. Root hypergraph compares the same full-state phase polynomial 66,666→33,333 at 100K and 100,000→50,000 at 10M. Exterior cubic contraction rank 3k proves these CCZ counts minimal within the affine-diagonal Z/CZ/CCZ/CX/X phase-polynomial model (not unrestricted Hadamard/measurement/circuit families). General quantum gate optimization remains open.

100K MPS max measured RSS approximately 138MB. The 10M repeated-template tensor challenge used 15 exact tensor templates and every physical site identity, all 9,999,999 contiguous cuts entangled, full 10M measurement transcript independently reproduced with 3,333,333 nonuniform conditionals, approximately 32MB peak RSS. This exact compression benefits from the declared repeated local pattern and is not an arbitrary MPS representation. Native exact compact 10M approximately 85MB on this structured phase circuit. Actual literal GHZ Z/X 10M uses about 1.1GB in paired 64-shot pilots, with an additional X-only 256-shot pilot (1.78GB); exact-support sampler streamed 20.48GB across 8,192 Z + 8,192 X complete shots without storing all outputs. Statistical target 0.04502013% per-basis simultaneous confidence upper, in **ideal GHZ** only. The literal pilot by itself is not a sub-0.05% statistical demonstration.

Protected memory separately: at p=0.1% independent data/readout fault model with ideal gates/reset, distance-11 graphlike surface memory gives rigorous combined X/Z 100,000 logical union ≤0.024462%, requiring 24.1M modeled physical positions; d13 ≤0.000883%. At 10M logical, d15 gives ≤0.031822%, requiring 4.49 billion modeled physical positions. These are mathematical bounds on the **declared memory model**, not simulation of billions of hardware qubits. Independently measured noisy circuit-level d7 single logical memory below 0.05%; not a whole-machine noisy-gate guarantee. Further circuit-level fault-tolerant logical gates and magic-state resource accounting necessary.

## Evidence and reproducibility

Each subdirectory contains independently scoped receipts/source. Compiler proof fixtures and original/strong/full optimized circuit artifacts are supplied in the companion benchmark archive when not included here; extract it at the same package root to reproduce full source comparisons. To regenerate benchmark circuits see compiler/README.md. All artifact hashes bind their exact contents. No original 889Q competition kit is redistributed. A complete arbitrary quantum OS and general superiority remain research goals.
