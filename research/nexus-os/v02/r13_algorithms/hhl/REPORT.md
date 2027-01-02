# R13 HHL — coherent exact-eigenphase encoding challenger

The frozen R12 source `r12_algorithm.rs` originates from `psalmprax/axiom-loop@200e90e43196603f658963a3c506bfc2fd177baf`, `research/nexus-os/v02/r12_algorithms/hhl/algorithm.rs`, SHA-256 `2b289873ca2d467d77dfd4a5ac182975aad36e0cdd1c9e3fbb56ec7adfbb34f5`. R13 `algorithm.rs` keeps the public R12 inputs and output receipt exactly (entry `hhl_opt`). It evolves a four-wire state, with 1 system, 2 clock, 1 ancilla. No result-table lookup, classical inverse in place of the evolution, heap, std, or external dependencies. The backend still compares its quantum conditional solution and success with the independent in-module determinant solve, and refuses numerical mismatches.

## Restricted coherent proof

For the supported known SPD matrix A = V diag(λ0,λ1) V† with λ0,λ1∈{1,2,3}, the R12 phase evolution exp(2πi A/4) makes the phase labels exactly representable. On the initialized zero clock, R12 QPE acts as |v_j>|00> ↦ |v_j>|λ_j>. Define E as reversible bitwise XOR of λ0 onto the clock, then system-controlled XOR of λ0 XOR λ1; implement with one X per set constant bit and one CX per set difference bit. Applied after V†, this encodes exactly the same coherent labels. Restoring V gives the same output on the entire four-dimensional system+ancilla input subspace with clock zero. Since reciprocal rotation acts only on ancilla conditioned by clock, V commutes through it: cancel the adjacent V and V†, leaving V† → E → reciprocal rotation → E⁻¹ → V. The clock is uncomputed with no extra workspace. Omit reciprocal rotations only on labels never populated by the exact initialized-clock encoding. The proof holds for arbitrary complex superpositions (including entangled system/ancilla) in that reachable subspace. **It does not establish equivalence of entire QPE unitaries for arbitrary nonzero initial clock states or unknown eigenphases.** See hostile scope counterexample.

The 27 matrix families (3 basis choices × 9 eigenvalue pairs) and 6 input states yield all 162 R12 public configurations. The complete fixed-point receipt (16 fields) matches frozen R12 exactly, 2,592 fields. Independent dense NumPy QPE and direct linear solve (not the same circuit construction) checks 1,944 fields, max fixed-point rounding error 4.9996e-10. The encoder and full pipeline each match all 108 relevant basis columns (1,728 complex entries per arm), and 216 additional random complex system/ancilla states. Maximum numeric differences 1.55e-15 encoder, 6.66e-16 complete transfer and 7.45e-16 arbitrary states. Six Rust unit tests include exact permutation inverse over all 144 full basis cases, coherent and full reachable columns; 12 hostile unchanged-output refusals pass. Native `x86_64-unknown-none` static library built.

## Matched gate count and actual CPU timing

Count one logical abstract primitive for each H, single-qubit phase, controlled-phase, X, CX and exactly specified two-clock-control reciprocal rotation. Count both compute and uncompute and system basis changes. The modeled baseline is a strong *specific* standard exact-phase QPE circuit, with shared basis rotations across all clock operations, unused reciprocal rotations omitted and SWAP virtual relabeling free; this is deliberately more conservative than counting the raw R12 simulation loop. It is not a universal optimum, hardware-depth model or T-count decomposition. The reciprocal rotations are unchanged in both arms (45 total across all matrix families); no speed or gate reduction from dropping valid outcomes. Gate families all strictly improve modeled primitive count, with unchanged four wires and one success ancilla.

| Across 27 matrix families | Standard QPE model | Coherent XOR candidate |
|---|---:|---:|
| H (incl basis) | 252 | 36 |
| Single-qubit phase (incl basis) | 108 | 18 |
| Controlled phase | 114 | 0 |
| X | 0 | 72 |
| CX | 0 | 48 |
| Two-clock-controlled reciprocal rotations | 45 | 45 |
| SWAP (virtual relabel) | 0 | 0 |
| Total | 519 | 219 |

57.8035% fewer abstract primitives in this specified model. Actual host Rust matched benchmark 9 alternating/permuted repetitions of 20,736 calls each, exact accumulator checksum per arm, both preserving all 16 receipt fields and direct determinant validation. Median R12 58.293ms vs R13 46.714ms (1.248× faster). Timing includes receipt/verification and is CPU-only; no universal speed guarantee. No physical QPU, arbitrary matrix-loading, generic HHL QPE replacement, hardware gate depth or fault tolerance claimed. Inputs remain prescribed matrix charts and representable positive eigenphases.

## Replay

Pinned Rust 1.85.1, Python/NumPy. From this directory:
```
rustc --edition=2021 --test algorithm.rs -O -o unit-tests
./unit-tests
rustc --edition=2021 --crate-type cdylib -O -C overflow-checks=yes harness.rs -o libhhl-r13.so
rustc --edition=2021 --target x86_64-unknown-none --crate-type staticlib -O -C panic=abort -C overflow-checks=yes harness.rs -o hhl-r13-guest.a
python reference.py
```
