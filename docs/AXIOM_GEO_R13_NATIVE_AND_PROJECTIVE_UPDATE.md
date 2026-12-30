# R13 continuation — native arithmetic improvement and constructive projective solver

This update supersedes the earlier *negative integration* observation in AXIOM_GEO_R13_RESIDUAL_CHART.md. It does not supersede R39+ on the score metric or claim to fix the rare native phase/restoration errors.

## 1. Complete native circuit: admitted arithmetic-only improvement

The first full xform rebuild was byte identical to R12++ despite the local callback improvements. The independent engineer traced the cause: chain_hook.py was symlinked from the copied parent repository; Path(__file__).resolve().parent loaded the parent's unpatched emit_source.py, not the patched nested fixed_input copy. The isolated build now patches the actual resolved source and counts live calls.

The global-safe addition replaces only exact canonical rank42 multiplication accumulation (phase-free signed permutation), guarded by matching tensor, independent 144 basis checks, disjoint 12/12/12 words and native builder identity. Phase kernels, indexed terms, coupled tensor fusions, HMR and debt providers are left unchanged. Local 65,536 signed shots against an independent oracle pass; noncanonical and shape controls retain their old implementation.

| Complete build | Q | Static T-like | Active mean T-like (4096) | Literal operations | Matched score |
|---|---:|---:|---:|---:|---:|
| R12++ |889|334768|334240.0224609375|58,344,486|788449095741.254|
| R13 xform actual |889|334768|334240.0224609375|58,033,976|788449095741.254|
| **R13 global-safe** |889|334768|334240.0224609375|**57,372,776**|788449095741.254|

Reduction: **971,710 native instructions (1.6655%)**, including 661,200 from 2,850 actual canonical multiplication calls ×232 fewer CNOT each. Xform96 actual calls select 48 weighted-term,20 naive-term,28 naive-rolling charts; CX987966/SW4424/CCX33600, vs actual original CX1295586/SW7314/CCX33600. This is measured in the full emitted KMB, not estimated from local tests. Matched aggregate executed CNOTs 136,547,626,143→132,663,389,009 over4096 shots (−2.8446%). Scoped streaming reaction depth 39,540 for all three builds with verified INFO_TAG handling; not the official full CLI depth.

Native global-safe raw SHA256 `b6ca3f634ee4778a2f9326064b5b1cf6ab92c74f2054e74f732473bf421249b6`, 486,262,847 bytes. Gzip -n -3 SHA256 `fa83aad4067b391a8aba72b64c502dde7e51f1d737c92a1c39a808b62d492226`, 59,794,313 bytes; same-compression R12++ is60,040,243 bytes. Saved binary filename AXIOM-GEO-R13-889Q-Arithmetic.kmb.gz. Xform-only raw SHA `edf194f664eb8061519437459cb5b766e9601f9b12280516adc33750c3fdd950`.

### Complete-circuit tests

Global-safe standard/focused panels: matched4096/4096, frozen192/192, expanded1152/1152, targeted32/32, **5472/5472 pass**, zero value, scratch and phase failures. The same 328 high-zero-Y0, 2160 independent phase and 240 multi-pivot native panels reproduce baseline on every individual row (16,192,131 raw phase errors respectively; multi-pivot includes40 value errors). The fresh independent2160-shot panel at seed30130301 also matches R12++ exactly (180 phase errors,0 value errors). These are required negative results and no regression, not correction. R39+ score762519716997.319 remains better. No competition submission, hosted CI or physical fault tolerance claim.

## 2. A constructive static projective algorithm instead of general elimination

The original residual-algebra solution in the companion report is mathematically exact but dense. The independent direct common-modulus local-jet compiler realizes normal steps and saturated zero-double blocks using local congruences, not solving for a known locator or scanning truth. **352/352** words reconstruct exact reduced locator/evaluator, including 64 saturation blocks and272 early stops. Dynamic paired-history encoding uses the guaranteed zero head after selecting an alternate nonzero pivot: 344 paired index records across28 cases, 352/352 exact, index/parser stored in known-zero head payload. Normalized one-jet variant passes136/136, peak70 F12 words plus19 orientation bits before chosen-node history.

A static-order variant removes dynamic selection entirely. Maintain coprime A=N,B=D and opposite parity degree limits α,β, initially34,35. For each predetermined q, reduce larger-bound polynomial by subtracting h times the other and exact dividing q, if other unit. Otherwise the smaller polynomial has zero residue and can itself divide by q with h=0. Either branch reduces one degree bound by2, preserves opposite parity, and consumes one finite slot. At end α+β=1, or negative bound yields zero polynomial and other constant. Two homogeneous Laurent terms determine residual pair; reverse exact recurrence restores full locator. Exact **352/352** (4,896 A reductions,4,896 B reductions,2,992 fallback zeros,272 early stops), nominal70 field words+35 active orientation/history bits.

Reusable local normalized site update: one canonical ring value A and orientation s with s=1 only for reciprocal nonunit. For ordinary transform F'=(1/F+h)/q in ring F[z]/p^m, m≤2, unselected q unit: if s=0,A unit, A'=q⁻¹(A⁻¹+h),s'=0; if s=0,A nonunit, A'=qA,s'=1 because A²=0; if s=1, A'=q⁻¹(A+h),s'=0. Reverse uses new s, and unit predicate of B=qA'+h. Exact normal and reciprocal normalized charts preserve information without a second full local numerator/denominator word.

Actual emitted native local components:
- GF24 m1: 73 total Q (49 live +24 scratch),318 forward/636 roundtrip T, 65,536 signed shots across two arms; phase-deferred paired roundtrip548T,32,768 additional shots.
- Dual jet m2:122Q (97 live +25 scratch),864/1736 original,752/1504 improved controlled-linear chart, paired return further1175T; all tested signed native lanes exact. Independent literal checker tests24,576 additional component shots, and6,144 on the improved paired m2; zero value/scratch/phase errors.
- The controlled-linear HMR identity t=(L+I)y, y'=y+s t, t=(L+I)y'+s(L+L⁻¹)y' enables exact phase payback with24 static T-like plus24 classically selected CZ for controlled q² scaling, independent of matrix density.
- Normalized selector-packed derivative chart: 459T roundtrip at live865/peak889,2048 signed checks plus2048 negative controls rejecting wrong kernel branch. It encodes an alternate normalized coordinate, not physical root value; whole-decoder latency savings have not been established.

### Reversible flag compression and nominal width progress

Each retired fixed-order history record can be represented as finite head h (24 bits) plus fallback tag f, where fallback entails h=0; unlike an absolute target bit, this tag permits the codec. Target direction reconstructs by replaying the degree-bound process, not by reading the final degree difference alone. After the head has updated all remaining sites, it need not be accessed until reverse synthesis. Use reversible controlled swaps to move zero head to last payload if any exception; markers and prefix OR history occupy that known-zero payload; final tag accumulates OR and clears other flag bits. The literal reversible circuit uses no extra scratch or logical measurement. Independent 12-head native codec covers all4096 tag patterns ×3 payloads (12,288 forward +12,288 roundtrip), releases11 flag bits,286T forward/572T roundtrip; arbitrary signed mask expected phases all exact. Pair variant four flag patterns,4096 each forward/roundtrip,26T/52T, releases1 flag.

Immediate group-of-two packing after every retired pair yields peak20 active orientation/history flags (rather than35) in deterministic static 34-slot order: 70×12+20+25=**885 nominal bits**, including the measured largest normalized local arithmetic scratch. This is a more useful resource path than a giant mixed-radix encoding; leaves four nominal bits before coherent degree/gap tracking, selection flags, early stop, routing, phase and normalization integration. It is not a complete native 885Q decoder nor a proof that all unpriced lifetimes fit. The full static coherent algorithm and its CCX price remain outstanding.

## 3. Alternative first-pivot cover and bounded native building blocks

The strengthened sparse trinomial t^30+t^5+1 splits into exactly30 distinct nonzero F roots (exhaustive4095 evaluation). Vanishing there with pivot polynomials A,B of degree≤32 and missing t31 forces A,B=T(t)(a t²+b); coefficient j8..29 zero implies 44 consecutive moments S19..62 vanish, impossible for nonzero support≤35. Combined independent lower bound18, **18≤minimum fixed scale cover≤30**, not proof of optimality. Separate 14 sparse trinomial families degrees26..29 with sufficiently long gaps found no smaller splitting candidate.

Lowest-cost order3 scale c70 covers all444 archived zero-Y0 targets at first pivot, but exact legal weight5 simultaneous-zero witness defeats the 2-chart candidate; a weight7 witness defeats all3 order3 charts. Controlled transvection scaling verified all4095 constants and4096 inputs; sparse alignment reduces single-direction whole-syndrome scale op count11938→5164,564 T-like,841Q. Full coherent 2-chart prefix/return primitive tests713 syndrome rows, selector true445:887Q,587/1174T, no error. Scan mask selector16,384 native shots passes. A selector retained through the original 889Q decoder would produce890Q unless a live bit is reclaimed; full branch transport and composition are a separate integration effort. A bounded two-chart challenger cannot replace the universal projective solution.

## 4. Reproduction

Evidence archives include current build wrappers, actual live call counts, raw artifact hashes, exact word-model scripts, native component scripts/selected KMBs, independent stress receipts and negative controls. Original kit and official verifier pins are unchanged. Recombine segmented ZIPs using their manifest and verify the SHA before extracting. Use existing R12 source wrapper with fixed_loader_trial.py and xform_isotopy_fragment.py, plus global_hook.py via the optional --global-isotopy flag. Review standalone component script imports relative to the restored kit and exact pinned simulator. The existing stage-targeted PR is updated, no new PR or competition submission.
