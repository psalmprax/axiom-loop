# AXIOM-OMEGA R7 — trace-projected field arithmetic and phase compilation

**26 December 2026. Research result only; no competition promotion.** The workspace was recovered from the saved R4 candidate, R7 research and R25/R27 archives. The source hash is `a09c7289acd119a4d3832e0ae4a79a65904a2b798942966f1cbf2a56bd21f6b3`, matching the R6 pinned 900-qubit source. The R6 hybrid instruction-count improvement is not rescinded or rebuilt here.

## Exact new architecture

For an extension F/K, with tower basis e_i and x = sum_i x_i e_i,

    Tr_F/K(beta*x*y) = sum_i x_i Tr_F/K(beta*e_i*y).

The left and right maps are binary-linear; each K product uses a certified bilinear tensor. A k-dimensional output row space is a weighted subfield trace exactly when its trace-dual coefficient space is beta*K. Discover the weight via the nondegenerate absolute-trace pairing, verify the Frobenius fixed subspace, and rebase to requested rows. This detects a whole row space, not just individual output bits.

For the actual 24-bit field tensor, source rank 99 and full independent interface width 72:

| Required output projection | Local qubits | CCX |
|---|---:|---:|
| Full product (baseline) | 72 | 99 |
| 12-bit weighted trace | 60 | 84 |
| 8-bit weighted trace | 56 | 81 |
| 6-bit weighted trace | 54 | 60 |
| 4-bit weighted trace | 52 | 54 |
| 3-bit weighted trace | 51 | 48 |
| 2-bit weighted trace | 50 | 36 |
| Scalar trace accumulator | 49 | 24 |
| Scalar trace phase only | 48 | 0 (24 CZ) |

The scalar phase is exact on arbitrary superpositions: it is diagonal with a bilinear sign polynomial, not a reconstruction of the full product. Compiled parity-basis circuits restore both input banks; no scratch. Independent ANF verifies all output coordinates and phase. A clean-product measurement-uncompute circuit has zero CCX and fresh classical outcomes: HMR supplies a phase polynomial and conditioned CZ cancels it for every measurement outcome. The target **must** equal the product on the incoming legal subspace. This is not a dirty-target replacement. The 24-bit full-product cleanup proof uses 24 HMR, 1,218 conditioned CZ and 4,472 CX; it is a separate local contract, not a net cost claim for the whole decoder.

## Actual-source results and admission

- Re-extracted and independently validated 283 actual multipliers: 208 GF(2^24) and 75 GF(2^12). 130,608 basis pairs per projected-arithmetic verification pass. GF(2^12) half-trace: 30 CCX and 30 local qubits, versus 42 CCX and 36 full-interface qubits.
- 156 natural half-register matches (68 normalized first half, 68 normalized second half, 20 post-tail aligned) across 69 degree-24 blocks. All matching compiled accumulators passed arbitrary-input ANF. No natural half-register match for degree 12 in this screen.
- Source scan screened 20,205,133 commuting CCX pairings with bounded affine transport and 128 tracked updates. Zero admissible fusion proposals; positive and negative synthetic controls passed.
- Exact guard-relative arity scan checked 317,271 costed gates; 64 known zero-effect gates (same count as R6), zero arity reductions. The additional factor-absorption optimization performed 192,711 safe algebraic simplifications; no new costed gate reduction.
- For clean-product eligibility, inverse affine tail reconstructs each normalized output coordinate at the actual source boundary. 5,892 exact zero probes on all 283 blocks proved none zero. Independent value-only replay on three saved official-distribution sample packs, 64 shots each, also found no all-zero target coordinate. This is a falsification result, not a proof over all legal inputs.
- MAG experiment-design transfer supplies explicit omitted-information counterexamples. On the actual GF24 tensor, a rank-12 weighted projection (beta=7) loses nonzero output 164352 at left basis 8, right mask 8388612; the projected result equals the zero-right-operand experiment. Cost 2 is optimal within the single-left-basis / minimum-right-Hamming-weight probe family. No full-field replacement is admitted on this evidence.
- 14 new regression tests pass. Lean Boolean cleanup identities generated; local Lean unavailable, kernel verification outstanding. Prior 48-test suite was not rerun in the restored workspace.

## Remaining acceptance

A projected local interface is not a global qubit allocation. Nothing here proves that a retained half is the only downstream observable or that the other half can be discarded. The full decoder remains 900 qubits; no new full-circuit score was measured, and the reported 33.94667 aggregate remains unsuperseded. Official verifier/Kickmix binaries and competition input packages were not recovered; no official rerun. The inverse-sqrt and chemistry candidates remain unchanged. Preserve current submission and stage until a demonstrably better, fully equivalent candidate is verified.

Next: trace actual consumer row spaces through compute/use/uncompute intervals; search jointly for an omitted half used solely in phase or a provably clean projected register; prove phase and restoration on the actual trajectory, then allocate globally. Do not equate 12 local qubits saved with 888 whole-circuit qubits. Continue full-output rank research below 99/42 and kernel-check the Lean proof.

## Reproduction

Set PYTHONPATH to axiom-gtc/src, non-neural-program-search/src, science and mag-grav. Extract the authorized R4 source as r2/dqi-optimized.kmb and R7 source extraction helpers into r7. Recover the R25 sample packs in r19 for replay. Neither competition data nor binaries are included.

1. `python scripts/research/omega_trace_study.py /path/to/quantum trace.json`.
2. `python scripts/research/omega_trace_boundary_probes.py /path/to/quantum probes.tsv`.
3. Build science/apedp_dyn/omega_exact_arity.cpp and scripts/native/omega_affine_fusion.cpp with g++ -O3 -std=c++17. Run the arity checker on the pinned source with probes.tsv as second argument; P rows report exact guarded zero proofs. Run fusion with source and proposal output.
4. Build scripts/native/omega_trace_probe_samples.cpp; run with source, sample bin, probes.tsv, seed (4813, 91241, 145721). Counts report active shots whose normalized output bit is one; not a phase simulator.
5. `python tests/test_omega_trace_projection.py` and `python tests/test_omega_native_screen.py` from axiom-loop (sibling repositories available). Tests include corrupted phase/terms and positive/negative native controls.
6. Run Lean on science/proofs/OmegaR7TraceCleanup.lean with the pinned toolchain when available. Proof source alone is not kernel certification.

Evidence: docs/evidence/omega-r7-trace-summary.json.
