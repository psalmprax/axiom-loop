# Narrow-decoder Frobenius transfer: exact external covariance, falsified internal rescue

Actual project source: frozen AXIOM-GEO-R13-889Q-Arithmetic SHA256 b6ca3f634ee4778a2f9326064b5b1cf6ab92c74f2054e74f732473bf421249b6, 889 qubits, 57,372,776 instructions, 334,768 static Toffoli-like gates. Simulator and verifier hashes pinned in chart.py and chart-receipt.json. No new 885Q artifact tested in this track, no modification to native circuit.

## Exact theorem and finite domain

Let K = GF(2^12) in the actual project's bit-polynomial basis (modulus 0x1053), primitive α=2 and ordinal position j ∈ Z/(4095). Input errors e_j ∈ K; syndrome S_i = Σ_j e_j α^(ij), i=1,…,70. Classical mask β_j is a 12-bit vector and required phase is binary dot-product Φ = Σ_j <e_j,β_j> (mod 2), not the trace pairing in an arbitrary basis.

For each k=0,…,11, F_k(x)=x^(2^k) is an invertible linear bit map and field automorphism; define permutation π_k(j)=2^k j mod 4095 and transformed error e'_(π_k(j))=F_k(e_j). Since F_k preserves field sum/product, S'_i=F_k(S_i). For signed phase preserve the dual mask by β'_(π_k(j))=(F_k^-1)^T β_j. The bit-dot identity is immediate:
\[
\langle F_k e_j,(F_k^{-1})^T\beta_j\rangle=e_j^TF_k^T(F_k^{-1})^T\beta_j=e_j^T\beta_j.
\]
Thus Φ'=Φ for every legal word, with support size preserved, and all input/output restoration equations must use the transformed coordinates or explicitly undo them. π_k is bijective because gcd(2,4095)=1. This is a true semantic chart conjugation, not an assurance that the fixed solver behaves correctly in the new chart.

The single-site finite-domain cardinality is 4095 nonzero support positions × 4095 nonzero amplitudes × 4096 masks = **68,685,926,400** distinct legal typed tuples per chart. Including chart as an independently supplied transformation parameter gives **137,371,852,800** for two distinct charts and **824,231,116,800** for all12. If one counts zero amplitudes as labelled algebraic tuples, all12 have 824,432,394,240, but such labels do not represent distinct legal weight-one words and are not included in the legal domain. Exact proof analytically covers the whole legal domain; actual executions are listed separately below. Multiple-site words follow by linearity, no inflated combinatorial full-decoder count.

Independent field multiply and all 4095 powers exactly match official field table. Direct basis checking uses every 4096 input vector against 12 dual basis masks for each chart (589,824 literal checks); by linearity this proves all masks, without claiming their exhaustive literal traversal. All pass. Incorrectly applying F_k rather than inverse transpose to mask gives 270,336 actual disagreements on this basis panel, an explicit negative control. For every actual native chart shot, independently reconstruct the entire 70-element syndrome from transformed support/amplitudes by polynomial multiplication and the phase from transformed masks; all 7,272 reconstructed input lanes match their required semantics.

## Fixed key geometry cannot simply be assumed covariant

Archived actual stress generator q_j(z)=z²+z+(2048 xor 2j xor (2j)²), j=0..16, with q0 single and q1..q16 double. q_j's transformed coefficients under nonidentity F_k have **zero intersection** with the original 17 constant coefficients for every k=1..11 (factor_audit.py, factor-audit.json). Hence replacing only the external chart does not carry the original factor schedule to itself under any nontrivial Frobenius. A key-pivot success theorem would require joint conjugation of the internal polynomial schedule and all quotient-ring operations, or a separately proved chart-selection method; correct external linear transport is insufficient. This is evidence against an unsupported fixed-factor invariance assertion, not a proof that nonidentity charts always fail.

## Actual frozen native replay

Original 570-lane archived legal mixed-weight adversarial panel hash feda2c581a0443f4f2de2c90d53dd388b817c8331fe3a4351dfff9f56766b523, all12 chart variants, one fixed simulator seed. Independent fresh216 legal words (balanced weights0..35, masks varied random/single/zero) with preselected k0 and k1, same simulator seed across pair. Actual **7,272 native shots**:
- Frozen k0:45 union errors,36 value,23 raw phase,9 phase-only.
- Frozen k1..10:48 union,48 value,0 phase-only, raw phase varies; each repairs4 old union failures but introduces7 previously passing union errors and 12 new value failures, repairs0 old value failures.
- Frozen k11:45 union,36 value,25 raw phase,9 phase-only. Exchanges12 old/new union, same counts but different failing lanes, and 12 new/12 repaired value failures. Native active T175,876,001 versus base175,698,923 before any wrapper overhead.
- All12 charts share33 invariant union errors including24 persistent value errors. No simple fixed chart can remove these across this frozen panel.
- Fresh random216: k0 and k1 both zero value/phase/mask/ancilla errors; native active T65,913,077 vs65,913,044. Random panel alone misses known adversarial traps and cannot offset regression.
- All 14 replays zero mask-restoration errors. Exact failure indices, ancillary errors, receipts, hashes and timing in chart-receipt.json and summary.json.

This is host-side transformed-input replay of actual complete frozen circuit, not a compiled coherent chart wrapper. Conditional chart selection based on observed failures would leak oracle information and require reversible selection, explicit cost and liveness proof. A fixed chart wrapper can in principle avoid adding qubits using in-place reversible binary linear transformation and site-address permutation, but needs actual ABI-compatible signed native synthesis and full-equivalence test. No such new candidate here. No nonidentity chart admitted for this 889Q decoder; preserve incumbent. No 885Q result, general physical circuit advantage, competition score, or proof of the absolute-shtuka conjecture follows.
