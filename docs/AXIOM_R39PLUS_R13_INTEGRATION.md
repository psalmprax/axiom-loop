# AXIOM R13 transfer — integrated R39+ resource challenger

The actual frozen R39+ binary is the reference, not the differently structured R13/R12b decoder. All compatible proven arithmetic, classical, and scan transformations were applied to the complete native circuit. The verified artifact retains original behavior on all tested inputs including known failures. No competition submission or stage branch was changed.

## Matched complete native result
| Metric | Frozen R39+ | R39+ integrated R13 |
|---|---:|---:|
| Qubits |900|900|
| Static T-like gates |317207|317207|
| Instructions |163877475|161331116|
| Raw circuit bytes |989516528|961771973|
| Mean active T |315394.6872558594|315394.6872558594|
| Official-core score |762519716997.3185|762519716997.3185|
| 4096 official value / phase errors |0 / 0|0 / 0|
| Fresh 570 × 2, union failures |246 / 248|246 / 248|

Final raw SHA-256 8057dc5b5706ec0b346de93fbb91add898363744589d980693d053252ef1739a. Gzip SHA-256 98f2efd84023bacdeb9cab2002e51bcda98b4ec48f50f9ef7b772afa6d4e3ed3, 86,524,633 bytes. Raw storage reduction 27,744,555 bytes (2.804%); instructions −2,546,359 (1.554%). The saved compressed artifact is 12,139,776 bytes smaller than the earlier delivered gzip (compression settings of prior archive are not established). Exact matched indices and input/error digests on 1,140 fresh signed stress executions and all 4,096 official-core shots; no regressions, but original low-weight syndrome/phase faults remain. The official score is exactly tied, not better. Measured active CX −145,084,416, SWAP +11,210,752, each PUSH/POP −831,541,248, BIT_STORE0 −239,040,209 over matched 4096; CCX/CCZ/HMR identical. Timings are single trials, not robust latency/energy evidence.

## Verified changes, actual native sequence
| Transformation | Instructions removed |
|---|---:|
| Previously delivered exact GEO R2 derivative of R39+ |32580|
| Scan parity, all4095 actual cells (original dual mask and T unchanged) |376740|
| Generic reversible arithmetic parity walk, 28 exact groups |104|
| Classical constant propagation, only classical-only scopes removed |1720585|
| Independent dead classical liveness and difference-taint |53432|
| Singleton-scope direct native condition,8 supported opcodes |327388|
| Adjacent stable equal guard scope coalescing |35530|
| Total |2546359|

Classical constant fold proves all registered inputs arbitrary and unregistered classical scratch initially zero (actual verifier ABI). Branch truth overapproximated by per-bit known0/known1/unknown; scope merges conservatively join. No quantum/phase/HMR event was deleted or altered. Candidate separately validated by independent 2-bit possibility-set abstract interpretation of all source and candidate events, exact output operand and register/metadata readback. The standalone fold on frozen R39+ independently removed 1,720,585 instructions and 21,474,933 bytes. Final rebase repeated proof. Dead-classical backward liveness and independent forward difference-taint proved 53,432 further deletions. Singleton folding native tests 44 ×64=2,816 signed shots; all eight opcodes, nested and self-alias guard cases. Adjacent scope coalescing checked exact guard version stability and adjacency, 17,765 matches, no gate operand change. These are exact under the initialized interface, not extrapolated from tests alone.

## Nontransfers and open targets
- R11 GF4096 rank42 footprint from differently structured R13 and normalized R12 Laurent reciprocal sizes 4,8,16,35,70 have no exact native matching block in R39+. No claimed reduction. All 9,561 actually recovered isolated product groups have exact rank lower certificates matching original T count; this is not a global circuit lower bound. Original 327 repeated-product opportunities rejected by dependence, HMR or observation constraints. No score gain.
- R12 10-helper scan and zero mask guard already exist in R39+. Naive R47 additive module fails an actual R39+ scaled mask phase witness; the normalized evaluator cannot be substituted without deriving the correct physical mask dual and all real coefficient-wire coordinates.
- Native R39+ width scan: 4,056 scratch lifetimes, 4,044 provably clean releases; interval-coloring peak60 scratch at event112241235, 900 total. 90,407 provably zero register loan windows, none covers peak. Conservative exact symbolic abstraction (not global impossibility). Width reduction requires changing the actual schedule/representation rather than just renumbering.
- R12/R12b coherent low-weight terminal changes are not a drop-in for this source. Exact standalone low≤2 classifier 900Q, 10,212 CCX forward /20,424 roundtrip; original Kickmix signed tests 442/442 legal and 506/506 literal tests. Identifies 11 previous failures, not fixes. Exact rectangular 18×35 Hankel rank criterion distinguishes low/high weights, yet square determinant shortcut rejected by actual legal w19 counterexample. Native actual low-weight phase-compensation violation localized to HMR op112211322, verified by outcome flip; no claim it is first upstream value error. Need coherent sparse fallback and allocator, and handle weights3–17. Do not incur guard cost or claim repaired decoder until full route built and tested.
- Recovered public binary-rewrite lineage confirms R39 ancestor 3440 rank42 product walks and known primitive optimizations; algorithmic generator still not found. Fixed-rank reciprocal component R12 65.5% CCX reduction remains valid for normalized unit-series operation only. No substitute merely because LLM or alternate circuit uses it.

## Hybrid model transfer (separate from decoder)
R13 exact route-proposal/answer batch fusion preserves all 29,920 historic predictions and posterior hashes across 22 actual model records, 20 distinct weights. 748 paired tasks: full R12 50.235s→30.583s fused (1.643x), gated portfolio30.858s (1.628x), route calls14,481→7,531 fused. New blind24 rank7–10: R9 3,726→R12 unchanged geometry 3,786/5,280, prediction loss .613211→.592433; fused1.592x vs full R12 on this panel, gated1.570x, 48.1% fewer calls. Individual timing losses retained; R9 default speed, optional fused R12 accuracy when memory budget allows row batch16 (rather than10). No claim this changes decoder CCX, weights or physical quantum advantage.

## Reproduction
Use original authorized R39+ raw input SHA521dec6766c39784bacb02aec59be4422d690435cc522aafb9a6683ba24f2707; prior GEO R2 binary SHA5bc2726800851565f280e13611df8de87212fb91d4477f3b5405b0897e97c9d5 is the verified starting point for the combined replay, previously delivered separately. Follow REBUILD.md for exact scripts, source stage hashes, original contest archive and complete native checks. Raw final candidate is provided separately. The existing stage and official competition benchmark remain untouched. Recommend as resource-improved research candidate, not an unconditional correctness/score champion.
