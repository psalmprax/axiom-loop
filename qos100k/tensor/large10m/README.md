# AXIOM-Q exact streamed 10,000,000-wire tensor workload

This specialized backend extends the exact bounded-bond MPS representation used at 100k. It executes **10 million physical virtual wire slots simultaneously** as one connected non-Clifford pure state, with exact finite tensor memoization. It is not a general arbitrary-circuit ten-million-qubit simulator, physical quantum hardware, or quantum advantage claim.

## Executed circuit and measured results

For `n=10,000,000`, the actual per-site gate loop applies:

| Operation | Actual executions |
|---|---:|
| Initial H | 10,000,000 |
| T on index 2 modulo 3 | 3,333,333 |
| CCX on disjoint consecutive triples | 3,333,333 |
| CZ on every adjacent edge | 9,999,999 |
| Final H on every T-target wire | 3,333,333 |
| **Total** | **29,999,998** |

There are 6,666,666 T/CCX non-Clifford operations. Each gate updates its actual physical site IDs. Initial and final H, two-site CZ, and three-site CCX use exact local tensor transition copies, rather than a symbolic gate count. No site is skipped. The final state is exported as one uint8 tensor template ID per physical wire with the complete exact `template-bank.json`; all 9,999,999 adjacent contraction dimensions were independently checked. The expanded (non-interned) logical local tensor arrays would occupy 6,826,665,856 bytes; exactly interned tensors instead require 15 local templates and 10,000,000 site IDs. The actual peak RSS was 31,719,424 bytes in the final measured run. This does not imply the same memory or speed for different circuits.

The executor visits all ten million sites for each of three global amplitude contractions, all ten million sites for the norm/right environments, every 9,999,999 contiguous cut, and all ten million conditional measurement steps. Final measured timings are in `full-run.log` and `receipt-10m.json` (build ~0.34 s, measurement ~0.56 s, exact norm ~0.14 s, all cuts ~0.14 s, three amplitude passes ~0.38 s). These timings include the actual C++ streamed execution, not Python local table compilation or independent transcript comparison. **3,333,333 of the measured conditional probabilities are genuinely nonuniform**. Every raw output bit was independently reconstructed and compared. The transcript SHA256 is `534f428d2b7edc078d5f0dca21a1ba6fe986c2cd498ff1ab0ff87383f3b6f4a2`; the precise pseudorandom algorithm is SplitMix64 seed `20261231155123`, LSB-first consumption per 64-bit word and exact dyadic interval sampling.

## Exact local compilation and independent verification

The compiler builds the finite set of local tensors in the basis `a+b sqrt(2)+i(c+d sqrt(2))`, divided by an integer power of 2. Gates are exact matrix product operators. It derives local left/right transfer environments, conditional weights, cut witnesses and factored amplitude transitions for actual representative circuits, enumerating all reachable measurement environments on those representatives. Transfer environments carry only projective normalized matrices; positive common surd factors are divided exactly and restored in branch weights. No floating approximations or numerical rank truncations occur.

`verify_tables.py` separately verifies all gate transition tensor identities in dense local basis coordinates over `Z[ζ8]/(ζ8^4+1)`, plus every transfer, conditional weight, cut-witness and amplitude transition. The two exact arithmetic implementations are different coordinate bases. The independent verification checked 116 local gate basis values, 349 transfer entries, 28 conditional weights, three local Gram-cut witnesses and 32 amplitude entries. The compiler also checks 1,040 independent exact dense full amplitudes for representative small circuits. The large C++ stream **refuses any missing local transition**, dimension discrepancy or bond cap violation; it cannot silently assume coverage extrapolates. The actual full ten-million-site circuit found no missing transition. A deliberately over-cap entangling update is refused, with exact unchanged full state ID vector and gate count.

## Entanglement and nonmonomial interference

Before final H gates the uniform-amplitude phase polynomial is the same connected phase geometry as the 100k circuit. Its adjacent mixed phase differences are 4 or 5 mod 8, making it nonseparable across every nontrivial bipartition. Final H operations are local unitaries and preserve this genuine multipartite entanglement. Independently, the actual MPS Gram contractions certify Schmidt rank >=2 across all 9,999,999 contiguous cuts. Maximum representational bond is four.

The extra H on every T target turns computational-basis phase into amplitude interference. H targets are pairwise nonadjacent. Their unique next neighbor has, conditionally, probability `(2+(-1)^(H_out+left)*sqrt(2))/4` of zero. Every other sequential conditional is uniform. Future H outcomes integrate to one, so this provides an independent exact full transcript reconstruction without tensor tables. The actual native sample consumes 13,333,493 random bits, and the independent audit compares every one of the ten million raw measurement bytes (see `../../audit/tensor10m-independent.json`). The all-zero final amplitude is independently predicted and actually confirmed by the streamed factored amplitude contraction as

```
(1+sqrt(2)+i)^(3,333,333) / 2^8,333,333.
```

This compact exact product avoids multiplying millions of common scalar factors into a provably enormous expanded integer; each of the ten million amplitude positions still performs its local transition lookup. Two pre-H amplitudes independently check the zero state and a nontrivial CCX-dependent phase of 5 mod 8.

## Reproduction

Run from the `large10m` directory, with Python + NumPy and C++17 (GCC or Clang on Linux/Kaggle; MinGW GCC on Windows with `__int128` support). No Boost, GPU or quantum simulator binary is required. POSIX process RSS is only reported when available. The specialized table executor supports this finite gate/template family and does not replace the generic exact bounded-bond 100k adapter.

```sh
python compile_tables.py
python verify_tables.py
g++ -O3 -std=c++17 stream_tables.cpp -o stream_tables
./stream_tables tables.txt 10000000 20261231155123 full-measurement.bin >full-run.log
# Independently regenerate transcript using the audit team's oracle under ../../audit/.
python receipt.py
```

Source control contains the exact table bank, source, small independent proof, final native log and receipt. The raw measurement and exact final state ID files are separately available validation artifacts, not checked into GitHub. To reconstruct the complete structured MPS, read `full-measurement.bin.state_ids` in physical wire order and index `template-bank.json` for each local tensor; each neighboring dimension is verified in the final receipt. The 100k evidence and backend are preserved unchanged.
