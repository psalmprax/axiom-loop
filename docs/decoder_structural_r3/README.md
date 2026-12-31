# Structural R3 — complete 889Q decoder and native narrow reconstruction

Six independent research tracks plus integration. The goal is to **beat the 900Q complete score**, not declare victory from narrower components or theoretical case coverage. No literal billions/trillions of agents were run. The current 900Q ExactGauge R2 V4 (or V3 tied score) remains the complete local score benchmark. No competition submission or stage merge is performed.

## Complete score (102,400 matched original verifier-core shots)

| Metric | R2 900Q V4 | Cost58 R6 complete 889Q | Structural R3 complete 889Q |
|---|---:|---:|---:|
| Width | 900 | 889 | 889 |
| Static Toffoli-like | 317,207 | 334,710 | 334,685 |
| Mean executed Toffoli-like | 315,395.274941 | 334,185.113486 | 334,135.352529 |
| Errors observed | 1 | 0 | 0 |
| Core score (lower better) | 305,729,202,771.21 | 314,627,986,349.49 | 314,581,137,495.14 |
| Literal instructions | 125,340,974 | 49,659,761 | 63,533,127 |
| Classical bits | 106,892 | 55,262 | 104,467 |

R3 exact nonce/input seed commitments and all 50 archived Cost58 input, value, mask, phase and ancilla digests match. All measured error counts zero. 5,095,522 fewer executed nonlinear gates (49.760957/shot). Static reduction 25 gates. Same-width score improves 0.014890%; still 2.895351% behind 900Q. Additional 9,402.17 mean active gates must be removed at this width and zero errors to strictly beat benchmark. R3 uses 19.99% more active instructions than R6 due to full-mode search; no general latency win. Streaming reaction depth 39,595 unchanged. 1,992 fresh/frozen stress lanes per arm retain previous 48 value failures per frozen seed, no independent426 failures or new exclusive phase/mask errors; raw phase positions can differ only within pre-existing failed lanes. The full official reporting CLI and leaderboard submission were not run.

Complete binary SHA256 2215d4d58690692715f5d7bce75e6a94282fde468b0db29c89b904e651121054. Gzip SHA b6c2ed8f3788b0328fcb0f2905c998fe85821dc16d772cf4db514cb197425a85.

Three exact nonlinear rank rewrites (two shared-selector binary linear maps rank24→12, one cross-selector matrix-pencil rank25→24 sharing) save 25 T-like. Full 12-bit normalized gauge mode supersedes original restricted six-bit search, with exact phase payment and restoration. Independent literal fixed-prefix and mode replay. Reversible classical DCE removes 675,117 stores/toggles from the rank-patched direct replacement; preserves all outputs, HMR and guard predicates. Fixed point under admitted DCE and XOR rules. 4,096 paired fresh native and 512 fully dirty all-register exact comparisons, no changes in active T due to DCE. See rank/semantic and mode sources and their matching receipts.

## Architectural result, not a complete decoder

| Native 32-head roundtrip including prior retirement | R1 | R3 | Reduction |
|---|---:|---:|---:|
| 887Q | 2,340,924 | 234,284 | 89.99% |
| 889Q | 683,812 | 225,220 | 67.06% |

Exact pivot normalization and selector-masked global chart, 8-word evaluation/interpolation multiplication, evolving dirty carry outside all semantic bank words, shared inverse-XOR and independent controlled-beta kernel. All 128 final forward/inverse KMBs serialized, read back and replayed; 1,824 local signed lanes and 1,120 full-chain lane pairs per width, zero discrepancies. Rejected forward states are intentionally opaque; inverse restores and phase is selector-masked. These are native **host-packed** selected terminal coefficients, not arbitrary input DQI decoding. The final selector/extractor seam and arbitrary legal support coverage are unresolved.

Actual every-point phase readout with host-supplied preweighted polynomial E: 4,095 points, 887Q 61,425 T, 889Q 53,235 T, 160 signed lane pairs each, 0 observed value/phase/mask errors. Former direct per-point amplitude route could not scale. Pinned old extractor prefix 56,609 T; assuming mirrored cost 113,218T gives subtotal 408,927 (887Q) / 391,673 (889Q) BEFORE native amplitude conversion/seam. These exceed the mean-active benchmark envelopes 326,199 / 324,733; do not promote. Static component totals cannot be equated to measured active full cost.

## Exact half-degree amplitude geometry

D=A²+zB², N=C²+zF² in characteristic 2, square roots of coefficients over GF(4096). D'=B²; gcd(A,B)=1 when D squarefree. Solve C=A X+B U and F=A Y+B V with deg X,Y<deg B by Euclidean descent. At the roots of D,

E=N/(D') mod D = (U+zY)²+z(V+X)².

Indeed N+(X²+zY²)D equals B² times the displayed E, and deg E<deg D. This uses the exact two-RHS Sylvester relation. With A=qB+R and C=cB+s, recursively solve s=B V'+R X then U=V'+qX+c; share quotient/remainder and inverse of the leading coefficient across both RHS. No assumption of novelty in established Euclidean algebra. In 840 independent legal root/amplitude cases (24 per weight1..35), 15,120 exact values, the formula equals direct inverse-polynomial oracle. 32 non-squarefree controls refused. Host dynamic product calls 1,146,364→355,681 (68.97% fewer); w35 average 3,943.54→1,222, inverse calls 18→17. These are **not native gate counts**. Need efficient reversed structured solve / seam and exact phase integration. Budget remains open.

## Independent negative result and OS-ready software components

Reciprocal field chart x→1/x, e→e*x^71 gives S'_k=S_(71-k) with dual masks inverse-transposed. 24 additional targeted frozen cases repair per seed on 900Q, independent and generic fresh stress unchanged. Complete 102,400 official-core chart candidate verified with 1 observed failure (different lane), active T 7,788 higher than V4, score worse by 73,723.80; fresh 4,096 score also worse. No promotion. 889Q reciprocal chart identical observed stress union counts; no 889 score claim. Exact full-stream duplicate nonlinear and alternative 900Q rank scans found no strict wins in tested families.

Observable-first exact runtime selected backward Pauli route in 11/40 batches with 370 queries, 864 dense checks independent, comparable coefficient multiplications 50,628→45,368. Runtime speed variable, retains default. Hybrid model recoder setup 11,880→1,892 contractions (84.07%) with all 15,840 held-out predictions of 22 frozen model records unchanged. Setup timing improves, complete inference does not; no accuracy or quantum advantage claim. CPU resource admission passes 8 tests; GPU unadmitted. These are software ABI pieces, not an actual general quantum operating system or physical fault-tolerant machine.

## Reproduction and admission

Source in research/decoder_structural_r3 and receipts in runs/decoder-structural-r3. Native runners need the same authorized original kit/archived inputs (do not redistribute kit/donor), see each script's exact SHA/ABI requirements; prepare the existing R6/R2 archive files in the local asset layout before running. Public tests use only NumPy/pytest and exact algebra. The bank/readout entrypoints use the pinned assets layout described in bank/README.md. Exact kernel/rank/native receipts include the stage-specific scope. Binary delivery is separate from Git; archive manifests bind components. All quantum decoder candidates remain research, and no complete 887Q solution or new leaderboard score is established.
