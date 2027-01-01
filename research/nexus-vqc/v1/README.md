# NEXUS-QOS VQC-10M V1 — measured runtime milestone
2027-01-01. See [10M architectural proposal](../../../docs/NEXUS_QOS_VQC_10M.md) and [1B scale design](../../../docs/NEXUS_QOS_VQC_1B.md).

The runtime actually allocates 10,000,000 virtual qubit slots and executes supported exact structured states. It is not a generic 10M-qubit statevector, a physical QPU, an approved physical error bound or a complete bootable OS. V1 has a local browser control center; native OS desktop provisioner and real import/boot/OVA test are separate gates.

## Implemented

- Sparse 65,536-slot resident pages; generation-tagged handles, ownership, range/overlap checks, atomic prevalidation, strict 256 MiB resident-array default budget, explicit discard, stale generation rejection. A single trusted writer (server serializes access). Capacity up to 1B; 1B far address tested with one allocation only.
- Each product slot represents one of six stabilizer eigenstates exactly modulo global phase. H/X/Z/S/SDG operations, measurement-free sequence fusion, destructive Z measurement. Refuse product operations on Bell components, no approximating unknown/unsupported gates.
- Disjoint aligned Bell pair preparation from |00>, endpoint Pauli X/Z, exact XX/ZZ correlations, joint Z measurement and collapse. No arbitrary cross-pair entanglement, no physical measurements. Actual full 10M-slot Bell workload contains five million independent two-qubit entangled components.
- Independent 8-qubit/128-gate isolated exact GTC Clifford+T job checked against APEDP polynomial-ring basis probabilities. Separate from allocator state; does not provide generic gates on 10M live slots.
- Local SHA-256-bound atomic checkpoint, full restore and lease census, explicit resident caps and archive schema validation. Caller must retain last trusted digest separately; SHA-256 isn't writer authentication. No multiwriter/distributed recovery yet.
- Local HTTP dashboard with actual runtime state, gate controls, Bell measurements, last-address paging and isolated exact circuit lab; loopback-only, mutating token and origin checks. Read API accessible to local processes; not a multiuser security boundary. Native C optional, Python NumPy fallback.
- Guest setup script for an existing Ubuntu guest and desktop launcher (not an unattended Ubuntu installer or VM export). No actual hypervisor, GPU or remote QPU was available. Browser binary was missing locally; HTTP endpoint tests and JS syntax checks passed, but graphical browser render interaction is pending hosted validation.

## Measured CPU experiments

Actual single-thread CPU runs (NumPy 2.3.5, Python 3.12.16; 9 visible CPU cores, threads pinned to 1). JSON receipts record raw trials and scope. No 10M simulated states were inferred from address-space size.

| Metric | Native CPU receipt |
|---|---:|
| Unique active allocation handles checked | 10,000,000 |
| Resident state bytes | 10,000,000 |
| Resident generation + owner bytes | 80,000,000 |
| Product-state logical gate applications (three trials, 12 gates each) | 360,000,000 |
| Every product state's Bloch vector compared | 10,000,000 |
| Flat reference state disagreements | 0 |
| Maximum absolute Bloch discrepancy | 4.44e-16 |
| Destructive product Z measurement outcomes | 10,000,000 |
| Disjoint Bell pairs prepared and joint-measured | 5,000,000 |
| Bell measurement parity violations/independent readback disagreements | 0 |
| Independently exact two-qubit circuits (basis + interference) | 8 |
| Checkpoint all arrays restored and compared | 10,000,000 |
| Checkpoint size | 90,116,565 bytes |
| Peak full process RSS, incl. 320MB dense comparison | ~469 MB |

## Equal-work timing and limitations

Measured three trials of 12 gates over all 10M product slots, then five trials of a fused 12-gate map over all 10M slots:

| Mode (seconds per trial, median) | Managed VQC | Dense product-state NumPy | Flat NumPy LUT | Flat native LUT |
|---|---:|---:|---:|---:|
| Sequential, native VQC | 0.361470 | 1.166355 | 0.364033 | not timed |
| Fused, native VQC | 0.026324 | 0.116794 | 0.023472 | 0.008146 |

The managed fused path is 4.44x faster than the equally fused dense product reference, but 1.12x slower than the flat NumPy LUT and 3.23x slower than the flat native LUT. Both flat references lack ownership/leases, paged allocation, runtime API and checkpoints. We do not claim superiority to best classical kernels. Fusion means one pass implementing a composition, **not** 120M physical gates executed one by one. Sequential and fused experiments are distinct timed campaigns; do not compare times across them as if same trial or sum overlapping logical operations. CPU load varies; repeat and report distributions. The numeric dense product baseline is not a generic statevector. Gate speed refers to the same declared structured workload, not GPU/physical device/algorithmic quantum advantage.

Bell preparation: ~0.024s; joint Z measurement ~0.056s. Pair states are exactly symbolic per component, and each correlated output was read back separately; exact circuit checks independently verified all four Bell labels with interference, not a dense 2^10M proof. 10M Z product shots and 5M pair measurements are modeled measurements with fixed RNG seeds; they do not prove a physical error rate or the prior d51 memory upper bound.

## Reproduce

From the AXIOM-LOOP root with tested AXIOM-GTC and APEDP commits adjacent (see repository pins):
```sh
export PYTHONPATH="$PWD:$PWD/../axiom-gtc/src:$PWD/../science"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
gcc -O3 -std=c99 -fPIC -shared axiom_loop/vqc/native.c -o /tmp/vqc_native.so
export VQC_NATIVE=/tmp/vqc_native.so
python -m pytest -q research/nexus-vqc/v1/test_vqc.py
python research/nexus-vqc/v1/benchmark.py --output /tmp/10m-native-cpu.json
python research/nexus-vqc/v1/fused_bench.py
python research/nexus-vqc/v1/verify_evidence.py
python -m axiom_loop.vqc.dashboard --port 8750
```
Open http://127.0.0.1:8750 in a local browser. On an existing Ubuntu guest, use setup-ubuntu-guest.sh with the adjacent pinned source directories, optionally --install-desktop. Benchmark scripts run real CPU workloads; fused_bench.py writes a new receipt in its evidence directory, so run on a working copy to preserve frozen evidence. Run unset VQC_NATIVE for NumPy-only regression. The GUI Chromium smoke script requires Playwright and a browser; no browser rendering claim until that succeeds.

### Release boundaries

Local regression: **42 passed** (13 VQC tests + 29 prior R13/R14 checks). Python-only fallback: **12 passed, 1 native-only skipped**. All four saved benchmark receipts passed aggregate independent sanity replay. See evidence/verification.txt.


VQC-02/03/04/08 local bounded milestones and VQC-10 structured benchmarks completed. VQC-07 dashboard/API implementation but actual graphical browser/VM test incomplete locally. VQC-01/11 full VM build/export/import, VQC-06 distributed execution, VQC-09 GPU/physical QPU, and VQC-05/12 integrated live QEC/autonomous scheduler experiments remain separate research gates; R14 evidence is not automatically transferred to this memory model. No master/competition changes; documentation and bounded runtime in AXIOM-LOOP.
