# AXIOM-GEO R2 — hidden field geometry and adaptive quantum arithmetic frames

**Decision:** retain R39+ as the score benchmark. R2 creates an independently verified complete instruction-optimized R39+ variant with the same width, Toffoli-like count, reaction-depth estimate and matched local score. It does not claim a new competition record. This version extends GEO R1 from small finite Boolean maps to up to 32-bit exact binary bilinear tensors and demonstrates discovery on the actual native decoder.

## 1. Discover the algebra from unlabeled coordinates

Given only the basis grid of a binary bilinear map, interpret each left input basis vector as a matrix acting on the right operand. Normalize by an invertible reference matrix. The field hypothesis predicts that these normalized matrices commute and span a field algebra. Search for a generator with verified irreducible minimal polynomial, construct a Krylov coordinate basis, and recover the independent left, right and output coordinate maps. The independent certificate evaluates every basis pair with carryless polynomial multiplication and long division. A failed bounded generator search is a refusal, not a proof of absence.

For each discovered field, compute the Frobenius fixed spaces as exact binary kernels: the d-dimensional subfield is precisely the fixed space of x -> x^(2^d) when d divides the degree. Search over all proper subfield degrees and degree allocations of interpolation places. The implementation uses rational points, infinity, and distinct higher-degree relative Frobenius orbits when beneficial, recursively lowering the place multiplications. Every interpolation and field tensor is verified over the complete basis grid. This is a constructive mixed-degree interpolation portfolio, not a new lower-bound theorem.

| Hidden degree | Independent coordinate scrambles | Scalar schoolbook ANDs | Discovered rank |
|---:|---:|---:|---:|
|6|5|36|15|
|8|5|64|24|
|12|5|144|42|
|16|5|256|60|
|24|5|576|99|

25/25 hidden fields recovered, with 32 deliberately altered nonfield maps refused. The schoolbook comparator is intentionally transparent; the larger numbers do not establish superiority to expert arithmetic implementations. In particular, 42 and 99 **match** the known actual R39+ modules, rather than improve those gate counts.

### Direct product geometry

An additional recognition path handles semisimple product-field algebras. Find an invertible slice combination, check the normalized commuting matrix span for closure, solve E²=E exactly (linear in characteristic two), split the identity into orthogonal primitive projectors, and recover a field chart inside each component. Verify each component and the invertible combined coordinate maps, then the original whole tensor. Non-semisimple and unsupported maps are refused. This automatically detects factorizations missed by pure-field recognition.

### Joint Frobenius geometry

The actual 62-term paired GF4096 multiplication tensor recovered in R51 was scrambled independently on left, right and all 24 output coordinates. The native rank-spectrum enumerator tested **all 16,777,216** binary output-functional directions once, by Gray code:

| Matrix rank | Count |
|---:|---:|
|0|1|
|11|16,769,025|
|12|8,190|

The rank-12 vectors are exactly partitioned into two disjoint 12-dimensional linear subspaces (apart from zero). GEO recovers both projections, recovers their field charts, derives the scaled left-field isomorphism, and identifies the relative right-coordinate Frobenius exponent as 1 in the recovered ordering. Both projection tensors are verified on all 144 basis input pairs, and the relative isomorphism and Frobenius relation are independently checked. This is an actual large hidden-geometry discovery; no rank-62 saving is asserted. The tensor source is the credited Apache-2.0 public DQI generator lineage documented in R50/R51, not a new AXIOM invention.

## 2. Actual frozen R39+ geometry detection

Restored raw source SHA-256 `521dec6766c39784bacb02aec59be4422d690435cc522aafb9a6683ba24f2707`; 163,877,475 operations, 900 qubits. Traverse the entire literal stream and factor bounded ordinary X/CX/SWAP/CCX windows into an affine frame plus commuting quadratic displacements. The control covectors must annihilate every displacement. Recover left/right factor spaces by additive relations among covectors and product-graph bipartitions; no field labels are supplied. Maximal-chart policy caps physical support at 256, interval at 12,000 instructions and costed gates at 200; it does not cross conditions, measurements or other operations.

Out of 6,800 examined intervals, 413 satisfy the selected square-tensor chart shape. 324 expose a single field (225 GF(2^24) at rank 99, 96 GF(2^12) at rank 42, three GF(2^6) at rank 15). The product-field detector recovers another 53, for **377/413 recognized actual arithmetic windows**. Remaining 36 are refusals, not assertions that no hidden geometry exists. The admitted product and field decompositions match, not beat, the source nonlinear term counts.

Additional attempts to reduce Toffoli gates:
- 413 real chart windows searched for polar-product coordinate compression; 169 distinct shapes. Enumerate exact factor kernels (bounded left candidate sets for larger dimensions), then target-containing hyperplanes of the incumbent product span. No smaller real support.
- Five smaller nonfield shapes tested by one-new-direction escape, including an exhaustive 32,385 nonzero factor-pair search on the eight-dimensional chart. Outside-direction quotient classes and target-restriction equations tested; no lower rank found.
- All 413 actual chart starts replayed through a conservative exact opaque-symbol state, with full sparse affine XOR of the extracted control covectors. Every control rank remains full in that abstraction (8/8, 12/12, 16/16, 24/24, 32/32 and 48/48). No reachable affine compression is certified. Opaque truncation may hide identities; this is not a lower bound against all nonlinear representations.

## 3. Geometry-aware reversible frame scheduling

The discovered multiplication tensor is lowered using **no extra scratch qubits**: a parity frame on each input register materializes a product control, while a dual target frame aligns its output direction. The first scheduler keeps the same parity pivot across neighboring operations when useful. The second keeps arbitrary invertible coordinate bases, selects the next product by its current representation cost, chooses pivots to reduce the remaining parity weights, and restores the complete basis at the end. Clifford coordinate changes and swaps are counted, rather than hidden in the geometry.

Indicative matched compact module results (identical rank, width, full polynomial map):
| Hidden field | Fresh frame per product (native instructions) | Fixed pivot schedule | Adaptive basis schedule |
|---|---:|---:|---:|
|6|201|119|123|
|8|476|266|239|
|12|1,288|644|564|
|16|2,560|1,250|1,056|
|24|6,627|3,275|2,392|
|Actual public GF12 reference|1,218|596|562|

The best portfolio keeps the cheaper method, so the small GF6 regression is not admitted. Exact symbolic ANF includes the dirty output registers and all input restoration. Original Kickmix executes all basis-grid pairs and additional random dense inputs/dirty outputs for each arm, with zero value, phase or restoration errors. These module comparisons are against our own fresh-frame and fixed-frame controls, not against an unverified external compiler.

## 4. Complete actual decoder improvements

For each of the 324 field windows, recover the physical coordinate chart, construct compatible target dual coordinates, try original and recovered factors with both parity schedulers, include all affine coordinate transformations and affine offsets, and independently compare the complete physical Boolean polynomial of original and candidate. Only lower literal-count and non-increasing Toffoli replacements are selected. 53 product-field windows were also tried, no further improvement.

| Metric | Frozen R39+ | R2 fixed-frame variant | R2 adaptive variant |
|---|---:|---:|---:|
| Native instructions | 163,877,475 | 163,857,293 | **163,844,895** |
| Instructions saved | 0 |20,182|**32,580**|
| Qubits |900|900|900|
| Static Toffoli-like gates |317,207|317,207|317,207|
| Scoped streaming reaction depth |19,604|19,604|19,604|
| Original verifier value / phase errors (4,096 shots) |0 / 0|0 / 0|0 / 0|
| Mean active T |315,394.687256|315,394.687256|315,394.687256|
| Matched score (lower better) |762,519,716,997.3185|762,519,716,997.3185|762,519,716,997.3185|

The adaptive version is a genuine literal-operation improvement on 18 full arithmetic windows, ~0.0199% of the complete source. No increased width, T-count or scoped reaction depth. It trades some CX for SWAP, and the actual hardware latency and error exposure are not established. The score remains identical; R39+ remains the score baseline. No extrapolation to quantum advantage. The original verifier callbacks use the earlier fixed seed 39004537, 2,048-shot batches and salt r39plus-matched-panel. Both R2 candidate circuits passed the same 4,096 callbacks. This is the official-library score-component replay, not an unmodified official full CLI or leader-board result.

The adaptive raw SHA is `5bc2726800851565f280e13611df8de87212fb91d4477f3b5405b0897e97c9d5`. It is rebuilt from the frozen source plus the committed `verified-chart-delta.json` and `verified-source-windows.tsv` using the exact splicer. The binary readback proves every unaffected byte range and all classical/measurement columns unchanged. A full compressed binary is separately delivered via Library instead of bloating Git history with nearly 1 GB of raw KMB.

## 5. Reproduction

From AXIOM-LOOP root. Pure Python field/product and polar geometry modules need no new dependency. Original Kickmix extension is required for native signed-channel checks.

```sh
export PYTHONPATH=.
g++ -O3 -std=c++17 scripts/native/axiom_geo_rank_spectrum.cpp -o /tmp/rank_spectrum
python scripts/research/axiom_geo_field_tensor_benchmark.py docs/evidence/axiom-r51/field42.json docs/evidence/axiom-r51/paired62-source.json /tmp/rank_spectrum /tmp/spectrum.in /tmp/spectrum.out /tmp/fields.json

g++ -O3 -std=c++17 scripts/native/axiom_geo_tensor_windows.cpp -o /tmp/windows
/tmp/windows "$R39PLUS" /tmp/charts.tsv 0 12000
python scripts/research/axiom_geo_native_tensor_review.py /tmp/charts.tsv /tmp/review.json
python scripts/research/axiom_geo_polar_review.py /tmp/charts.tsv /tmp/polar.json --left-cap 1200 --hyperplane-cap 256

# Full module scheduling and independent polynomial verification
g++ -O3 -std=c++17 scripts/native/axiom_geo_window_replay.cpp -o /tmp/literal
/tmp/literal "$R39PLUS" /tmp/charts.tsv /tmp/literal.tsv
python scripts/research/axiom_geo_chart_schedule.py /tmp/charts.tsv /tmp/literal.tsv /tmp/plan.json

# Exact adaptive candidate reconstruction from committed proof:
E=docs/evidence/axiom-geo-r2
python scripts/research/axiom_geo_chart_splice.py "$R39PLUS" /tmp/geo-r2.kmb "$E/verified-chart-delta.json" "$E/verified-source-windows.tsv" /tmp/splice.json

PYTHONPATH="$OFFICIAL/kickmix:$OFFICIAL/verifiers" python scripts/omega_official_dqi_score.py /tmp/geo-r2.kmb /tmp/checkpoint.json /tmp/score.json --salt r39plus-matched-panel --seed 39004537 --num-shots 4096 --batch-size 2048
PYTHONPATH=. python tests/test_axiom_geo_r2.py
```

CLI now also accepts `field_tensor` and `paired_tensor` problems. Field certificates and product-field fallbacks are independently verifiable. Paired recognition accepts a full-rank slice census; its recovered projections and relative field/Frobenius identity can be checked without repeating the census. Eight R2 and eight R1 tests pass. The evidence includes the complete raw chart spectrum and candidate delta checksums; large source-window tables remain in the reproduction archive.

## 6. Next experimental target

R2 proves the discovery engine can recover large hidden algebraic structures and produce a genuine complete circuit optimization. R39+ already uses the recovered 42/99-term field kernels, so local field-chart re-expression and affine compression are not enough to beat Q²T. The next research needs more radical nonlinear representations across *multiple arithmetic blocks*, specifically implicit/block rational reconstruction and joint quotient consumption that avoids materializing complete intermediate field products. This remains an open, explicitly testable objective. The stage and competition submission remain untouched.
