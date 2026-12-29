# R51 — measured arithmetic frontier and phase-aware reset

**Decision: R39+ remains the score benchmark.** R51 is a targeted structural investigation, not a new AXIOM decoder that beats it. All existing benchmarks, branches and competition submissions remain frozen except the consolidated research PR. The experiments deliberately distinguish exact local algebra from a full-circuit score.

## 1. Find the real cost, not the next cosmetic optimization

The R50 public 889Q decoder was rebuilt at its fixed archive hash `9fe082e0d22e3b95b802b0c0ba548c6798ebd869cff503446af2fb82ea11148e` from [Matt Liston's public generator kit](https://www.kaggle.com/datasets/mliston/vqcc-milestone-generators-32-30740), whose underlying arithmetic and derivative/confluent generator are credited to Syed Asad Ali and the other authors documented in the kit's Apache-2.0 NOTICE. R51 added only 352 INFO_TAG stage markers to the raw intermediate. Removing tags exactly reproduced R50 raw SHA `e5f9cc1169db6630ca9d4210302a50808b1b280ae5707c62fe9a260ae1191a4f`; static T is unchanged at 333,740. The actual tagged builder completed in 180.4 seconds. The profiler counts the exclusive operation ranges so nested costs are not double-counted:

| Stage | Static Toffoli-like gates | Share |
|---|---:|---:|
| Key extraction |90,647|27.16%|
| Key return |106,143|31.80%|
| Rational finish, all descendants |92,664|27.77%|
| Root phase scan |44,286|13.27%|
| Total |333,740|100%|

Key extraction and return are 196,790 gates (58.96%). A reduction of ~9,990 **active** gates is needed on the R50 final 889Q benchmark, equivalent to about 5.08% of the profiled key's static cost if the cuts are active. A local cost count must not be blindly deducted from the actual active score. The 96 `xform` calls account for 33,600 static gates, and final rational arithmetic is also a worthwhile target. The detailed exact counts and per-mark records live in `docs/evidence/axiom-r51/profile.json`.

## 2. More aggressive exact tensor searches

| Research track | Fixed input / scope | Verified result |
|---|---|---|
| GF4096 multiplication | 42-term symmetric tensor, all 4,095 nonzero parity directions | 49 rank-one directions inside the 42-dimensional span; all 4,046 outside quotient classes are singletons; no one-direction escape |
| Two new quotient directions | All 2,072 three-element dependencies | 29,218 exact coefficient candidates, minimum 42 in every admitted span |
| Three new directions, single four-element circuit | 8,183,035 sorted pair records; 266,476 four-circuits, 216,300 unique coordinate masks | 4,595,234 exact coefficient candidates; all retain minimum 42 in this one-common-weight family |
| Shared-scalar dual multiplication over GF8 | 20 million rank-preserving annealing mutations | 12 terms remains best |
| Shared-scalar dual multiplication over GF16 | 20 million rank-preserving annealing mutations | 18 terms remains best |
| Public paired GF4096 product `(ab, ab²)` | 300 span completions / 28,800 basis trials, starting at rank 62 | 62 remains best; all 144 field basis pairs checked |
| 8-input quadratic joint B/C generator | 34,464 support constructions; 10,795 decomposable alternating directions | 13 gates remains best; 256 inputs independently checked |
| GF64 inverse final reassembly | Exhaustive 49,149 norm-factor products, then 65,535 arbitrary scaffold left parities, exact linear right kernels | No additional product lying completely inside target quotient |
| GF64 inverse fixed-frame escape | All seven two-dimensional subframes of incumbent residual and all 65,535 left parities each | All seven give rank-six feasible product spans but fail to span the six inverse outputs modulo scaffold; 9-gate reassembly retained |
| GF64 inverse with raw norm products retained | 131,071 parities, +1 scaffold signal with no extra AND cost | No direct target reduction; not promoted |

These are exact mathematical refusals in the specified search spaces or bounded heuristic comparisons (the shared-scalar and paired-tensor searches). They are not a proof of global optimal bilinear or multiplicative complexity. The two-direction GF4096 analysis is stronger than repeating random tensor factorizations: because every nonzero quotient class is a singleton, an extension of dimension two can contribute only a triple; its output masks must coincide. For any common output mask, the seven internal local dependencies can be minimized independently by choosing the most frequent mask in each seven-direction block. Only pairwise XOR equality events can improve the count, so the coefficient candidate list is exact. The four-cycle extension covers one common coefficient, not arbitrary coupled multi-cycle solutions.

## 3. New affine-result measurement reset: actual gate-level transfer

For unguarded or guarded CCX on computational-basis values, if the *post-gate* target satisfies an exact relation `t XOR a*b = f(other)`, where f is a materialized affine combination, replace the CCX with HMR(t,m), conditional CZ(a,b), conditional linear phase for f (including NEG for a constant), then prepare f into the reset target. HMR phase is m*t; paying m*(a*b) XOR m*f cancels it exactly. The identity preserves phase and coherent restoration for every admitted branch. Any original classical guard is preserved, including direct single-op guards translated to balanced nested scopes. No sample-derived equalities or postselection are used.

The R51 scanner extends the R50 symbolic algebra from representing the nonlinear product itself to representing the required **post-gate target**. A separate stable variant interns all exact costed-product operands across ordinary cache eviction, and a guarded variant additionally checks branchwise constant outcomes. The emitter validates source opcode and operands, maintains column lengths, and exactly rereads every emitted byte. Original Kickmix regression checks a nontrivial affine target and both enabled/disabled guard branches over 64 lanes: unguarded active count 128→64, guarded 96→64, with correct signed phase and all outputs.

Actual R39+ (SHA `521dec6766c39784bacb02aec59be4422d690435cc522aafb9a6683ba24f2707`):

- Ordinary scan of all 267,232 top-level unconditional CCX: 291 existing-product/result queries; no certificate.
- Stable cache scan: 321 result queries, 267,463 exact cached-product hits, 310,503 unique operand keys; no certificate.
- Guarded stable scan: 310,734 nonzero-abstract-guard CCX, 335 result queries; no certificate. Thus no new R39+ KMB was emitted and no score gain is claimed.

Actual external 889Q full intermediate: 281,926 unconditional top-level CCX; 592 result queries; **three proved substitutions** (two reset-to-zero, one reset-to-existing affine wire). A complete 889Q KMB was emitted, SHA `f97b5719f7c2168274f9e620c44887f18e5744d384ae165ebb61a7dd63b5890c`, 333,737 static gates rather than 333,740. Matched original verifier callbacks on 4,096 shots, seed 39004537, original R39+ salt and original official package: 0/0 value/phase errors, active 333,291.845947 vs parent 333,294.383789, local score 786,212,412,924.806 vs parent 786,218,399,518.078. This is a genuine small **2.537842 active-gate reduction** on a complete real circuit, not superior to the R50 public final or R39+. The same 192-case stress panel retains 80 restoration errors and zero phase-only errors; raw phase counts differ because the added HMR changes random-outcome ordering, and the stress-panel mean T increases slightly. This is not a full-domain correctness claim.

## 4. Wider public architecture experiment

The nominal 900Q cap experiment allowed the original generator's wider inverse branches in a copied source kit. Its actual reported width is 890, static T 333,346 (394 fewer than 889Q raw). The original reciprocal handoff callback reports 50 phase calls instead of the expected 49 and asserts at exit; all three scheduled payments were reported and none remained pending, but the assertion is a real contract discrepancy. Retain the immutable 889Q raw and final references. The wider tagged KMB SHA `6b40bbf0d328adff292e094498e5f5b9cff74811e75c65cd517848e44194e632` returned 0/0 value/phase errors in the 4,096-shot matched replay, 333,201.707031 active T and score 787,769,054,462.049; it is 0.19723% worse even than the 889Q raw parent, and 3.3113% worse than R39+. The 192-case stress panel retains 80 restoration errors and zero phase-only errors. A clean matched replay cannot silently cure the failed source-level assertion. This candidate is diagnostic and not promoted.

## 5. Next decisive implementation

The arithmetic stage profile shows that further local rank searches alone are insufficient. The next design should change the inner triangular confluent extraction traversal: compose blocks of the repeated joint `(n,d,e)` transfer, reuse common evaluations across later nodes and derive a space-efficient in-place representation of the paired numerator/derivative channels. A pure transfer-matrix model is not a resource proof: every coefficient/preparation, cleanup, and exceptional pivot must be included. A genuine challenger needs less than 323,248.017802 active T at 889Q and matched no added errors, or a separately justified wider score gain; it must also close low-weight exceptional cases. All existing source and official raw files remain unchanged.

## Reproduction and attribution

Scripts are `scripts/research/axiom_r51_*.py` and `scripts/native/axiom_r51_*.cpp`; execute C++ helpers with `g++ -O3 -std=c++17`. Numerical input witnesses for the 42/62-tensors and the inverse scaffolds are mathematical data extracted from the credited kit, not claimed AXIOM inventions. Independent direct field multiplication uses GF4096 polynomial 0x1053; binary truth tables include zero. The public builder wrapper verifies the exact kit archive SHA before applying the profile/wide instrumentation in a copy. The no-bubblewrap option was run inside the managed sandbox with cleared environment. Actual local simulator receipts are for the unmodified official callbacks and score formula rather than full unmodified CLI with reaction-depth calculation; no physical hardware or competition submission result is claimed. Full evidence is archived separately.
