# AXIOM Langlands–CCX R1: finite Frobenius descent

This is concrete finite-field representation/trace mathematics inspired by the partial absolute-shtuka bridge, not an implementation of general Langlands reciprocity. It targets the actual pinned KMB decoder representation and the R6 experimental narrower reconstruction.

## Result: same-width native shared reconstruction

| Metric (static Toffoli-like gates, same accounting) | R6 | R1 | Reduction |
|---|---:|---:|---:|
| 887Q 32-head roundtrip plus prior retirement setup | 3,625,650 | 2,340,924 | 35.43% |
| 889Q 32-head roundtrip plus prior retirement setup | 1,359,946 | 683,812 | 49.72% |

No extra qubits. The 889Q native 32-head reconstruction alone now uses 328,792 forward and 328,792 inverse gates, plus unchanged 26,228 setup/retirement accounting. At 887Q the counts are 1,156,592 each plus 27,740 unchanged setup/retirement. This is not a full decoder score, and the total still exceeds the *entire* complete 889Q incumbent at 334,710 static T-like gates. The architecture is not promoted.

Five independent transformations:
1. GF64 descends to GF4. Write inputs as degree≤2 polynomial at a degree-three element θ. For each of four fixed field points p of x^4=x, evaluate the product; interpolate with L_p(θ)=∏_{q≠p}(θ−q). Infinity supplies the leading coefficient with weight θ^4−θ. All five GF4 products are rank three, giving exactly 15 nonlinear terms, weighted and transported back into the original basis. The existing attributed tower_inverse.py already uses the 15-product interpolation approach; this is its independent explicit interpolation derivation and transfer to the actual R6 controlled bank, replacing the generic symmetric tensor. All 4,096 GF64 input pairs verified against both independent polynomial arithmetic and the pinned native field; Frobenius equivariance checked independently.
2. Share controlled affine factors by a low-rank basis over GF2 (including affine constants). Compute the selector times each basis coordinate in clean helper bits once; all remaining controlled forms are linear recombinations. The arbitrary dirty target is XORed using the transported dual fanout. HMR measurement phases of the cached controlled basis are repaid exactly using the original input form and selector. At most eight or nine available helpers, respectively; no extra physical qubits.
3. For paired inverse-norm output contractions, use the same beta product once for both target halves; exact dirty-product cancellation or clean HMR phase repayment.
4. A Frobenius normal-basis permutation is implemented as controlled swaps, each with a single CCX and two CX, rather than three CCX. In the conditional polynomial packing transform, a source bit's entire dual output vector is toggled by one CCX conjugated by linear fanout.
5. On 889Q, hoist the common inverse-XOR V across the forward shear A and the two Frobenius involutions L. For H the dirty inverse shear, B=H V H V=V H V H; S=A B A. V commutes with A and L as exact logical maps, so S L S=A H V H A L A H V H A, using two rather than four expensive V invocations. The two maps agree with (a*x,y) for nonzero a, selector on (identity selector off), preserving the arbitrary dirty TMP word and all phase/ancilla debts.

Progressive measured roundtrip totals: initial rank15+Fredkin (887Q 2,938,034; 889Q 1,166,666); joint shared forms/paired inverse (2,422,546; 969,978); fanout (2,340,924; 888,356); 889Q hoist (683,812). All promoted local windows were tested in original simulator at unchanged width.

## Corrected composition, independent validation

R6's prior three-step experimental failure was traced to an invalid test fixture: bank_state(2) populated the active head and N/D, but randomized the still-live earlier heads. R1 fills every earlier head from the actual prefix before testing the composed schedule. The full 32-head forward and inverse now run from terminal coefficients, against a separate direct support polynomial oracle for the locator and weighted evaluator. An actual prefix is used to prepare the head and terminal coefficients, which are then host-packed into the new narrow layout; this is not yet a completely native end-to-end decoder.

Each width has 1,824 local signed lanes at positions 0/15/31, including zero residues, scalar residues, rejected selectors and arbitrary dirty carry words. 48 frozen selected supports plus 256 randomized rejected controls, replayed with two native seeds. Also test 256 fresh distinct shift-orbit syndromes from the actual original native prefix, before inspecting any native result; all selector admissions are included, unselected cases are not claimed solved. Exact output, scratch and signed phase compared; inverse restores original bank. Evidence receipts report per-width totals. Five scoped Lean4.19 Boolean identities proved without axioms; four independent Python tests verify field, transport, phase, dirty fanout, and exhaustive small-field commutator. Six existing hybrid arithmetic-model tests re-executed and passed; model weights and inference implementation unchanged, no claim of improved LLM accuracy.

## Complete incumbent and additional math

Full-stream sweeps on 889Q Cost52 and Cost58 and 900Q R39+ GEO (260,569,800 actual source instructions across the three circuits) found no admitted nonlinear reduction in the tested direct, affine/dual, phase, and relation families. The partial HMR projection scan identifies actual crossing candidates but no complete-circuit win. Frozen R39+ GEO remains the complete benchmark.

See [inverse](inverse.md) for the trace-pairing projection (16.62% weighted nonlinear reduction against an already directly projected baseline, no added scratch); 2,310,144 signed native lanes and independent replay, not an integrated complete-decoder gain. See [native](native.md) for the actual stream scans and synthetic positive controls. The rank-search workstream is documented separately.

## Reproduction

The generated arithmetic bank, component proofs and test sources are in research/langlands_ccx/bank. From repo root run:

    python -m pytest -q research/langlands_ccx/bank/test_ccx_descent.py
    lean research/langlands_ccx/bank/CCXDescent.lean
    python3.13 research/langlands_ccx/bank/bank_r6.py /authorized/private/assets --width 889 --out /output/889 --compose
    python3.13 research/langlands_ccx/bank/bank_r6.py /authorized/private/assets --width 887 --out /output/887 --compose

The private native run requires hash-pinned original competition simulator, donor and prior component files; all source paths and SHA-256 pins are validated before execution. Original donor binaries and licensed simulator are not committed. Receipts under runs/langlands-ccx-r1 preserve exact outputs and cost metrics. No stage merge, competition submission or benchmark promotion.

Both physical 32-head chains were serialized into 64 KMB files per width (32 forward and 32 inverse; on inverse replay use reverse file order) using `--compose --emit-chain`. Each literal file was read back into the original simulator and the frozen and fresh panels repeated exactly. All 128 file hashes and exact gate counts are bound in the per-width binary manifests. These are generated reconstruction circuits, not a submission-ready complete decoder; the downloadable archive contains the binaries, with no original donor or simulator.
