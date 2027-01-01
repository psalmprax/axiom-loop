# NEXUS-QOS VQC-10M V2 — adaptive exact computational efficiency
2027-01-01. Same 10M structured active slots as V1; no VM/desktop deployment work,
no GPU/physical QPU experiment, no expansion to 1B active states. This remains
a classical CPU implementation of restricted exact quantum-state models.

## Implementation

- Disjoint lease interval ownership replaces repeated per-slot generation/owner arrays
  for the adaptive backend. Handle generation, range/overlap, stale/foreign-handle and
  explicit discard checks remain. Single trusted writer; reserved/estimated resident
  representation budget is not full RSS. V1 paged backend remains available and is
  the default; choose --backend adaptive in the control center.
- Exact run compression for product Clifford states and disjoint aligned Bell pairs.
  Batch range compilation partitions a lease by actual run ends and operation
  boundaries, composes covering gate maps, merges equivalent intervals, and uses
  native bounded full readout. No approximation or generic entanglement claim.
- Fragmentation cap with dense fallback; complete stochastic product/Bell collapse
  uses packed one-bit outcomes, cached popcount and lazy two-label Clifford relabeling.
  Partial updates materialize if the packed encoding no longer suffices. Native
  validated byte-expansion lookup, label census, run expansion, and native/Python
  exact paths. Measurements consume real independent binary tapes, not reused
  one-shot outcomes across a cohort.
- Checkpoint stores the correct representation (runs, packed, dense), validated
  disjoint leases, generation, coverage, Bell alignment and packed census. Atomic
  file/fsync/SHA-256 and externally retained digest; no multiwriter/authentication.
- The GUI reads live accounted run/packed/array state via the shared backend API.
  No OS/VM, scheduler, QEC/hardware extensions or deployment implied.

## Experimental methodology

Three campaigns are preserved, including failed comparisons. PLAN.md is the initial
plan, CONFIRM_PLAN.md adds managed batch compilation and binary collapse after the
initial coordinate-compressed classical reference was faster, FINAL_PLAN.md follows
the measured packed decoder regression with native byte lookup and run expansion.
The final fresh range seeds are 543211 and 998631, independent measurement tape
seed 20270131. Every panel has 9 rotated trials, 10M slots per trial; all full
ordered state output bytes and counts checked against flat C baseline. Timing
includes composition, materialization/output copy and counts, plus packing during
measurement. Setup/tape generation is outside all timed arms. Native kernels and
the separately implemented classical coordinate compiler/packed reference are
explicit competitors, not disguised slow baselines. No training/search/VM cost
hidden in a quantum-advantage claim. Fresh final seed set after exploratory phases;
same global Clifford sequence, not a held-out global sequence.

Final receipt: evidence/efficiency-final.json. Single-thread CPU (OMP/BLAS=1);
9 visible cores. Flat native C has no runtime lease or checkpoint machinery.
Independent coordinate/packed classical references exploit the same structure;
the reported results do not outperform every optimized classical procedure.

| 10M-slot workload, median | V2 | Flat native C | V2 speedup vs C | V2 wins / 9 |
|---|---:|---:|---:|---:|
| Fused common 12-gate sequence + full readout | 0.553 ms | 4.474 ms | 8.09x | 8 |
| 64 heterogeneous range words, seed 543211 | 1.421 ms | 116.077 ms | 81.71x | 9 |
| 64 heterogeneous range words, seed 998631 | 1.795 ms | 100.749 ms | 56.13x | 9 |
| Product Z measurement + packed collapse + readout | 6.231 ms | 11.241 ms | 1.80x | 9 |
| 5M disjoint Bell measurements + packed collapse + readout | 9.896 ms | 11.484 ms | 1.16x | 7 |
| Measured random binary state, uniform gate sequence + readout | 2.295 ms | 4.335 ms | 1.89x | 8 |

All six exceed the declared >10% median speed threshold versus flat native C.
This is algorithmic compression/compilation, not physical operation speed, and
a uniform composed word is not 120M separately executed physical gates. All
1.71 billion output bytes across the final panels and arms are covered by
equality checks (including baseline results themselves, not distinct qubits).
No numerical output or count mismatch.

Stronger classical native interval reference: global 0.596 ms, ranges 1.340
and 1.604 ms. V2 global result is about 1.08x faster (below the acceptance
threshold), and ranges about 1.06x/1.12x slower respectively. The second range
also loses to the separately implemented Python/NumPy coordinate compiler.
Independent classical packed reference 0.986 ms vs V2 2.295 ms (V2 2.33x slower).
These losses are retained, and no blanket superiority to classical computation
is claimed. V2's contribution is managed compressed execution, not a new
complexity-class separation.

## Memory and persistence

- Six-cohort 10M state: 1,704 accounted representation bytes (6 runs plus lease,
  conservative descriptor accounting), vs 10,000,000 bytes for a flat byte-state
  array. This is roughly 5,869x less accounted representation, not whole-process
  memory or generic entangled-state compression.
- High-entropy collapsed state: 1,250,000 packed state bytes, 1,250,880 accounted
  representation bytes; a precisely 8x reduction in state payload vs a byte label.
- Final peak process RSS 119,861,248 bytes (~120 MB), including reference outputs,
  tapes, and temporaries. Not directly comparable to V1 peak RSS with its 320MB
  dense product reference.
- Six-cohort checkpoint with lease metadata: 566 bytes, raw flat NPZ
  10,000,536 bytes, compressed flat NPZ 10,151 bytes (17.94x smaller versus
  compressed). Five trials include fsync and SHA-256, restore + full readout;
  latency medians 0.824ms save and 1.253ms restore+readout vs raw 27.631ms/25.383ms
  and compressed 38.800ms/34.234ms. This is a highly structured state and filesystem
  timing varies. Packed/dense checkpoints preserve their actual payloads.

## Reproduction

From AXIOM-LOOP root with pinned GTC/APEDP companions:
```sh
export PYTHONPATH="$PWD:$PWD/../axiom-gtc/src:$PWD/../science"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
gcc -O3 -std=c99 -Wall -Wextra -Werror -fPIC -shared axiom_loop/vqc/native.c -o /tmp/vqc_native_v2.so
gcc -O3 -std=c99 -Wall -Wextra -Werror -fPIC -shared research/nexus-vqc/v2/reference.c -o /tmp/vqc_reference.so
export VQC_NATIVE=/tmp/vqc_native_v2.so VQC_REFERENCE=/tmp/vqc_reference.so
python -m pytest -q research/nexus-vqc/v2/test_adaptive.py research/nexus-vqc/v1/test_vqc.py
python research/nexus-vqc/v2/verify_evidence.py
python research/nexus-vqc/v2/benchmark.py
python -m axiom_loop.vqc.dashboard --backend adaptive --port 8750
```
Run benchmark in a work copy (it replaces the final receipt). Initial and intermediate
receipts were captured before current optimized kernel; current benchmark reproduces
final confirmation only. Checksum replay of aggregate summaries is not independent
resimulation; benchmark itself checks all output arrays, unit tests independently
compare randomized ranges against V1 and existing APEDP/GTC certificate tests.
Native + V1/R13/R14 regression: 54 passed; Python fallback: 23 passed, 2 native-only
skipped. No OS image, physical QPU, or 1B active state simulation was attempted.
