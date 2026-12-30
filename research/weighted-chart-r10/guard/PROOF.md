# R10 decoder track — division-free two-pivot guard and strict last-pivot terminal chart

**Status:** exact native components with phase-sensitive actual simulator tests and independent symbolic checks. Neither is inserted into a complete native decoder; R39+ remains the complete-score reference. R13 baseline actual profile (pinned hash) confirms 90,972 T-like at `held/emit_key_prefix`, 106,923 at `held/emit_key_closing`, 334,768 total. Simply recomputing the original full key stages as a guard is not a competitive solution.

## 1. Division-free two-pivot predicate (actual syndrome input)

Let GF(4096) use polynomial modulus `0x1053`. Use two distinct quadratics q0=z²+z+k0 and q1=z²+z+k1. The R13 key polynomial G, computed linearly from all 70 syndrome words, obeys N=G D mod U at legal input, and D is coprime to every irreducible q_j. Let G mod q0 = a+bz, G mod q1 = c+dz. First pivot is nonzero iff (a,b)≠(0,0). In q0, inverse of G is (a+b+bz)/ν, ν=a²+ab+k0 b². When first pivot is valid, the next numerator N1=(D+h0 N)/q0; since q0 is a unit at q1, N1 mod q1≠0 iff the polynomial

```
P1 = ν + (a+b+bz)(c+dz) mod q1
u = ν+(a+b)c+k1 b d
v = a d+b c
```

is nonzero. No field inversion is required. Four GF4096 products suffice: ab, (a+b)c, bd, a(c+d), with output weights respectively (1,0),(1,1),(k1,0),(0,1); squares and constant scales are linear. Exact rank42 terms supplied by the existing credited Apache-2.0 `field_tensor.py` source, independently checked on all144 field basis pairs. Native accumulator each rank term one CCX, 168 per P1 calculation; full computation and exact XOR cleanup both charged.

R9-style in-place rank48 coordinate preconditioning computes both residue words on existing syndrome wires, with exact restored inverse. No extra 48-bit copy. A 24-bit P1 target,22 ladder scratch,2 flags,1 selector =49 wires beyond840 data, total889. Guard retains one ladder until the second flag is erased; first ladder is rematerialized. Selector update is s ^= (1+z0)(1+z1). No measurement of syndrome or selector; HMR only on clean AND terms, followed by matched classical-outcome CZ and immediate bit reset. As before, phase correction restores signs for each measurement branch.

| Metric | Forward | Roundtrip |
|---|---:|---:|
| Q |889|889|
| CCX / T-like |405|810|
| Native instructions (including one explicit phase mask Z) |20,765|41,529|
| CX |20,010|40,020|
| HMR / corrected CZ / clear each |68|136|

**Actual test**: 149 legal words,512 exact arbitrary local-map controls (including128 deliberately singular second-pivot states; 128 zero first-pivot and128 P1 nonzero from G1=0),661 lanes×3 measurement seeds×2 modes=3,966. All selector (incl initially dirty arbitrary selector), value, scratch, classical mask, sign errors zero. Independently computed from true legal rational recurrence vs this formula. All 34 legal zero-second-head cases are correctly admitted by the two-pivot check; a stored head h=D/N can be zero without a pivot failure. This is a material negative result for the shortcut “all stored h nonzero.” Forty legal admitted rows nevertheless fail at a later pivot, explicitly retained. This is **not the all-order predicate**.

Independent checker confirms actual 48×840 literal residue map, exact rank48 coordinate transformation and inverse, 5,923 actual arithmetic instructions per P1 with168 CCX, linear controls on every quadratic product, all 1,177 independent degree≤2 Boolean inputs (zero,48 singles,1128 pairs), source restoration and exact arithmetic XOR inverse. Exact symbolic rematerialized AND identities verify all HMR branch payouts even when controls are erased then recreated. This is stronger than timestamp-only lifetime check, which conservatively rejects a rematerialized control. No incorrect accepted HMR branch.

## 2. Last-pivot fallback terminal chart (actual preterminal state interface)

The extension proof found a structural defect at weight35 after32 regular pivots: N=κ q16, κ≠0, D cubic or lower and D mod q16≠0, while standard final pivot N mod q16=0. Prior regularity must be established separately. Data prior to the last pivot consist of32 two-word heads (768 bits) and seven terminal words N0,N1,N2,D0,D1,D2,D3 (84 bits). Alternative chart packs (κ,D0,D1,D2,D3) with two known-zero words; no failed-pivot inversion necessary. The current native component is the strict compressed branch boundary, not the complete normal final division or alternative downstream terminal consumer.

Set k=q16[0]=3104. Exact invertible coordinate map r0=N0+k N2, r1=N1+N2, κ=N2. D residue s0=D0+kD2+kD3, s1=D1+D2+(1+k)D3, also from public q16. Native guard toggles selector if r0=r1=0, κ≠0 and (s0,s1)≠(0,0). This is strict even on arbitrary terminal payloads. D is restored before packing; on both branches use the same fixed output order `[κ,D0,D1,D2,D3,r0,r1]`. On defect branch r0=r1=0 exactly, hence last two words clean. Normal branch retains arbitrary nonzero residual coordinate payload and can invert to original N,D; do not treat these as already normal final output h,N',D'. Explicit six 12-bit SWAP permutations are charged (72 SWAP each direction); downstream may choose static wire aliases only after integration proof.

Three zero tests, one auxiliary AND and matched HMR/CZ clear use22 ladder scratch+3 flags+1 temporary, plus1 retained selector. 852 retained input data wires +27 additional =879Q. Native strict branch does not consume any history bits. No hidden live qubits; the 10-qubit slack relative to889 is local only. Exact guard identity is a(1+kflag)(1+dflag)=a+a*kflag+a*dflag+a*kflag*dflag, where a is zero(N residue). The auxiliary and all three root flags are erased in valid rematerialized contexts, not measured as data.

| Metric | Forward | Roundtrip |
|---|---:|---:|
| Q |879|879|
| CCX / T-like |93|186|
| Native instructions with85 explicit phase mask Z |1,163|2,241|
| CX |451|902|
| HMR / corrected CZ / clear each |90|180|
| SWAP |72|144|

Fresh legal cases from `generate(10071603)`, 12 Frobenius powers weight34/35:982 actual mathematical preterminal states admitted after32 exact rational pivot steps, including220 true final-pivot defect cases; 50 earlier-pivot failures refused (not dropped from accounting). Each record preserves actual64 field-word head history and seven preterminal words; defect compression and exact polynomial reconstruction checked. 640 additional arbitrary terminal vectors in five 128-row bins: generic, valid defect, κ=0, D remainder=0, nonzero N remainder. Legal and arbitrary total1,622 per seed,3 seeds×2 modes=9,732 actual native signed lanes. Zero errors on all 768 history wires,84 terminal data wires, selector with random initial value, scratch, measurement bit,85 arbitrary classical phase-mask bits and signed phase. The emitted KMX was independently symbolically replayed across every input variable: exact packed linear data map, strict Boolean selector polynomial, fully restored inverse, and all 90/180 HMR controls rematerialized identically. Eight corruption controls across both components delete a real HMR correction or clear and are refused.

## 3. Boundaries and next integration

The all-order guard still requires coherent generation of later pivot residues, not just reducing a Boolean flag. R13's existing lazy projective method is not integrated; straight duplicated key stages are prohibitively costly. More fundamentally, the structural last-pivot defect cannot be fixed by searching scaled/Frobenius charts alone. This terminal component gives exact compact failure branch entry, not a fully compiled consumer. Need normal final step (`h=D/N mod q` only on regular branch), alternate terminal evaluation from κ,D, merge of both output interfaces, physical history+selector lifetime and phase adapter, and end-to-end restoration. R13 and R39+ remain unchanged. No promotion, official score gain, or competition submission.

## Reproduction and evidence

Python3.13, original hash-pinned Kickmix and verifier. `PYTHONPATH` includes original contest/kickmix and contest/verifiers, prior decoder directories `shtuka-r6-transfer/decoder`, `shtuka-r7/decoder`, `shtuka-r8/decoder`, `shtuka-r9/decoder` plus this directory. Run `python3.13 two_pivot_guard.py <out>`, `python3.13 terminal_branch.py <out>`, `python3.13 verify_components.py <out>`. `two-pivot-certificate.json` seed-frozen rank48 matrix and rank42 tensor may be replayed via existing file or rebuilt by removing it. All native KMX, exact proof receipts, legal vectors and full actual R13 profile included. `r13-evidence/` contains recovered prior repo evidence copies for analysis, not new output; exclude from R10 package if desired. All new top-level component artifacts hash-bound in SHA256SUMS.
