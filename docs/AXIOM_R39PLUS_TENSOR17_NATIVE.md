# R39+ Tensor17: complete native integration and replay
The 17 source-local GF(2^24) rank-99 tensor substitutions from the partial-shtuka-inspired bridge study are materialized and independently verified on the complete native decoder. 14 are literal structural rewrites and 3 alternate tower-chart rewrites. They are not universal rewrite rules or an absolute-shtuka theorem.

## Results
| Metric | GEO incumbent | GEO Tensor17 | Previous Frobenius16 bridge | Bridge Tensor17 |
|---|---:|---:|---:|---:|
| Qubits | 900 | 900 | 900 | 900 |
| CCX + CCZ | 317207 | 317207 | 317207 | 317207 |
| Instructions | 161324054 | 161319465 | 161457334 | 161452745 |
| Official-core observed errors | 0/4096 | 0/4096 | 0/4096 | 0/4096 |
| Official score (lower better) | 762519716997.3185 | 762519716997.3185 | 762519788417.6936 | 762519788417.6936 |
| Original stress unions 570×2 | 246/248 | 246/248 | 222/224 | 222/224 |
| Independent stress unions 222×2 | 104/109 | 104/109 | 92/97 | 92/97 |
| Targeted phase witness failures 72×2 | 2/2 | 2/2 | 1/1 | 1/1 |

Both fully materialized candidates remove 4,589 literal instructions and 3,549 CX-equivalent instructions (5,109 fewer CX, 520 additional SWAP, counted as 3 CX). All matched official and stress input hashes, error digests, exact per-error indices and active T are equal to their respective parents. No new errors, but no existing errors repaired by these rewrites. Both official runs use the original sampler, validator, native simulator and official confidence/score formulas; not hosted leaderboard submission. The 4,096-shot official-core panel executes 20,926,464 fewer CX and 2,129,920 more SWAP (=14,536,704 CX-equivalent saved). Full raw size savings 41,301 bytes each, compressed size slightly increased; no robust runtime advantage claimed.

## Exact independent validation
- Byte/ordinal readback: all selected original and replacement operands independently verified; unchanged body segments 961,044,935 bytes exact; classical target/guard columns and register metadata (900Q, 106028 classical bits) unchanged.
- Complete dirty-input ANF equality, 1,272 output polynomials, degree ≤2, all positive-phase reversible X/CX/SWAP/CCX permutations; exact unitary equality even on entangled superpositions. No HMR, phase or guard operations within these windows.
- Independent degree and zero/singleton/pair basis verification: 49,325 assignments, 3,899,928 output bits, all exact; 17 appended-X tamper controls rejected. Additionally 17 gate-drop and 17 phase-mutation controls rejected and 34,816 native signed local shots passed.
- Whole native official/stress/independent/adverse panels matched. The 6-case weight-19 control and fresh 64-shot smoke passed. Frobenius bridge preserves all previous high-weight improvements and its previous adverse index70 phase failure.
- Exact decision gates: gate/geo-gate.json and gate/bridge-gate.json.

## Binary identity
GEO incumbent SHA256 1f0d4f672f78b054763acd2f974cebe701a58d15186b941cd9482cf68d13d5ca.
GEO Tensor17 raw SHA256 7e24aae3879289d676b09d0da416cc902bccf24351e9236fce30d60978efce80, 961667114 bytes; gzip SHA256 b761d929b1fb92b516d49b3598f79fab593cb60f5a376be1fceff1fb9a23c207, 86549942 bytes.
Previous bridge SHA256 9c0b2eb6e209946abddfe5462e53f25f17f52355d339be3e98926441b6232a14.
Bridge Tensor17 raw SHA256 59fdf99a208a911ab1b5d153ee21423307698391ef2946f52d7cb260b9976b25,962866634 bytes; gzip SHA256 e63f57117e0278edc9666e54fdf8a86f06f3d25a52eb13a820f5065dfe5f2604,88592336 bytes.
Both archives decompressed to their exact raw SHA256.

Decision: GEO Tensor17 is the preferred lower-instruction research implementation at equal score. Retain the previous competitive score benchmark and preserve the official submission and stage. Wrapped Tensor17 replaces the older experimental bridge only on instruction count; it does not dominate GEO on score or all adversarial cases. No new QEC improvement, physical speed or universal mathematical superiority.

## Hybrid model transfer control
All 22 actual archived model arms (2,640 frozen words across six panels) replayed unchanged R9/R13 inference probabilities and predictions exactly. No new model weights or performance change. Independent transfer controls demonstrate that 15 of 17 illustrative exact arithmetic identities fail for each learned kernel (330/374 arm-rule checks, 163,328 nonidentical probability rows). The deterministic same-operator control passes all 17; wrong cross-semiring modulo-8 identities fail 384/512 rows each. These are surrogate counterexamples, not a transfer of the actual 17 physical decoder windows. Reject generalizing decoder ANF identities to learned kernels without a distinct semantic proof. The actual model architecture is unchanged.
