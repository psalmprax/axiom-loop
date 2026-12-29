# R50 — architectural routes to a better complete decoder

**Decision: retain R39+ as the score benchmark.** R50 finds a more favorable independently rebuilt public narrow architecture to study, not a new AXIOM circuit that beats it. Neither the submission nor stage is changed by this experiment.

## Matched measurement

The raw R39+ KMB is SHA-256 `521dec6766c39784bacb02aec59be4422d690435cc522aafb9a6683ba24f2707`. The reference is the full intermediate KMB rebuilt from Matt Liston's [public milestone generator kit](https://www.kaggle.com/datasets/mliston/vqcc-milestone-generators-32-30740), archive SHA `9fe082e0d22e3b95b802b0c0ba548c6798ebd869cff503446af2fb82ea11148e`; generator authorship remains with its authors, including Syed Asad Ali. Rebuilt intermediate SHA `e5f9cc1169db6630ca9d4210302a50808b1b280ae5707c62fe9a260ae1191a4f`. The full rebuild finished in 456.9 seconds and the final retained member SHA `3c03fa53dd86be8e2ea3caa5d37597d371bc49426605a57a6ae8d31adc3c2ef3` matches the kit exactly. Both the intermediate and final are independently replayed. Official verifier and Kickmix SHA match the frozen R39+ receipt. All comparison arms use seed 39004537, 4096 shots in 2048-shot batches, salt `r39plus-matched-panel`, with the untouched official batch callbacks and score formula. Reaction-depth is omitted, so neither is a complete unmodified official CLI acceptance.

| Metric | R39+ | Public full intermediate | Public final (hash matched) |
|---|---:|---:|---:|
| Qubits | 900 | 889 | 889 |
| Static Toffoli-like gates | 317,207 | 333,740 | 333,684 |
| Mean active T | 315,394.687256 | 333,294.383789 | 333,237.557861 |
| Q²T | 255,469,696,677.246 | 263,409,550,690.556 | 263,364,639,966.523 |
| Matched score (lower better) | 762,519,716,997.319 | 786,218,399,518.078 | 786,084,351,084.839 |
| Value / phase errors (4096) | 0 / 0 | 0 / 0 | 0 / 0 |
| Literal instructions | 163,877,475 | 58,413,055 | 58,413,215 |
| Literal restoration failures, stratified 192-case panel | 90 | 80 | 80 |
| Phase-only errors, same stress panel | 1 | 0 | 0 |

The byte-identical public final is 3.09036% worse on the matched score but restores all ten additional cases of weights 16–17 on the same adversarial panel. Both violate full-domain correctness (R39+ misses weights 1–17; public final misses 1–15). The score panel is not representative of these intentionally oversampled low-weight cases. This result narrows the real research target: an 889Q implementation must use less than 323,248.017802 active T at the same confidence and error count, i.e. remove more than 9,989.540 mean active T from the public final (2.998%); alternatively at its same active T, integer width must be 875 or below. A public alternative being narrower and better on one stress panel is not evidence that it is universally superior or our invention.

## R39+ full-stream search

Six distinct conservative proof screens were implemented and run on the full 163,877,475-operation stream. Opaque products, bounded affine spans and forgotten symbols only hide potential identities; failure to prove a relation is not proof of mathematical independence or a universal width lower bound.

| Screen | Actual result |
|---|---|
| Typed classical/constant/zero occupancy | 2,123,553 positions in 4,766 ranges have no proved classical or constant coordinate; typed classical tracking adds no eligible cut over zero tracking |
| Independent affine row-space transport | 1,871,802 of those positions have no retained affine constraint (4,732 rank-zero ranges) |
| Deferred write-only prefixes + independent symbolic first-read query | 5,931 candidates; 355 affine proofs, 211 product proofs, 5,365 refused; certified prefixes cover only 61,587 positions and 36 whole gaps |
| Exact GL(2,F2) product-span / bounded distributive expansion | 317,207 costed gates scanned; 410 existing-product queries; 0 lower-arity proofs |
| Exact necessary classical guard factor | 317,207 costed gates scanned; 21,150 implications already present; 0 additional guard proofs |
| Exact repeated-product retention | 267,232 unconditional top-level CCX; 192 equal repeated products; zero uninterrupted, untouched clean host certificates |

Even hypothetically deferring all 5,931 write-only prefixes covers only 733,611 positions and 609 entire gaps, before considering cost, preservation of phase, and an actual allocator. A proved prefix is not an implemented rewrite. The no-affine-result measure is specific to the independent transport abstraction and does not prove that the underlying state has no nonlinear or untracked affine relation. No narrowed AXIOM binary or score gain is asserted. The same typed support scan on the public intermediate (including its explicit R resets) finds 8,513,107 positions without a certified classical/zero/constant coordinate. Simply porting a width-only allocator to that architecture is also not a complete solution.

## Independently implemented product-retention transfer

The public generator's retention concept inspired a separate exact implementation, replacing the discovery fingerprints with opaque symbolic equality and explicit untouched-zero-host intervals. `axiom_r50_product_retention.cpp` proposes only unconditional CCX pairs. The first CCX is redirected into a clean host and copied to the original target; the later CCX is replaced by CX from the host, measurement reset, and a classically conditioned CZ on the exactly equal product. This pays the relative-phase debt on all computational-basis branches. `axiom_r50_retain_emit.py` emits the new KMB, excludes overlapping endpoints and independently reads back all literal columns. The original simulator control preserves all inputs/scratch and phase on 64 lanes while reducing 128 active Toffoli-like gates to 64; a touched-host counterexample is rejected.

No uninterrupted host was found for R39+ (192 exact duplicate products). Every one of those 192 intervals crosses at least one cut with no certified zero wire, so even clean-host hopping cannot be certified by the current abstraction. This is not a theorem that no alternative representation or nonlinear relation can provide storage. The public intermediate is a positive control on a complete real circuit: 281,926 top-level unconditional CCX, 381 exact duplicate products and 37 host proposals; 36 disjoint pairs emitted. The intermediate becomes 333,704 static Toffoli-like gates, still 889Q, candidate SHA `22266435143ea9977003c5291fc17d83cc87d22bc8d3c5f8bf52c0e5ac36e43e`. Same 192-case stress panel: 80 restoration errors/0 phase-only errors, mean active T 316,666.682292 versus 316,699.588542 for its parent. On the matched 4,096-shot score panel, the exact-retention candidate again has 0/0 value/phase errors, active T 333,257.857178 (36.526611 less than parent), and score 786,132,235,768.267. This transfers a valid local optimization but cannot be treated as a new independent architecture, cannot close low-weight defects, and does not supersede the byte-identical public final (333,684 static).

## Next architectural target

The public generator's compact dual finish and coupled derivative tensor are useful ideas to test independently. Carry the numerator and derivative together rather than pay for a separate normalizer across the full extraction. In characteristic two, the Wronskian `N'D+ND'=(ND)'` has only even powers, so a square-root derivative channel can expose a reduced algebraic representation. This is a known identity and a candidate engineering route, not a new theorem or a measured speedup. The public builder already uses 69-anchor syndrome-character gauge elimination and a compact inverse scaffold; these are not independently invented by this R50 comparison. Avoid duplicating the R49 expensive all-weight fallback: insist on independent root/magnitude/phase restoration across all legal weights, and then compare paired original-library score receipts and the cost of the new architecture. A credible milestone is 889Q with fewer than 323,248 mean active T and no extra score-panel error, while eliminating the low-weight failures; no selected-only result qualifies.

## Reproduction

Compile the four native screens in `scripts/native` with `g++ -O3 -std=c++17`. The exact opaque symbol source is pinned to the user's APEDP repo `psalmprax/science`, commit `20cad21` (file `apedp_dyn/omega_exact_arity.cpp`, SHA `54db1099d657ef9be0f461d9c3d89921cd64105c1a3dac15edd3b6284b6de7cc`); its typed variant propagates classical flags through opaque nodes. Use `axiom_r50_classical_occupancy SOURCE WINDOWS`, derive zero-free intervals as complement of union of type-1 windows, then `axiom_r50_affine_rank_gaps SOURCE ZERO_GAPS OUTPUT`. `axiom_r40_deferred_prefix` takes type-1 windows (first three columns) and zero-free intervals; query first reads using `axiom_r40_global_relation` with the pinned file exposed as `omega_exact_arity.cpp`, with `distribute`. `axiom_r50_summarize.py` unions intervals and recomputes coverage from the archived TSVs. `axiom_r50_global_product_span SOURCE OUTPUT` and `axiom_r50_exact_guard_factor SOURCE OUTPUT` scan independently. These screens refuse unsupported opcodes; nonzero exit is not evidence.

Four independent small algebraic controls in `tests/test_axiom_r50_exact_screens.py` passed (product representation, factor entailment, typed propagation, affine projection). An additional original-Kickmix end-to-end retention control passed both positive and negative cases. The complete logs and matched reference receipts are in `docs/evidence/axiom-r50`; full TSV evidence is bundled separately. The public intermediate and final are reproduced via the kit's `rebuild.py` with the pinned original official inputs; the managed executor could not use nested bubblewrap, so its documented no-sandbox option ran inside our existing managed environment with cleared environment. No competition submission was made.
