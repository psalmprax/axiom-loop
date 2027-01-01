# NEXUS-QOS VQC V4 — exact hybrid sparse-tensor execution

2027-01-01. Increment on the verified V3 commit a115b87. Existing V1/V2
memory, V3 execution and competition artifacts remain unchanged. V4 is a
**classical simulator**, not a physical quantum computer or a universal
quantum-advantage result.

## Six workstreams

| Workstream | Result | Remaining boundary |
|---|---|---|
| Non-Clifford representation discovery | Exact signed sparse-tensor Clifford-frame readout, local measurement basis discovery, selective factor fusion, XOR probability-symmetry quotient | Unsupported large nonlocal readout fails closed; arbitrary-angle gates not admitted |
| Joint tensor/stabilizer runtime | Exact portfolio uses V3 affine plans and GTC exact sparse tensor factors; explicit numerical MPS observable cross-check | MPS is not a generally certified sampling fallback |
| QDC and QEC integration | Certified QDC circuit executed and checked for all legal basis inputs and superposition; V4 encoded-memory trials connected to existing GTC/APEDP decoder; actual R14 binary projected decoder replay | Not whole DQI or full 24-detector R14 decoder redesign |
| Equal-budget improvement | New prefix dispatch improves verified throughput; four separate learned timing-policy trials retained | Learned policy failed strict admission; general RSI unproven |
| GPU | Native CUDA kernels and real-device-vs-CPU comparison harness | No CUDA device/CuPy locally; no GPU timing or successful device execution claim |
| 1B scale | One billion logical slots actually streamed, materialized and checked | 25M independent 40-qubit preparations, not one billion simultaneously entangled or resident qubits |

## Mathematical execution

1. Validate H/S/SDG/X/Y/Z/T/TDG/CX/CZ/SWAP/CCX/CCZ and local X/Y/Z terminal basis.
2. Discover conservative circuit-connected components. Route all-Clifford
   components to V3's affine sampler. For non-Clifford components use the
   pinned AXIOM-GTC exact factored frame with cyclotomic integer amplitudes.
3. Restrict inverse-frame measurement Paulis to disjoint tensor factors.
   When the restrictions locally commute, find their independent binary
   symplectic basis; use exact Pauli expectation plus a Walsh transform to
   obtain exact joint local masses and restore the physical readout via XOR.
4. If local restrictions do not commute, derive pairwise anticommutation
   signatures. Pair equal signatures and fuse remaining connected conflict
   groups, each of which XORs to zero. Multiply only corresponding sparse
   tensor factors, bounded by support and coefficient budgets. The fused
   readout remains exact; no silent truncation.
5. Find the exact probability-preserving XOR translation subgroup of each
   local measurement distribution. Quotient it into an independent uniform
   affine contribution plus a generally nonuniform categorical contribution;
   combine uniform columns by GF(2) rank. This can discover uniform structure
   even inside a nonuniform non-Clifford distribution.
6. Classify exact algebraic CDF boundaries using 64-bit integer random bins.
   Nonaligned boundaries are resolved by additional independent pseudorandom
   bits and exact signs, including multiple boundaries in a single bin.
   Large alphabets use a 12-bit prefix index narrowing the exact search,
   rather than approximate lookup. No rounding to floating probabilities.
   The numerical samples use a pseudorandom generator, not physical entropy.

Bounded width 64, 4096 gate rows, 64–65536 active sparse support budget,
8 independent local observables per measured factor (256 categorical outcomes),
1M copies per batch and 1B logical slots per streamed job. If exact local/fused
readout is out of budget, enumerate exact full probabilities only for
components of width <=8; otherwise reject. Frame-state internals are accessed
through a deliberately pinned GTC implementation; changing the companion
version requires replay. Numerical MPS cross-checks are explicitly optional
and reported separately; no approximate result is marked as exact.

## Empirical results

### Actual structured 1B execution

40-qubit biased GHZ-like non-Clifford preparation H–T–H on q0, then fanout:
the two possible terminal words are 0 and 2^40−1 with exact probabilities
(1+1/sqrt(2))/2 and (1−1/sqrt(2))/2. 25,000,000 fresh independent preparations,
250,000 per batch. 1,000,000,000 logical slots, 200,000,000 bytes of materialized
uint64 output, maximum **output** batch 2,000,000 bytes (not total peak RSS).
Every word checked for the required correlations; 3,658,933 all-one words,
0 correlation discrepancies. Final streaming time 0.527 s including random
generation, output construction, validation and SHA-256, with 5.555 ms one-time
compilation. Output was hashed and discarded in batches rather than writing
a 200MB file. This is measured throughput for one very structured distribution;
it does not indicate unrestricted 1B-qubit quantum computation.

Six separate 10M-slot workloads were materialized with these final results:

| Preparation (40 bits each) | Streaming ms | Compile ms | Uniform rank | Biased factors |
|---|---:|---:|---:|---:|
| Biased GHZ40 | 11.872 | 5.411 | 0 | 1 |
| Magic graph40 | 4.513 | 5.623 | 40 | 0 |
| Eight magic GHZ5 groups | 15.467 | 3.292 | 0 | 8 |
| Hybrid magic/Clifford | 6.089 | 3.559 | 8 | 1 |
| Fused magic40 | 16.619 | 10.186 | 40 | 0 |
| Fused biased40 | 29.588 | 20.899 | 20 | 10 |

The final fused-biased example is one 40-qubit circuit-connected template with
ten nonuniform reduced distributions and 20 independent uniform directions;
each 4-bit group checked against Qiskit probabilities (maximum marginal
deviation 0.002020 in this run). Sampling checks are statistical for
non-deterministic probabilities; exact small distributions are cross-checked
separately. The fused groups are derivable from an exact product construction
with canceling connecting gates; not an unrestricted entangled 40-qubit state.

### Native kernel acceleration

Precompiled 250k-word same-tape classifications; warm timing, RNG generation
and initial CDF/prefix setup excluded. Every output checked against independent
integer oracle. Default native dispatch keeps dedicated binary kernel for
two outcomes; prefixes for >=8 outcomes.

| Alphabet | Prefix vs prior binary search | Default native vs strongest tested NumPy |
|---:|---:|---:|
| 2 | 0.325x (not selected) | 2.749x |
| 8 | 4.187x | 2.285x |
| 32 | 7.422x | 7.441x |
| 128 | 10.462x | 13.195x |
| 256 | 8.547x | 10.445x |

For the biased GHZ40 categorical classifier, 0.318 ms vs 0.903 ms optimized
NumPy conditional reference (2.836x). For a separate 1024-shot structured
GHZ40 test, the previous exact frame's per-shot projections took 18,805.102 ms
vs 0.033551 ms warm V4 sampling (**560,493x**). The old sampler uses an
independent RNG; correlation constraints checked, not identical shots.
This unusually large case-specific speedup comes from avoiding repeated
projection of the same prepared sparse frame. It is not a general quantum
algorithm speedup. The cold compile and algebraic threshold setup are separate.

Numerical MPS contraction on the same GHZ40 template used max bond 8 and
4,520 complex entries; three observables agree with the exact frame to
4.45e-16, no discarded norm observed, norm ~1. Numerical roundoff is not a
mathematical proof of arbitrary MPS circuits.

### Equal total computational expenditure

Twelve episodes, 150 ms allocated to each arm each episode, all held-out
verification and hashes charged, and all adaptive training charged. Only
fully completed batches before the deadline are counted. The final fixed
structural native dispatch verified 38,010,880 words vs 32,800,768 for the
old native binary kernel, **15.884% more**. The adaptive learner verified
35,389,440 words, 0.931x the strongest fixed baseline, 5 wins/7 losses.
Three previous trials (0.889x, 1.012x, 0.864x) are preserved; the predeclared
gate (>=1.05x aggregate AND >=9 paired wins of 12) was never passed.
Structural prefix improvement is admitted; learned policy is not promoted.
This is finite kernel search and incremental feedback, not verified general RSI.

### Compiler and QEC

QDC problem-first joint Boolean compilation selected quadratic-rank-0:
5 qubits, 5 gates, 2 Toffolis, 3 CX, depth 4. APEDP replay covers the arbitrary
target/restoration/phase contract; V4 checked 32 input/target assignments
and all 8 superposition outcomes. Receipt retains source problem, candidates,
selection and independent circuit identity.

V4 biased GHZ7 encoder + exact dyadic independent X faults + GTC
IncrementalWalsh decoder: 100,000 trials; raw logical bit discrepancies
6,322, corrected 53; all 64 projected syndrome signed masses independently
validated by APEDP Fraction convolution. Model-optimal error 30739/67108864
(0.0458046794%). Observed 0.053% is a simulation, not physical error rate or
general fault-tolerant logical computation. Terminal bit-flip memory only.

The existing R14 robust-0 actual compiled QPY X/Z binaries were loaded and
converted by the existing historical-calibration model. The projected
10-of-24 detector posterior was independently enclosed by APEDP exact
fixed-point lower mass, then evaluated on 65,536 modeled shots per basis.

| Basis | Raw errors | Projected decoded errors | Projected modeled Bayes risk |
|---|---:|---:|---:|
| X | 18,201 | 17,937 | 27.2219% |
| Z | 26,105 | 24,315 | 37.2383% |

This projected decoder deliberately discards detectors for independently
bounded verification; not a new complete R14 decoder or a physical run.

## Verification and reproduction

67 V4 tests, including 40 independently sampled random Clifford+T/CCX/CCZ
circuits with two local measurement bases against Qiskit dense probabilities
and Pauli expectations, 12 APEDP exact cyclotomic full probability tables,
explicit nonuniform translation quotient and exact ambiguous-bin tests.
Combined V1–V4 regression: 149 passed native; 147 passed and 2 native-only
skipped in fallback. Frozen receipts replay
all six 10M streams and the 1B digest, prefix classifier digests, QDC proof,
virtual QEC results, R14 binary identity and every completed portfolio
batch output hash. Timings are observations, not portable correctness gates.

Use Python 3.12 and pinned dependencies in research/nexus-qec/r9/requirements.txt.
Companion revisions are those in scripts/research-project-pins.txt. Set
PYTHONPATH to repository root, science, axiom-gtc/src,
non-neural-program-search/src, mag-grav and mag-grav/omega. Build:

```bash
gcc -O3 -std=c99 -Wall -Wextra -Werror -fPIC -shared axiom_loop/vqc/factor_native.c -o /tmp/vqc_factor_native.so
gcc -O3 -std=c99 -Wall -Wextra -Werror -fPIC -shared axiom_loop/vqc/hybrid_native.c -o /tmp/vqc_hybrid_native.so
export VQC_FACTOR_NATIVE=/tmp/vqc_factor_native.so
export VQC_HYBRID_NATIVE=/tmp/vqc_hybrid_native.so
python -m pytest -q research/nexus-vqc/v4/test_hybrid.py
python research/nexus-vqc/v4/verify_evidence.py
```

Local timing build included -march=native; hosted workflow portable -O3.
See [benchmark](evidence/benchmark.json), [prefix](evidence/prefix.json),
[compiler/QEC](evidence/integration.json), [equal-budget](evidence/portfolio.json)
and [device availability](evidence/accelerator.json). The optional CUDA
implementation uses actual kernels if CuPy and compatible CUDA hardware are
available; device execution and timing remain untested locally, and a CPU
measurement is never presented as GPU performance. No physical QPU,
VMware image, new DQI submission or physical logical-error claim.
