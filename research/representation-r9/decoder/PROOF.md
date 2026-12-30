# AXIOM-STEM R9 — joint in-place quantum decoder chart selector

**Status: independently certified native component; not a new complete decoder.** R39+ remains the frozen complete score benchmark. R13 remains the narrower complete architecture. This R9 component improves the R7 first-Y0-zero / next-Y0-nonzero predicate and controlled Frobenius transport. It is not the full regular-chart detector, mask route, or complete decoder. It has not been inserted into either frozen KMB.

## Exact construction

Over GF(2^12) with modulus `0x1053`, R8 established characteristic-two coefficient-bit coordinates and the original syndrome word-major LSB-first representation. The first pivot residue maps from 70 words (840 bits) are

- M0: F2^840 -> F2^24, coefficients of G(s) modulo q0;
- M1: F2^840 -> F2^24, coefficients of G(Fs) modulo q0, F the field Frobenius squaring map.

The original component computes both indicators z0=[M0 x=0], z1=[M1 x=0], toggles selector by z0(1+z1), restores both indicators, and transforms each word by F conditional on selector. It charges every classical/quantum operation.

R9 stacks the exact map M=(M0,M1), rank48. A sequence of invertible elementary column operations reduces M to 48 nonzero linearly independent columns. Inverse input coordinate operations (CX source/target transposed relative to column action) are performed on the 840 existing syndrome wires. This changes their coordinate frame, not their data content or dimension. A 48x48 invertible linear normalization on the selected coordinates gives the two actual residues, each 24 bits. Neither residue is written to a new register. The separately derived independent verifier checks all840 source columns, the rank48 support, exact normalization and inverse; the actual serialized circuit separately proves all48 residue rows by literal CX row propagation.

For each residue, X complements each bit, a chain of22 two-input AND scratch gates and one terminal AND computes its zero indicator. Both chains are retained simultaneously. The exact selector update is CX(z0,s); CCX(z0,z1,s), hence s -> s+z0(1+z1). No inversion of flags and no duplicate flag computation. The 46 clean AND outputs (including both flags) each have an HMR cleanup followed by the outcome-dependent CZ on the original control pair and a cleared classical measurement bit. For an AND ancilla |ab>, the signed basis phase from HMR outcome m is (-1)^(mab); matched conditioned CZ contributes the same sign, so their product is +1 for every branch. Controls remain untouched until their dependents are cleaned. Restore the 48 complemented wires and undo the entire input coordinate transformation. This requires 840 syndrome +1 selector +46 temporary quantum wires=887, and one cleared classical bit. No claim is made that the selector's live lifetime fits into a complete preexisting889-wire decoder.

Finally F is factored into 11 rank-dropping transvections T=I+uv^T, v·u=0. Each increases fixed dimension by one under left multiplication. For a proposed u=Mx+x, v annihilates Fix(M) and satisfies v·x=v·Mx=1; this yields fixed-space rank drop. Search24 randomized tie routes over all admissible u and v, using a conservative popcount proxy. The chosen search proxy60 is not the literal cost; actual 54CX +11CCX per controlled field word. Independent full4096 field factor replay certifies rank11→0; actual serialized word circuit separately exhausts8192 inputs with selector false/true. Every one of70 word copies matches, and the roundtrip literal inverse of each word is verified. Full selector cost charges all copies, not just one field word.

## Native results, complete component

| Forward | R7 optimized | R9 separate in-place | R9 joint in-place |
|---|---:|---:|---:|
| Qubits |889|865|887|
| Instructions |18,421|18,661|**10,848**|
| CX |17,100|17,340|**9,797**|
| X |194|194|96|
| CCX / static T-like |863|863|**817**|
| HMR |88|88|46|
| conditioned CZ |88|88|46|
| BIT_STORE0 |88|88|46|
| Roundtrip instructions |36,842|37,322|**21,696**|
| Roundtrip CCX |1,726|1,726|**1,634**|

Joint versus R7: −41.1107% all instructions, −42.7076% CX, −5.3302% CCX, two fewer allocated Q. Separate in-place yields 24 fewer Q with modest instruction/CX increase; retain as width-first alternate, not universal winner. Controlled field word 66→54 CX, 11CCX unchanged. Its 11 CCX comes from transvection factorization of F−I rank11; no universally optimal circuit claim. Joint guard alone costs 6,298 operations incl 6,016 paired linear CX and 47 CCX; controlled transform 4,550 operations=70×65. Search includes direct rank elimination with 42 matched synthesis trials; best direct forward linear map required9,024 elementary operations (paired18,048), best preconditioned3,008 (paired6,016). Both count complete output normalization. No wall-clock/energy advantage asserted.

## Validation and controls

- Producer fresh legal/adversarial and arbitrary syndromes plus zero (255 each;40 selected); two modes ×3 actual simulator seeds, 1,530 signed lanes each of separate in-place and joint in-place, zero value, phase, selector, quantum scratch or classical-bit restoration error.
- Independent test constructs exact 840-bit syndromes with all four pivot zero/nonzero bins from independent rank48 solve;128/bin,512 total. Two seeds ×2 modes =2,048 actual signed lanes per R9 candidate and matched R7. No errors, same expected selector and output. Counts from actual original Kickmix simulator, not a local surrogate. Combined R9 actual lane count 7,156 across the two components, plus matched R7 2,048. Native operation statistics are exact, not inferred from timing.
- Independent schoolbook field arithmetic derives the public U polynomial and both pivot matrices anew. Separate rank24 matrices and rank48 joint maps verified by exact column trace and inverse; 5,904 normalization basis-gate checks. 45,056 field transvection point checks, full exact rank-drop sequence11,10,...,0. 13 tamper refusals, covering invalid columns, duplicated retained pivots, forged normalization and paired cost, missing HMR branch correction and missing classical clear. No runtime oracle or accepted-case selection by outcome used.
- Independent literal native circuit verifier directly checks each actual CX row across all840 source dimensions; all48 residue rows; all46 unique isolated AND lifetimes; all actual branch phase corrections and selector toggles. Exact input coordinate inverse; all 8,192 field truth inputs,70 identical word copies, exact reverse circuit for all70 words and repeated guard. This proves correct signed permutation under original gate semantics for clean scratch and initially zero selector, not only sampled basis outcomes. The producer uses the existing R7 selector routine for separate alternative; the joint proof binds to serialized KMX.
- Original import attempt was accidentally run under Python3.12 rather than the provided original extension's CPython3.13; corrected. Independent native register allocation originally used raw integers rather than `km.q/km.b`, rejected immediately; saved `independent-initial-failure.log` and reran exact tests with typed IDs. No failure hidden in final counts.

## Outstanding complete-decoder issues

As R7/R8 established, representative orbit canonicalization can hide failures and initial pivot repair alone creates new failures. The full all-order regular predicate must be constructed coherently, with syndrome-only admission, later pivots, phase-sensitive restoration and width charged. Dual-mask routing still requires an exact coherent treatment for arbitrary masks; classical host mask shuffling is not a native quantum branch. The current component does not validate these issues. It must not be added to R13 or R39+ as a score improvement: actual insertion would add 817CCX before any decoder savings and retain selector through the decoder. All full benchmark results remain separately frozen. No competition submission or repository change from this component.

## Reproduction

Use original official Kickmix extension and verifier, Python3.13, NumPy; export `PYTHONPATH` with official kickmix and verifier paths plus `shtuka-r6-transfer/decoder`, `shtuka-r7/decoder`, `shtuka-r8/decoder`, and this R9 folder. Run:

```
python3.13 pivot_inplace.py <r9dir> <r7dir>
python3.13 joint_pivot.py <r9dir>
python3.13 verify_r9.py <r9dir>
python3.13 verify_joint_literal.py <r9dir>
```

Matched R7 receipt uses `verify_r9.native(Path(r7dir)/optimized-coherent-{forward,roundtrip}.kmx, z)` on the independent stacked matrix `z` as in `verify_r9.py`. Results: `r7-matched.json`; `SHA256SUMS` binds source, proof, native binaries in KMX text form, and receipts.
