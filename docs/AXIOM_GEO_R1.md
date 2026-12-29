# AXIOM-GEO R1 — geometry discovery and transfer

**Gate decision:** R39+ remains the complete-decoder benchmark. R1 is a working research engine for *discovering and transferring representations*, not a claim of a universal geometry theory or a new competitive complete decoder. It has a finite exact Boolean discovery track, an independent exact rational/binary invariant track, native signed-circuit charts and a reusable rule atlas. There are no changes to the production default, submission, frozen benchmark or stage. The first implementation lives in AXIOM-LOOP's existing research PR; no separate repository is required.

## Why this architecture

In R52, an exact four-pair arithmetic transfer representation had 192 source-head bits, yet a 588-dimensional coefficient affine hull. Its explicit coefficients require too much scratch. Instead of assuming a fixed geometry or equating a truth-table fit with a mathematical law, AXIOM-GEO searches exact functional coordinate spaces. A coordinate chart is the span of constant, input, and previously generated functions on the entire finite domain. Adding a product of two affine combinations introduces at most one independent coordinate. Different product expressions that introduce the same quotient direction are descriptions of the same extension. A new representation is useful only if all output functions lie in its span, and every candidate receives a separate scalar truth-table verification.

Another search path finds invariant metrics or alternating forms from transformations by solving the homogeneous equations A^T G A = G. It does not provide the metric to the inference algorithm. This helps identify geometric structure rather than merely fit values. The symmetry search independently enumerates linear automorphisms preserving the augmented target function space for up to four input bits. The rule atlas stores verified nonlinear coordinate certificates and transports them to new chart coordinates through verified linear transformations.

| Layer | Implemented in R1 |
|---|---|
| Invariants | Exact rational and binary symmetric/alternating bilinear-form spaces, rank and signature; multiple solutions retained |
| Geometry generation | Exact product extensions in functional quotient spaces; bounded beam and direct-target/bridge rules |
| Geometry selection | Seed-independent symmetry discovery, affine chart and signed reversible normal forms |
| Geometry rule learning | Empirical training-only rule ranking; reusable verified chart atlas indexed by full output-space signatures |
| Independent verification | Scalar truth tables, separately built invariant-system rank checks, signed basis-state permutation checks |
| Quantum lowering | Scratch-clean compute–copy–measurement-uncompute with classically guarded CZ phase payment |
| Persistence | JSON CLI and verified serializable rule atlas |
| Remaining | General fields/continuous manifolds, large nonlinear compressed decoder charts, integration into other project runtimes, full hardware/competition verification |

## Measured discovery and rule transfer

The synthetic fixtures deliberately contain hidden algebraic constructions; a held-out result is not proof of broad superiority. The train and held-out seeds are separate; the search is given only truth tables, not generator labels or reference circuits. All truth tables cover their full input domain. A shared-expression ANF baseline and the stronger hidden generating circuit are both measured.

| Test | Baseline | AXIOM-GEO | Interpretation |
|---|---:|---:|---|
| 16 held-out four-bit structured problems | 81 shared-expression ANDs | 42 | −48.15%, 15 wins/1 tie; compared with hidden construction (44), four wins/10 ties/two losses |
| Same held-out panel, fixed balanced rule | 42 | learned orbit rule 42 | Same gate count; no superiority claim for rule selection itself |
| Direct-only target rule | 62 | 42 | Intermediate-chart search is necessary in this panel |
| 24 additional unseen coordinate charts | 129 ANF; 66 hidden; 66 fixed search | 60 transferred | −53.49% vs ANF; −9.09% vs hidden and fixed, six wins/18 ties/zero losses |
| 12 unrelated random target maps | 0 template matches | 0 template matches | Atlas refuses out-of-family problems rather than forcing familiarity |
| 8 separate unstructured controls | Exact fallback ANF if bounded search fails | 8 full-domain valid outputs; 8 tampered targets rejected | No universal speed claim |

The atlas is learned from eight training certificates. It exhausts 20,160 invertible linear input maps for each four-bit rule (161,280 transformations total) and indexes 735 distinct quotient charts. All 24 fresh coordinate-scrambled problems match a previously verified chart, and the transported circuit is reverified on every input. This is a genuine generalization across *coordinate changes of these disclosed mathematical families*; it is not learning new physical laws or generalizing to arbitrary mathematics. The cost of learning and indexing is separate from application.

The benchmark budget is beam eight, up to four product coordinates, maximum chart dimension nine, 150,000 candidate products per attempt. An earlier dimension-eight experiment artificially prevented a fourth product; it is retained as a disclosed predecessor, not used as the new benchmark. Both fixed and selected rule use the exact same corrected budget. The user's desired geometry-generation concept is concretely implemented as a chart rule with exact transport, not simply a learned prediction.

## Independent finite-field studies

The engine sees inversion truth tables, not the field labels. It enumerates the full GL(n,2) action for n<=4, tests invariance of the target function space and then uses admitted symmetries for chart deduplication.

| Map | Shared-expression ANF | Best discovered | Discovered linear symmetries |
|---|---:|---:|---:|
| GF(8) inverse, polynomial 11 |3|3|168/168 GL(3,2) candidates|
| GF(16) inverse, polynomial 19 |10|5|60/20,160|
| GF(16) inverse, polynomial 25 |10|5|60/20,160|

The two GF(16) inverse maps are isomorphic under field coordinate changes; they are not independent scientific domains. Five ANDs is a small-field implementation result, not a claim of a newly established global optimum or new literature record. Full verified symmetry search reduces the product-candidate budget on GF(8) from 1,221 to 591, and each GF(16) from 365,898 to 351,948, at the added cost of group enumeration. These are counts, not asserted wall-clock gains.

For the real public GF64 inverse arithmetic scaffold previously recovered in R51/R52 (20 nonlinear products), semantic regeneration tested 41 omission/target-first policies with 1,540,276 left factor trials. Seventeen exact alternate factor kernels were found, but no complete 19-product program. A new bridge-coordinate generator searched four cut positions, 328,521 proposed products and 279,152 distinct extensions; the 1,200 one/two-bridge completion tests found no better target representation. The old 20-product program remains verified. This is the credited public intermediate's module, not a substitute for complete AXIOM R39+ validation.

## Identifying geometry from transformations

Eighty hidden coordinate-conjugated exact rational controls span positive-definite, indefinite, alternating, zero-solution and degenerate cases; all 80 meet their predeclared classifications (including 32 negative/nondegenerate refusals). Symmetric signature computed by exact congruence, not floating eigenvectors. The solver produces the complete invariant linear space and a bounded full-rank witness search. Invariance of a returned witness alone does not establish a unique metric; all candidate types and ambiguity remain explicit.

On the frozen actual R39+ KMB, 16 physical triples are obtained from the native chart census. Recording 156 distinct actual local Clifford generator types/groups and expressing their Pauli support transformations, then giving only these GF(2) matrices to the invariant solver, independently discovers a *unique one-dimensional alternating invariant-form space on every triple* (16/16). Its nondegenerate representative is the standard Pauli symplectic form, confirmed after inference; it is not supplied as a constraint. This demonstrates that the engine recovers a known geometry from the observed transformation algebra. It does not discover a new law of quantum mechanics.

## Actual quantum execution and the R39+ challenge

The authorized original Kickmix simulator runs two sets of matching exact circuits:
- 40 signed native channels (16 held-out cases + 3 fields + actual public GF64 inverse, both baseline and candidate), 10,240 shots, zero value/phase/restoration errors. Candidate summed active T per shot 75 vs baseline 124 across these mixed fixtures. The per-circuit record is what matters.
- 72 matching channels on the 24 fresh atlas cases against both the hidden generating circuit and fixed search, 18,432 shots, zero value/phase/restoration errors; aggregate per-shot active Toffoli-like count 60 vs 66 and 66. Same input / dirty-output seed per arm. Temporary product coordinates are X-measured and their phase paid with conditional CZ. Dedicated ancillas are counted explicitly. This is not a hardware fault-tolerance or full-decoder test.

Frozen actual R39+ raw SHA `521dec6766c39784bacb02aec59be4422d690435cc522aafb9a6683ba24f2707` rehashed; all 163,877,475 operations parsed by each complete source scan. The new native geometry scanner transports controls and displacement directions through affine gates, then discovers an effective chart with sufficient dual coordinates to represent every nonlinear translation. It examines exact local signed permutations and searches a supported quadratic-transvection/cubic-phase normal-form grammar. The actual R39+ result:

| Actual group | Contiguous affine/nonlinear windows in span cap | Effective dimension <=6 | Candidate normal forms | Lower-cost admitted |
|---|---:|---:|---:|---:|
|2 costed gates|287,332|286,859|1,954|0|
|3 costed gates|278,656|26,534|26,484|0|
|4 costed gates|270,413|32|0|0|
|5 costed gates|262,310|0|0|0|

Counts overlap and cannot be summed as circuit gate savings. Bounds: at most 2,048 instructions and no guard transitions, HMR or unsupported opcodes inside a chart, up to six effective dimensions. The normal-form review allows explicit affine transforms and exact decomposition within its supported grammar, including a positive transported CCX/CCZ fixture (two costed gates to one) and a signed-phase control. Refusal is not a global circuit lower bound. No complete DQI circuit was modified or emitted. The incumbent's R51 frozen local score remains 762,519,716,997.319 (900Q, 315,394.687256 mean active T on 4,096 callbacks; full official CLI/hardware still unverified).

## How to run

From repo root, no required new dependencies for the exact functional or invariant engine. The original Kickmix extension is needed for native signed-channel execution.

```sh
python -m axiom_loop.geometry problem.json result.json
python -m axiom_loop.geometry problem.json result.json --verify
# Example input:
# {"kind":"boolean","input_bits":3,"target":[160],"budget":{"beam":8,"max_gates":3}}
# Other kinds: invariant, signed_permutation, atlas
PYTHONPATH=. python scripts/research/axiom_geo_benchmark.py /tmp/benchmark.json
PYTHONPATH=.:scripts/research python scripts/research/axiom_geo_rule_transfer.py /tmp/atlas.json
PYTHONPATH=. python scripts/research/axiom_geo_invariant_benchmark.py /tmp/invariants.json
PYTHONPATH=.:scripts/research python scripts/research/axiom_geo_field_validation.py /tmp/fields.json
g++ -O3 -std=c++17 scripts/native/axiom_geo_pair_geometry.cpp -o /tmp/chart
/tmp/chart "$R39PLUS" /tmp/pairs.tsv 2 2048
PYTHONPATH=. python scripts/research/axiom_geo_chart_review.py /tmp/pairs.tsv /tmp/review.json
PYTHONPATH=.:scripts/research python scripts/research/axiom_geo_seed.py docs/evidence/axiom-r51/cubic-scaffold.json /tmp/seed.in
g++ -O3 -std=c++17 scripts/native/axiom_geo_chart_search.cpp -o /tmp/semantic
/tmp/semantic /tmp/seed.in /tmp/seed.out 13 256 5301 1
g++ -O3 -std=c++17 scripts/native/axiom_geo_bridge_search.cpp -o /tmp/bridge
/tmp/bridge /tmp/seed.in /tmp/bridge.out 11 512 24 53018 14
python tests/test_axiom_geo.py
```

All eight focused tests pass including the original implementation's native signed-channel and lifted chart controls. Detailed receipts are in `docs/evidence/axiom-geo-r1`; large regenerable raw chart tables are archived in the research bundle, with checksums recorded here. No new hosted CI or physical hardware claim. The actual user benchmark remains frozen; future geometry rules must be learned for large structured rational maps and shown to reduce full program Q²T under independent verification rather than just small functional cost.
