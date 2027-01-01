# R11 exact bounded Clifford circuit fault-model compiler

The new native service accepts explicit actual gate/noise circuit input and automatically derives a categorical per-gate fault model for the unchanged native QEC decoder. The previous R10 categorical model parser and R9 `qec.rs` (SHA `63d5b6b809d62e187cbb37180affd67e8d672bc97235c2d0e07c05262a2fe979`) remain unchanged. No physical device, noise calibration, general fault-tolerant logical operation, arbitrary non-Clifford circuit, or hardware reliability guarantee is claimed.

## Circuit format

```
qeccircuit Q NUM_GATES DETECTOR_BITS LOGICAL_BITS
R q denom weight
I q denom weight
H q denom weight
S q denom weight
CX control target denom weight
CZ q r denom weight
M q denom weight
... exactly NUM_GATES records ...
DETECTOR_MEASUREMENT_MASKS ... LOGICAL_MEASUREMENT_MASKS ...
```

ASCII whitespace separation, no trailing tokens, numbers unsigned decimal. Initial quantum state is |0...0>. Up to8 qubits,64 explicit gates/locations,64 Z-measurements,12 combined detector/logical parity bits, logical bits1..4. Each mask is a nonzero u64 bitmask of actual zero-based measurement records; detector masks first, logical masks second. Repeated syndrome extraction is represented by explicit repeated `R`, `CX`, `M` (and H for X-basis) gate blocks, temporal detector parity XORs. Physical idle is explicit `I`; no inferred scheduler idle. `H`, `S`, `I` each apply an equal-weight categorical X/Y/Z Pauli fault after ideal gate, weight/denominator each (sum3w≤den). CX/CZ each apply one of 15 nonidentity two-qubit Pauli faults after ideal gate, weight/denominator each (15w≤den). `R` resets to |0> then applies modeled X preparation fault with probability w/den. `M` ideal projective Z measurement followed by modeled **classical record bit flip** probability w/den; no physical postmeasurement Pauli channel implied. Omitted mass is identity; zero-weight channels are normalized to denominator1. Different gate locations independent, alternatives exclusive. Source≤4096 bytes; native FS capacity may be smaller. Catalog≤960 alternatives, exact denominator product must fit u128, decoder transition cap retained.

### Exact semantics

First validate ideal detector/logical parity determinism. Backward Heisenberg propagation tracks signed Pauli strings (`i^p X^x Z^z`). Included measurements apply the signed measurement instrument (for commuting observable, multiply Z; otherwise expectation zero); excluded measurements dephase; reset maps I/Z to I and X/Y to zero. A surviving diagonal Pauli has expectation ±1 on the initial |0> state. Nondeterministic checks are refused, not silently treated as ideal zero. `ideal_check_mask` reports any ideal-one parity bits. For each admitted per-gate Pauli fault or record flip, independently propagate its symplectic X/Z frame through subsequent ideal Clifford gates, resets and measurements, then XOR actual record flips through the user-declared check masks. The resulting categorical mask represents deviation relative to the deterministic ideal syndrome/logical parity. A noisy physical measurement Pauli and a pure classical record flip are not conflated. The compiled catalog includes a location entry for every gate (even noiseless), original source SHA externally, and a deterministic FNV diagnostic catalog hash over gate index/opcode/wires/record/weights and derived mask alternatives.

Both existing adaptive exact and dense exact QEC decode are executed. They must agree on every 128-bit joint mass, every MAP label (including ties), and failure numerator/denominator. Outputs only after full agreement. This is modeled terminal MAP classification for the admitted circuit, not demonstrated repeated fault-tolerant logical computation or hardware error rate.

## ABI and build

`qeccircuit.rs` sibling `mod qeccircuit` uses existing sibling `mod qec`. Header `qeccircuit_abi.h` declares `nx_qeccircuit_eval` with caller-owned source, static scratch, receipt, decision array. Workspace282624 bytes aligned8, receipt144 bytes with 128-bit denominator/failure lo/hi and diagnostic FNV hashes, decisions2048 max. Kernel validates source/pointer capabilities; implementation checks null/alignment/ranges/overlap. Status0 success; -1 malformed/domain/size; -2 u128 arithmetic; -3 transition cap; -4 pointers; -5 replay disagreement; -6 nondeterministic ideal check. Outputs receipt/decision unchanged on refusal; scratch mutable. FNV hashes reproducibility only, not cryptographic authentication.

```
rustc --edition=2021 --crate-type cdylib -C opt-level=3 -C overflow-checks=yes -D warnings rust/qeccircuit_harness.rs -o libqeccircuit.so
rustc --edition=2021 --target=x86_64-unknown-none --crate-type staticlib -C opt-level=3 -C panic=abort -C overflow-checks=yes -D warnings rust/qeccircuit_harness.rs -o qeccircuit.a
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tests/circuit_reference.py
```

The `example.qec` actual fixture: 3 qubits, 12 noisy explicit locations, two rounds of Z syndrome extraction, idle, reset, CX, readout, final data readout; 72 Pauli/readout alternatives. Exact d2,l1, support8, denominator1000000000000000000000000, failure168085760000000000000000,170 transitions each, ideal check mask0, mass hash4789515317013608167, catalog hash5491087290121081145. This is an intentionally bounded demonstration, not a practical error-rate target; per-GATE modeled depolarization weights can be high. Native integration team owns actual terminal `qeccircuit FILE` and firmware boot confirmation.

## Independent evidence

117 fresh actual circuits checked with independent **dense complex statevector trajectories** (including branches for projective measurements and reset); no use of native Pauli propagation to define the expected signatures. For each individual gate fault, all nonzero terminal trajectories have the same check deviation, compared to the derived native catalog directly. 2,915 fault signatures; both full joint mass arrays checked directly against independent Python arbitrary-precision sparse propagation,9,088 mass entries per backend;3,007 actual MAP labels,11 denominator products >64 bits. Fixture included. Separate Z/X repetition codes with one to three rounds and two/three data qubits, four-data three-round full12-bit model, X/Z logical parity on disjoint data, nonzero ideal phase, graph stabilizer, random correlated measurement parity, entangled reset, 96 fresh random Clifford circuits, 64 measurement records highest mask bit.23 malformed/overflow/nondeterministic/alias/capacity refusals preserved output and decision sentinels. Both host native library and freestanding target compiled. Dense statevector reference uses floating complex branch probabilities only to identify nonzero support for these tiny Clifford cases; exact categorical masses and all subsequent arithmetic are integer. No general exact continuous/non-Pauli noise claim and no full hardware simulation.
