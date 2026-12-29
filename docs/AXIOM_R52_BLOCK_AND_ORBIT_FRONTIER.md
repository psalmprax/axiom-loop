# R52 — block-transfer and orbit-reduced exact arithmetic frontier

**Decision: R39+ remains the benchmark.** R52 derives and independently checks a more global transfer representation, establishes a concrete packing obstruction, and searches a much larger finite inverse-design space. It does not emit a better complete decoder, and therefore does not change the competition submission or claim a score improvement.

## 1. Immutable reference and metric

Frozen R39+ raw KMB SHA-256 `521dec6766c39784bacb02aec59be4422d690435cc522aafb9a6683ba24f2707` was restored and rehashed. The source stream has 163,877,475 operations, 900 qubits, 317,207 static Toffoli-like gates. Its R50/R51 matched official-library receipt remains 315,394.687256 mean active T and 762,519,716,997.319 score on 4,096 callbacks (0 value and 0 phase errors; not the full CLI). The raw and final public 889Q references and their low-weight defects also remain frozen. No R52 full-circuit score is measured because no rewrite is admitted.

## 2. Architectural improvement attempt: characteristic-two block transfer

For a target z and old node b, use the unnormalized half-step polynomial matrix

```
M_h(z) = [[h(z), 1], [q_b(z), 0]]
q_b(z) = z² + z + kappa_b.
```

For L complete doubled nodes, the product matrix has entries A,B,C,D and determinant P=prod(q_b²). Its formal derivative P' vanishes. For the unnormalized Wronskian w=n d' + d n', the chain rule gives the cross term coefficient (AD+BC)'=0. Thus the exact normalized block update, with e=sqrt(w), is

```
n_next = (A*n + B*d)/P
d_next = (C*n + D*d)/P
e_next = (U*n + V*d)/P + e/sqrt(P)
U = sqrt((A*C)')
V = sqrt((B*D)')
```

This is exact in characteristic two on the tested distinct-node public geometry, where P is nonzero and in the base field at the target. It is not a new physical theory; it refactors the existing continued-fraction value/Wronskian recursion. The copied public-model ancestry is the R50/R51 Apache-2.0 generator kit credited to Syed Asad Ali and the other authors in its NOTICE. Independent implementation here uses polynomial convolution and a separate direct normalized half-step recurrence, not the public Python compiler. A second route reconstructs all six polynomials from 2L+2 base-field evaluations by exact Lagrange interpolation.

- 224 random block polynomials (32 at each L=1..7), 4,596 independent target-state evaluations, every value agrees; 4,596 deliberate U perturbations change the expected output.
- Reusing the six coefficient polynomials across later target nodes gives an **optimistic cost model**. At L=4 and a generous 12 targets, the model counts 31,872 baseline static T, 14,256 application T plus 11,760 forward preparation T, i.e. 5,856 potential T saved **before reversible coefficient cleanup, extraction scheduling, and exceptional charts**. The baseline uses 166 T per aligned half-step; 99 T per ordinary K multiplication in the block portfolio. The real early hoist and heterogeneous node costs mean this is not a new measured source count or a guaranteed bound on improvement.
- This specific coefficient representation is too large: 720 separately materialized coefficient bits at L=4 plus two 24-bit output words. More importantly, with arbitrary block heads, 768 exact examples supply **588 linearly independent GF(2) coefficient differences**, exceeding even the generous 192 source-head bits + 49 entire nominal scratch bits = 241 by 347. Thus no linear (including affine) map from those 241 state bits can expose every coefficient feature over arbitrary head assignments. A compact nonlinear representation, recomputation or restrictions specific to valid syndromes would be needed. This is an affine-hull lower bound, not a general quantum-memory lower bound. Four-block storage is the obstacle, not the equality of the transfer formula.

| Paired nodes | Optimistic saving T | Sample-certified coefficient affine rank lower bound | Source + generous scratch |
|---:|---:|---:|---:|
|1|−8,532|120|97|
|2|−1,064|300|145|
|3|3,732|444|193|
|4|5,856|588|241|
|5|5,308|732|289|
|6|2,088|768|337|
|7|−3,804|768|385|

At L=6/7 the rank is sample capped; the lower bound is not asserted exact. The cost model is intentionally favorable, not a gate emitter. The next architectural work must avoid materializing a whole transfer polynomial or redesign the continued-fraction traversal around a smaller nonlinear sufficient state.

## 3. Complete native-circuit proof screens

| Exact or conservative screen | Actual source coverage/result |
|---|---|
| Global branchwise diagonal-phase ledger | 1,603,731 phase events incl. 6,473 CCZ; 1,597,193 cheap phase events; 1,175 incidence-connected cheap rows, rank 1,112; no removable CCZ relation |
| Transport duplicate-product displacement through ordinary affine gates | 192 exact duplicate pairs from R50, 10,324 affected intersections; 65 nonlinear dependencies and 127 conditional phase dependencies; no admitted pair |
| Full symbolic signed displacement through conditional, nonlinear and HMR gates | 10,614,981 affected intersections; all 192 have non-uniform displacement and nonzero abstract phase debt; 105 endpoint equalities not recovered in this independent abstraction; no admitted pair |
| Wider opaque expression cap 96 and distributive product cap 144 | 310,734 actual costed CCX, 521 exact result queries vs R51's 335, no affine-result reset; 6,058,680 overflow abstractions vs earlier ~10M |

Unknown/evicted opaque symbols cannot create equality; they can hide real identities. The result is a refusal by these proof systems, not a proof of universal circuit optimality. The phase reducer does not alter HMRs or simulate phase samples: it accepts only a zero XOR of exact phase expression rows (including classical condition), which preserves every fixed measurement-record signed basis map when state updates remain unchanged. The displacement scanner separately propagates state XOR differences and branchwise phase debt; it admits replacement by at most one CCX with a transported output direction only if the endpoint product equality, uniform direction and zero phase debt are all proved. Two native Kickmix fixtures verified a positive (128→0 active phase gates) and a positive (128→64 displaced CCX), together with negative intervening-phase controls. Neither positive fixture is a DQI score result.

## 4. Alternative field-adjugate and inverse scaffolds

For the public GF64/GF4 inverse's fixed six-bit quadratic adjugate tuple, enumerate all 651 nonzero decomposable polar forms over F2^6. The target polar span has rank six; no decomposable form lies directly in it. The exact quotient-frame search rules out seven or fewer quadratic products in this arbitrary-head quadratic architecture, and locates **1,120 rank-eight residual frames**. This improves the search itself: exact input multiplication and Frobenius actions preserve the norm and inverse target spaces. They partition the 1,120 rank-eight frames into **13 semilinear orbits**, an 86.15× reduction in frame representatives without losing the stated symmetry coverage.

| New search | Search coverage | Result |
|---|---:|---|
| Arbitrary input/scaffold right-factor products of alternative adjugates for the 2 norm bits | 1,120 rank-eight frames and all 18,348,960 left parities, exact 64-bit truth tables | No direct norm quotient product; two product completion impossible in this model |
| For inverse reassembly, one nonzero norm factor and arbitrary left | 55,046,880 products across the 1,120 frames | No direct target product |
| Two-residual-dimensional reassembly frames in one-norm-factor family | 55,046,880 products, 742,791 admissible-cardinality residual spans | Maximum rank six; no eight-gate completion |
| Arbitrary parity products in the complete semilinear translates of baseline residual subframes | 13 representatives × 63 subframes = 819; all 53,673,165 left parities, exact right-factor kernels | Maximum rank six, no eight-gate completion |
| Alternate GF64/GF8 tower | Exact x^-1=x^8*(x^9)^6 on all 64 inputs. Target quadratic norm rank three; 651 singleton nonzero quotient classes, no rank-five or fewer norm circuit | Six quadratic gates for norm, three for inverse norm, 12-product reference reassembly = 21 |
| GF8-tower reassembly with arbitrary parity factors | All 651 four-dimensional subspaces of baseline's rank-six residual; 21,331,317 left parities, exact right kernels | Maximum product-space rank nine; no ≤10-product inverse reassembly in tested subframes |

The semilinear residual search covers the 378 element GF64 input multiplication/Frobenius transformations of the *baseline residual space* (nine distinct translated rank-three spaces per representative, each with seven subframes). It does not cover every imaginable residual space or unrestricted nonlinear circuits. The exact public GF4 scaffold continues to use eight quadratic gates, three norm gates, and nine reassembly gates; the GF8 alternative does not beat those 20. No change to a submitted source is justified. The numerical source scaffold is in R51 evidence.

## 5. Reproduction and integrity

All R52 Python research scripts are under `scripts/research`, C++ under `scripts/native`. The two official synthetic signed-native controls use the authorized original Kickmix Python extension; the six focused unit tests are in `tests/test_axiom_r52.py`. Independent original input KMB hash and full phase ledger hash are in the evidence directory; the large ledger is regenerated locally rather than committed. Compact source-domain arithmetic witnesses, all 1,120 frame witnesses, 13 representatives, 819 subframes and execution receipts are saved there.

Representative reproducible commands from repository root (use pinned original benchmark binary and original Kickmix extension):

```sh
export PYTHONPATH=scripts/research
E=docs/evidence/axiom-r52
S=docs/evidence/axiom-r51/cubic-scaffold.json
python scripts/research/axiom_r52_block_transfer.py /tmp/block.json
python scripts/research/axiom_r52_block_storage.py /tmp/storage.json
python scripts/research/axiom_r52_adjugate_alternative.py "$S" /tmp/adj.json --export /tmp/frames.tsv
python scripts/research/axiom_r52_frame_orbits.py /tmp/frames.tsv "$E/inverse-target.tsv" /tmp/orbits.json /tmp/reps.tsv
python scripts/research/axiom_r52_orbit_spans.py /tmp/reps.tsv "$E/inverse-target.tsv" "$E/reassembly-baseline.tsv" /tmp/spans.tsv
g++ -O3 -std=c++17 scripts/native/axiom_r52_orbit_kernel.cpp -o /tmp/orbits
/tmp/orbits /tmp/reps.tsv "$E/inverse-target.tsv" /tmp/spans.tsv /tmp/proposals.tsv
g++ -O3 -std=c++17 scripts/native/axiom_r52_phase_ledger.cpp -o /tmp/phase
/tmp/phase "$R39PLUS" /tmp/ledger.tsv
python scripts/research/axiom_r52_phase_reduce.py /tmp/ledger.tsv /tmp/drops.tsv /tmp/phase.json
g++ -O3 -std=c++17 scripts/native/axiom_r52_branch_displacement.cpp -o /tmp/displace
/tmp/displace "$R39PLUS" docs/evidence/axiom-r50/r50-retain-duplicates.log /tmp/displacement.tsv
python scripts/research/axiom_r52_gf8_tower.py /tmp/gf8.json
g++ -O3 -std=c++17 scripts/native/axiom_r52_gf8_reassembly.cpp -o /tmp/gf8
/tmp/gf8 /tmp/gf8.tsv /tmp/gf8-proposals.tsv
python tests/test_axiom_r52.py
```

No actual full decoder binary was emitted or modified. The complete candidate acceptance target remains lower measured Q²T (including the same error treatment); at 889Q the incumbent public final must save over 9,989.54 mean active T. A breakthrough requires non-linear chart packing or a fundamentally smaller rational-reconstruction topology, not simply expanding the local rank search again. Hosted CI and hardware verification have not been asserted.
