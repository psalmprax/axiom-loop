# R41 — source-level reciprocal retirement

## Scope and provenance

The frozen preferred R39 actual 900-qubit KMB has SHA-256 `85580d99b0d71753e4a07f346e532c00eee9e886ff7943755fc2df0b12872af7`. No changes were made to this binary or the official submission. Its original higher-level generation source was not found in inspected LOOP and APEDP checkouts or the R10 complete-decoder archive. DQI-R17's available generator (`r17/build.py`) emits an independent 7,617-addressed-qubit normalized Berlekamp–Massey construction; DQI-R20 is a set of 888-wide nonlinear core slices, not a complete decoder.

A separate public Apache-2.0 reference source was recovered from the pinned [Matt Liston generator dataset](https://www.kaggle.com/datasets/mliston/vqcc-milestone-generators-32-30740), archive SHA-256 `9fe082e0d22e3b95b802b0c0ba548c6798ebd869cff503446af2fb82ea11148e`. Its README describes a distinct 889-qubit decoder with SHA `3c03fa53dd86be8e2ea3caa5d37597d371bc49426605a57a6ae8d31adc3c2ef3`. Those are external reported metrics, not a new AXIOM result. The public source lineage includes Syed Asad Ali's v12 DQI decoder (Apache-2.0). The exact source files studied were:

| File | SHA-256 |
|---|---|
| `tools/dqi_pair_v12/endnode.py` | `2a28bc0c7681f8b430e55343f7c199ccde243f45d97259abcdb99cdca1aa5114` |
| `controller_work/night_schedule/compact_inverse22.py` | `53713d9b3e1ef8c34195ba3613e68411cf650e6bc3a1007a2f732a995802b326` |
| `controller_work/night_c27/arithmetic/phase_inverse12.py` | `5d803160a953d9156b7c2cfd6a9afc791dbb27d24d4b6745e294e31b6b68a3c2` |

## Architectural change (proposed source-level F4 adapter)

The published `SeqEnd.forward` endnode calculates `T=1/U`, scales four disjoint words by `T`, and immediately corrects each old-word X-measurement phase using the stored `U`. It then X-measures `U` and corrects that phase using `T`. There are no later uses of `U` in that block. Scaling requires the 12-bit temporary while the reciprocal `U` remains live, giving 24 local clean helpers relative to retained input words. The block's compact inversion requires 22 helpers, so it is not the previous local peak.

Instead:

1. Retire `U` immediately and settle its inverse-phase debt from `T`.
2. Scale all four disjoint words by `T`; retain their classical HMR outcomes rather than the old quantum reciprocal.
3. Once all scale temporaries are released, regenerate `U=1/T` with the compact inverse.
4. Pay the four pending phases; retire `U` again and independently settle the new HMR debt.

The proposed adapter is `emit_retired_scale_block` in `axiom_loop/research/axiom_r41_reciprocal_retirement.py`. It expects the published primitive contracts and checks 12-wire disjointness. It does not import, alter or build the external decoder.

### Exact branch argument

For nonzero `T` in GF(4096), let `v_i=T w_i`, `U=T^-1`. Old-word X-measurement mask `m_i` supplies phase `(-1)^(m_i·w_i)`. The later debt correction is `(-1)^(m_i·(v_i U))`, the same phase since `v_i U=w_i`. The two independent reciprocal X-measurements have masks `r,r'`; each is corrected by `(-1)^(r·inv(T))` or `(-1)^(r'·inv(T))`. Thus every uniform measurement branch yields the same unitary action on arbitrary coherent superpositions in the nonzero multiplier subspace, modulo the normalized measurement-branch amplitude. Deferral is legal because the four words are disjoint and neither `T` nor previously scaled words are changed during the other scales. The zero-multiplier negative control is rejected. This is a local algebraic proof, conditional on the source's nonzero multiplier invariant and primitive implementations, not a native full circuit simulator receipt.

| Local metric | Original F4 | Proposed F4 |
|---|---:|---:|
| Peak clean helpers | 24 | 22 |
| Additional static T-like count | 0 | 92 |
| Additional HMR word bits | 0 | 12 |
| Additional peak classical mask bits | 0 | 36 |

The helper estimates derive from published contracts: `compact_inverse_twelve` uses at most22 extra qubits and 65 static T-like operations; `phase_inverse_twelve_polynomial` uses at most12 helpers and 27 static T-like operations; `xor_product` and `phase_product` themselves use in-place parity pivots and do not allocate quantum helper words. Extra inverse/phase work is a real cost, not a speed improvement. A different peak elsewhere in the full public generator can dominate the local reduction. In particular its separate retained-gauge and 888-wide extraction/lending constraints prevent treating this as evidence of a globally narrower decoder.

## Validation

`PYTHONPATH=. python tests/test_axiom_r41_reciprocal_retirement.py` passes four tests: 589,680 basis-value/mask checks covering all 4,095 nonzero field multipliers in the actual 0x1053 polynomial basis; 12,288 exhaustive GF(4) two-word measurement branches; rejection of a zero multiplier; adapter operation order and aliased-register rejection. Bilinearity extends the basis-mask checks to arbitrary local values/masks; source phase allocation and all native gates have not been independently replayed. The receipt is `runs/axiom_r41/reciprocal_retirement.json`.

No certified full decoder width reduction. The native source-pinned official runtime was unavailable in the checkout (expected binary SHA `c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e`). A full rebuild and native replay remain outstanding; external 889Q is not AXIOM R41. R39 stays preferred.
