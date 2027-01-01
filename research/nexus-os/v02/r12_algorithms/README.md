# NEXUS-Q R12 native quantum algorithm library

Seven bounded algorithm kernels executed by the original native guest, not physical quantum hardware. R11 is the immutable baseline (d1f294b9b1c64918455a7b5f729bb53a4787f7b0). Six mutually exclusive implementations: QFT/QPE, Grover, Shor, VQE, QAOA, HHL. Root integration adds a strict textual program grammar, direct terminal invocation, file execution, result paging, fixed-size versioned ABI and independent mathematical checks. The new service is a synchronous trusted kernel service, not an unrestricted ring-3 executable, generic circuit language or an assertion of physical quantum acceleration.

## Native usage

In Terminal type `algorithms` to list names. `algo NAME ARGUMENTS` evaluates directly. `algo-example NAME /demo.nqa` creates a bounded example in the native flat filesystem; `run /demo.nqa` evaluates the actual stored source. `algo-result PAGE` displays two labeled fields per page, with all fields available on serial. A refused operation invalidates the last result: no stale receipt is presented as new success. To write a program manually, create a file and write `algorithm NAME ARGUMENTS`.

| Algorithm | Example source | Implemented scope |
|---|---|---|
| QFT | `algorithm qft 2 1 0 1` | 1–8 wires, input computational-basis state, forward/inverse, requested amplitude/probability |
| QPE | `algorithm qpe 3 3 8` | 1–8 phase wires + eigenstate, phase rational numerator/denominator |
| Grover | `algorithm grover 2 1 1 3` | 1–6 wires, 0–10 rounds, explicit distinct marks; exact integer statevector |
| Shor | `algorithm shor 15 2 4` | educational composite 15/21, coprime base and 4–6 phase bits, order and factor recovery probabilities |
| VQE | `algorithm vqe 1 4 2 1 -1000 3 500` | 1–2 wires, 1–16 sweeps, up to 16 unique Pauli terms, signed coefficients in thousandths; coordinate search |
| QAOA | `algorithm qaoa 3 7` | 2–6 vertices, nonempty edge bitmask ordered lexicographically, p=1 grid search for MaxCut |
| HHL | `algorithm hhl 1 1 2 0` | four-wire simulation of 2×2 Hermitian positive-definite eigenphase families, exact-phase QPE, reciprocal rotation, uncomputation, postselection |

All decimal integers are validated; signed negatives only for VQE coefficient positions. Floats in result fields are rounded signed ×10^9, not percentages or formal numerical certificates. See each algorithm's README/REPORT for exact arguments, result names, bounds and tests. The QFT, QPE, Shor, VQE, QAOA and HHL numerical model is not a universal exact symbolic simulator. Grover applies exact phase flips and diffuser in common-scaled integer amplitudes. Explicit oracles and ansätze preserve scientific meaning; Shor does not guarantee factor recovery at every admitted base/phase width; VQE and QAOA have finite optimizers. HHL returns a normalized postselected state and success probability, not a universal efficient classical data loader or solver.

R11 execution paths preserved. Source/build identity changes intentionally: older persistent jobs/checkpoints may be refused against R12 rather than silently reinterpreted. Keep the prior VM/state disk; use a fresh disposable R12 state image. No automatic migration or physical QPU/VMware execution claim.

## Acceptance

Independent host verification exercises all 7 through one Rust ABI: 932 mathematical cases, 11,708 result fields, 548 malformed inputs/pointer controls, 84 equivalent whitespace encodings. Each of six disjoint algorithm modules has separately derived mathematical tests. All seven compile as freestanding Rust in the EFI. A bounded dedicated 128 KiB kernel service stack avoids dependence on inherited UEFI stack size; the x86_64-unknown-none build uses compiler soft-float helpers. Actual QEMU test is the separate `algorithms` route in the native workflow. Do not equate host proof with actual native boot. Acceptance records and source hashes are in evidence and the final release archive.

Host reproduction with pinned Rust 1.85.1, NumPy on a classical host:
```
rustc --edition=2021 --crate-type cdylib -C opt-level=3 -C overflow-checks=yes rust/algorithms.rs -o /tmp/libalgorithms.so
python r12_algorithms/verify_unified.py /tmp/libalgorithms.so /tmp/algorithm-receipts.json
python r12_algorithms/freeze_cases.py /tmp/libalgorithms.so r12_algorithms/evidence/native-cases.json --check
```
