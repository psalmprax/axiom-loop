# NEXUS-QOS VQC V3 — factorized phase-aware Clifford execution

2027-01-01. Extends V2 without replacing its lease, checkpoint or dashboard API.
This is a **classical simulator** of independent repeated Clifford preparations,
not a physical QPU, unrestricted 10-million-qubit statevector, or universal
quantum speedup.

## Execution

* Validate H, S, SDG, X, Y, Z, CX, CZ and SWAP. Unsupported gates fail closed.
* Discover conservative circuit-connected components with union-find, preserving
  original qubit ordering. A component containing cancellation can remain larger
  than the true state factorization.
* Compute exact signed Pauli stabilizers in the convention i^p X^x Z^z, and
  canonicalize their generator span; circuit words with identical stabilizer
  states deduplicate, including their phase correlations.
* Derive uniform affine measurement support for arbitrary local X/Y/Z bases;
  exact Pauli expectation is available independently of terminal sampling.
* Dispatch constant, identity, rank-one, small lookup, or chunked lookup kernels.
  For independent fresh copies, compact random tapes use one bit per rank-one
  copy or one 8/16/32/64-bit word per shot otherwise (masked to the support rank).
  All outputs materialize as uint64 words with unused high bits zero.
* Optional hardware-local calibration times four exact paths on separate training
  tapes and freezes the choice for later sampling. This is a bounded execution
  portfolio, not general RSI. The observed selection did not consistently
  improve held-out sampling; calibration adds one-time cost.
* Limit templates to 64 qubits and 65,536 gates, jobs to 10M aggregate logical
  slots and 65,536 entries. The repeated preparations are independent. There is
  no cross-copy entangling gate, general non-Clifford simulation, mid-circuit
  continuation, distributed backend or V3 dashboard integration. The bounded V1
  dense and V2 memory backends remain separate.

## Measured CPU results

Six independent workloads; each compiles 40-qubit templates and materializes
250,000 independent results (10,000,000 logical slots per workload). Eleven
interleaved timing repetitions, single CPU process; fixed seed, distinct
calibration and held-out RNG streams. Prepared reference is independent C
with compact tape and precomputed tables, not a naive statevector. Stim 1.16.0
uses its own RNG and bit-packed sampler; output is padded to the same 64-bit
word layout. Direct and chunk C baselines use full tapes. RNG-inclusive times
exclude compilation (reported separately), verification and one-time calibration.
All same-tape outputs were bit-identical; each measurement was fully materialized.

| Workload | Affine rank | Compact V3 ms | Stim ms | V3 / Stim speedup | V3 / best specialized classical speedup |
|--|--:|--:|--:|--:|--:|
| GHZ40 | 1 | 0.246 | 46.638 | 189.75x | 0.624x |
| Graph40, Z | 40 | 0.942 | 42.118 | 44.72x | 1.394x |
| Graph40, X | 40 | 0.945 | 44.866 | 47.46x | 1.142x |
| Rank-8 entanglement | 8 | 0.543 | 43.468 | 80.00x | 0.872x |
| Rank-24 entanglement | 24 | 1.116 | 53.056 | 47.53x | 1.062x |
| Eight GHZ5 groups | 8 | 0.469 | 40.046 | 85.43x | 1.037x |

Ratios above one are wins; below one are losses. Both the V3 and reference
kernels are classical; timing variations near parity are not a robust superiority
claim. The best comparator is the minimum measured C direct, C chunk, prepared
compact C and Stim time. These are warm throughput comparisons on specialized
repeated state workloads, not general algorithm comparisons. Cold V3 compilation
was 1.993–6.919 ms versus 0.039–0.064 ms Stim sampler setup (not including circuit
construction for Stim); calibration was 16.725–78.144 ms and not consistently
beneficial on holdout. Use structural dispatch by default. A single GHZ40
batch reduces random tape from 2,000,000 to 31,250 bytes (64x); every batch still
materializes 2,000,000 output bytes. A signed 40-generator canonical payload
can be serialized in 680 bytes using two 64-bit masks and one phase byte per
row; this excludes Python objects, component indices, lookup tables, circuit
and output/workspace buffers, so is not total RSS. See the raw receipt for
each payload, table size, timings and digests.

## Independent validation

* 57 V3 test cases: 32 seeded randomized Clifford circuits, Qiskit 2.6.3
  full outcome probabilities for two bases and Stim Pauli checks, including
  complex/Y phases, noncontiguous components, canonical equivalence,
  64-bit boundaries, compact sampling and malformed input.
* Native V1–V3 regression: 82 passed; fallback: 80 passed, 2 native-only skipped.
* Full-size receipt: 240 canonical stabilizer generators independently checked
  against Stim, 119 independent diagonal constraints verified by Stim and
  checked on materialized samples, and all full/compact same-tape results
  independently matched. For independently sampled Stim outcomes, check
  constraints and one-bit frequencies, not identical random shot sequences.
* Receipt replay recomputes full and compact deterministic SHA-256 digests
  plus independent phase/support checks in native and fallback paths.
* A zero discrepancy is not a physical error probability or evidence that
  general quantum advantage has been attained.

## Reproduce

From repository root, with Python 3.12, numpy==2.3.5, stim==1.16.0,
qiskit==2.6.3 and pytest:

```bash
export PYTHONPATH="$PWD"
gcc -O3 -std=c99 -Wall -Wextra -Werror -fPIC -shared axiom_loop/vqc/factor_native.c -o /tmp/vqc_factor_native.so
gcc -O3 -std=c99 -Wall -Wextra -Werror -fPIC -shared research/nexus-vqc/v3/reference.c -o /tmp/vqc_factor_reference.so
export VQC_FACTOR_NATIVE=/tmp/vqc_factor_native.so
python -m pytest -q research/nexus-vqc/v3/test_factorized.py
python research/nexus-vqc/v3/verify_evidence.py
python research/nexus-vqc/v3/benchmark.py --reference /tmp/vqc_factor_reference.so --output /tmp/vqc-v3-fresh.json
```

Local timing build used `-march=native`; CI uses portable -O3.
See [benchmark receipt](evidence/benchmark.json). Keep timings as observations,
not portable CI pass/fail criteria. No VMware image, GPU benchmark or hardware
QPU experiment was created in this increment.
