# Frobenius-local inverse/norm track — exact scoped result

The Galois action and descent computations below are inspired by the project’s partial-shtuka/Langlands bridge. They are ordinary finite-field identities, not a proof of absolute shtukas or Langlands reciprocity. No competition submission, complete decoder width, or full decoder score changed. The actual existing GF64 20-T/12Q consuming inverse and 65-T/24Q parent remain benchmarks for their full contracts.

## Positive: direct trace projection of relative norm

With the pinned native GF(4096) (modulus 4179) and GF(64) (modulus 67), the quadratic tower is `x=a+bθ`, `θ²+θ=δ=42`. The exact relative norm is

`N(x)=x*x^64=a²+ab+δ*b²`.

If the consumer needs only `Tr_{GF64/GF(2^k)}(λ*N(x))`, rather than the six-bit full norm, use the perfect pairing `B(a,b)=Tr(λab)` for nonzero λ. Choose a basis `e_i` over the subfield and its B-dual `d_i`. For `a=Σ a_i e_i`, `b=Σ b_i d_i`, the nonlinear part is only `Σ a_i b_i` over the subfield. Squared terms and trace are GF2-linear. Pure reversible parity transforms before/after each product use no extra scratch qubits; dirty destination is toggled by the projection. No measurements or phase gates are involved. The entire circuit is a positive permutation matrix, so exact all-basis readback proves the corresponding unitary action, not merely its computational-basis measurement statistics.

| Projection | Existing native rank-15 tensor projected directly (not materialized full norm) | New cost | Native representative pairs | λ-weighted T total |
|---|---|---:|---:|---:|
| GF2 | 6,8,10 | 6T/13Q | 63 | 480→378 |
| GF4 | 9,12,15 | 9T/14Q | 21 | 720→567 |
| GF8 | 12,14 | 12T/15Q | 9 | 840→756 |

Sum across all weighted λ projections 2040→1701 (16.62% lower), **not a full-decoder gain**. GF4/GF8 use one native representative for each orbit under nonzero scalar multiplication in the subfield. All 189 weighted maps are independently synthesized and exhaustively checked on all 64×64 bilinear input pairs before representative selection (774,144 comparisons). The exact full native tower norm was cross-checked against 4,096 original field powers. Both literal native baseline and candidate were emitted/read back for each representative, testing every 4,096 input word and every dirty output value: 2,310,144 native lanes and no value or phase errors. Independent literal KMB readback replayed all 2,310,144 bitplane lanes again, and all 93 omitted-CCX controls were detected. Wrong λ detected on 2,080/4,096 inputs. The stronger baseline can cancel unneeded tensor terms, which is why some representative costs tie. No occurrence in a complete decoder has been identified, so this is not a drop-in replacement for a six-bit full-norm call.

For scalar projection, the pairing has rank 6 so any single-layer bilinear rank-one realization needs ≥6 products, attained here. For two-dimensional GF4 projection, every nonzero dual direction again has rank6; if r binary products realize both outputs, each term appears in exactly two of the three nonzero output masks (or none), so 2r≥18. Thus r≥9, attained here within the bilinear layer. No analogous optimality is claimed for the 12T GF8 projection.

Moreover a six-coordinate full relative norm has all 63 nonzero Boolean quadratic polar forms of rank12. For r products of affine original-input forms, assign each term its 6-bit output vector. Each nonzero output mask must select ≥6 products, giving a binary linear code of length r, dimension6 and distance≥6. If r≤14, total nonzero codeword weight ≤32r gives minimum distance d in {6,7}. Puncturing on the support of a weight-d word leaves a dimension5 code of length r−d≤8 with distance≥ceil(d/2)≥3: the two coset representatives v and v+c imply this directly. Its disjoint radius-one spheres violate `32*(n+1)≤2^n` for n≤8. Thus r≥15 for the full single-layer norm; the native rank15 construction is optimal **under precisely that architecture**, not a universal bound on nonlinear sequential circuits.

## Exact new inverse obstruction using Galois orbits

For GF64→GF4 cubic descent, `A(x)=x^20`, `N(x)=x^21`, `inv(x)=A(x)N(x)^2=x^62` including x=0. Prior GEO R10 gave eight affine quadratic products for adjugate, three norm products and nine reassembly products; the prior reported 460-chart search considered only an affine first factor across charts, or all factors on one chart. New canonical exact plane census over the 651 distinct nonzero decomposable quadratics, quotient by affine and adjugate coordinate span, reconstructs **1,120 admissible 8-product supports**. The independent enumeration of all 43,435 projective planes in the 9-dimensional quotient agrees exactly. No ≤7 support was found. The prior 460 count was incomplete; the older order-dependent filter is not used as a coverage claim here.

The 378 transformations `x ↦ c*x^(2^k)` for c nonzero and k=0..5 preserve the affine, adjugate and norm coordinate spans. Their explicit action partitions 1,120 supports into 13 disjoint orbits of sizes 126,126,126,126,126,126,42,126,42,63,7,21,63. At each representative every nonconstant first factor over the 14 independent input/product coordinates was tested, allowing arbitrary mixed affine and quadratic factors. For each of 16,383 directions, a linear solver tests whether any of the three nonzero norm quotients can be expressed by multiplying a second arbitrary factor. Actual 638,937 target checks; explicit orbit transport covers 55,046,880 target checks (18,348,960 first factors) across all supports. Zero hits, so no two-product norm suffix is possible on these fixed eight-affine-product adjugate supports: a first independent added product would have to belong to the two-dimensional norm quotient. This does not exclude other architectures.

Separate exact suffix screen: on all 64 reachable `(x^20, x^42)` pairs, quotient of six inverse outputs by affine available values has rank6; 10,795 distinct affine-product atoms fall into 10,375 quotient buckets. No atom lies in target span. All rank≤7 one-direction extensions and 52,165,575 two-direction extensions (2,730 passed cardinality prerequisite) contain no full target support. Thus no six-to-eight **parallel affine-factor** product reassembly in that restricted valid-domain contract. Mixed sequential suffixes remain open. No 19T consuming inverse is claimed.

## Reproduction

```
python langlands-ccx/inverse/adjugate_orbits.py langlands-ccx/inverse/orbits.json langlands-ccx/inverse/orbits.txt
g++ -O3 -std=c++17 langlands-ccx/inverse/norm_orbits.cpp -o langlands-ccx/inverse/norm_orbits
langlands-ccx/inverse/norm_orbits langlands-ccx/inverse/orbits.txt langlands-ccx/inverse/norm-orbit-result.json
python langlands-ccx/inverse/cubic_suffix.py langlands-ccx/inverse/suffix-result.json
PYTHONPATH=r5-quantum/assets/contest/contest/kickmix:r5-quantum/assets/arithmetic/arithmetic /usr/bin/python3.13 langlands-ccx/inverse/projected_norm.py langlands-ccx/inverse/projected-output
PYTHONPATH=r5-quantum/assets/contest/contest/kickmix /usr/bin/python3.13 langlands-ccx/inverse/verify_projection.py langlands-ccx/inverse/projected-output
```

Authorized native simulator pinned SHA `c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e`; original arithmetic source `tower_inverse.py` SHA `4b3956a1e02a0e61c2daf983c9a556a5997774d012267bd4ca17c94a8463027e`. The original Apache-2.0 arithmetic code is not redistributed here. All sources, generated KMBs, and receipts are local research artifacts.
