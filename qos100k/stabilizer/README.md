# AXIOM virtual stabilizer backend (CPU)

Actual Stim 1.16.0 / NumPy 2.3.5 backend, with streaming packed shot
digests and an explicit resource-admission estimate. No physical quantum
hardware, arbitrary statevector, arbitrary-angle, Clifford+T or CCX
simulation is claimed. The exact ideal Clifford model is implemented.

## Interface

`stabilizer_backend.Backend` implements `validate`, `estimate`,
`execute`, `verify` for JSON IR:

```json
{"version":"qos.circuit.v1","qubits":2,"gates":[["H",0],["CX",0,1]],"measure":[0,1]}
```

H/X/Y/Z/S/SDG/CX/CZ/SWAP/M are supported. M may be mid-circuit where
admitted; terminal measure list has unique ordered qubit indexes.
Standalone `execute(n,gates,shots,seed)` requires explicit M instructions.
Results include shot-major little-endian bitpacked measurement
SHA-256, full measurement shape, at most eight sample previews and at most
eight selected measurement indexes, total measured ones, exact simulation
mode and version. The deterministic replay verifier is explicitly not an
independent correctness proof; same Stim version, machine/SIMD and
sampling call schedule are needed to reproduce the digest.

## Exact scalable reference charts

Stim's frame sampler can sample exact measurement flips relative to any
valid noiseless reference outcome. Computing a reference via a complete
dense tableau is O(n²); avoid that for admitted large circuits:

1. **Monomial chart:** an initial H layer on |0> has |0...0> in support
   even with repeated H. Subsequent monomial Clifford gates permute basis
   vectors with phases only. Follow a valid zero branch through permutation
   and measurement to obtain an exact reference. Includes arbitrary
   connected graph-state Z measurements and GHZ Z, not arbitrary later H.
2. **GHZ X chart:** recognize H(root) followed by a connected CX tree,
   then H exactly once on every wire. The ideal state before the last H
   layer is (|0^n>+|1^n>)/sqrt(2); its X-basis outcomes have even parity,
   and all-zero outcome has nonzero amplitude, certifying the reference.
3. **General terminal Pauli chart:** large arbitrary unitary Clifford
   circuits (no mid-circuit M) with at most 64 terminal readouts.
   Conjugate each observed Z_i backward through U. For any measured
   parity, its initial X-support is the XOR of those Pauli X supports.
   Precisely the kernel gives products ±Z strings and expectation ±1 on
   |0^n>; other parity expectations are zero. Solve the independent
   binary kernel constraints. Fourier inversion implies output uniform on
   the affine parity subspace, so the solution is a valid reference.
   This avoids a dense n×n tableau and permits general 100k-wire Clifford
   circuits with bounded terminal readout, not arbitrary full measurement.
4. **General tableau:** all remaining Clifford circuits use the standard
   exact Stim reference under a conservative 1GB admission estimate.
   Uncertified large circuits exceeding this estimate are refused, not
   silently approximated. Estimates are conservative logical admission
   envelopes, not measured RSS guarantees or hardware isolation.

## Actual independent-oracle 100,000 simultaneous wires

Connected nearest-neighbor GHZ preparation uses H on q0 and 99,999 CX
edges to entangle the single 100,000-wire state. Zero Toffoli.

* Z witness: 8,192 shots, 0 global equality violations.
* X witness: full global H layer and 100,000 measurements, 8,192 shots,
  0 even parity violations.
* Every complete measurement row checked; no subsampling of the tested
  constraint. Both binary outcome populations/marginals nontrivial.
* Exact one-sided zero-failure bound per basis with Bonferroni alpha=.025:
  1-.025^(1/8192)=0.0004502012967 = 0.0450201297%, giving at least
  95% simultaneous coverage for the two shot-violation probabilities
  assuming independent shots. This meets the 0.05% *defined ideal GHZ
  constraint violation* target. It is not a physical error rate or
  fidelity estimate. No noise injection or QEC claim in this backend.

Additional actual general nonmonomial 100k Clifford circuit: connected
GHZ preparation, differing Z/X/Y local measurements on 64 selected
wires, additional H/S/SDG/CZ/SWAP/CX on unmeasured environment. Reduced
density matrix of the measured subsystem is invariant to that final
environment-only unitary. 8,192 shots, zero corrected-Z equality
violations, nontrivial X/Y marginals; actual backward Pauli descent
certificate, not a predeclared GHZ/monomial special case.

## Validation

12 test groups: random dense independent statevector support including
mid-circuit measurements, 100 backward-Pauli reference support cases,
50 monomial reference support cases, deterministic replay, malformed
gate/circuit rejection and memory admission. Benchmarks report full
measurement digests, measured wall time and process peak RSS; timing
includes compilation/sampling/oracle but excludes process start and
dependency imports. No large shot arrays delivered.

```
python -m pytest -q test_stabilizer.py
python benchmark_ghz.py --basis z --out ghz-z-receipt.json
python benchmark_ghz.py --basis x --out ghz-x-receipt.json
python benchmark_pauli.py
```
Pinned dependencies: stim==1.16.0, numpy==2.3.5, pytest==9.2.0 for tests.
