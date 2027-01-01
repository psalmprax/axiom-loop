# Mixed-place and direct-product rank study

The exact GF(4096) field polynomial is `0x1053`. The real R6 multiplication kernel has 42 CCX; the objective was a strictly smaller full bilinear tensor rank, without hidden scratch or target-state assumptions. No strictly smaller decomposition was found, and none was promoted into the complete decoder.

## Nine-place GF(8) tensor geometry

Represent `K=GF(8^4)` through a degree-four generator w. Let `f_x(t)` be the degree-at-most-three polynomial over `GF(8)` whose evaluation at w is x. The degree-at-most-six product `f_x f_y` is recoverable from any seven of the nine points of `P^1(GF(8))`. Instead of requiring ordinary field-linear interpolation at seven places, admit arbitrary binary-linear output maps at all nine. Seven baseline maps plus arbitrary `U,V:GF(8)->K` at the two extra places yield maps

`L'_j(t)=L_j(t)+U(lambda_j t)+V(mu_j t)`.

Every condition that a nonzero t is in the kernel of a local map is then `F(tag)=rhs` for an unknown binary-linear F from F2^6 to K. In the nine-place geometry the 63 tags are distinct nonzero vectors. A maximal set of compatible kernel constraints can be extended to a full independent basis of six tags; extending an independent assignment cannot invalidate already satisfied constraints. Thus enumerating every independent six-tag subset gives a complete finite minimization over F. The local binary symmetric projected GF8 multiplication costs for output ranks 0,1,2,3 are exactly 0,3,5,6 (independent enumeration of all seven local rank-one masks proves this table). Cost minimization uses the actual number of constraints satisfied in each local kernel, not arbitrary assumed per-block rank.

The 4032 degree-four generators split under the projective action of PGL2(8) and the field Frobenius into two exact classes, representatives 2 and 18, sizes 3024 and 1008. The study generates all 504 normalized projective matrices and checks the transported elements. A projective variable substitution `(a*t+b)/(c*t+d)`, with degree-three homogeneous polynomial transport, acts invertibly on both input evaluation codes, permutes the nine places, and multiplies their local values by nonzero field scalars (including infinity). Evaluation at the degree-four generator transforms by the corresponding nonzero scalar; the output maps are arbitrary binary linear and absorb these changes. Frobenius likewise permutes/conjugates field coordinates. The rank objective is invariant under these transformations.

The whole union of nine places contains 63 distinct binary symmetric rank-one input masks. Independent exact matrix elimination finds span dimension 48 at both representative charts. The linear map from 63 output coefficients to one target slice has nullity 15. Nine independent local mask relations account for nine dimensions, and the arbitrary U,V contribute another six independent degrees of freedom modulo those relations; their injection follows because they are the maps of the two extra places. Therefore the output-map parameterization exhausts all symmetric decompositions from this mask union, including decompositions not initially presented as ordinary field interpolation. **This is a scoped family, not a global tensor-rank proof.**

Results: 27,998,208 actual independent bases at each of two representatives, 55,996,416 total. Both minima 42, all 28,224 tied independent-base witnesses per representative have seven rank-three blocks and two zero blocks (no partially projected optimum). Counts are actual bases, not distinct maps or agents.

## Direct-product inner GF(8) nonadditivity

The tower uses seven rank-six GF8 multipliers. If two could be jointly represented in rank 11, three disjoint pair substitutions would produce rank39. The actual GF8×GF8 tensor over F2 has 63 binary symmetric mask candidates in dimension 6, six-dimensional target slice space, and 63 distinct nonzero quotient residuals. A rank<=11 support can span at most five independent residual directions. For each independent quotient basis up to dimension five, the search checks every mask in its closure and tests whether its matrix span contains the target. All 7,639,654 independent bases fail, proving symmetric rank12 for this direct product. A separate bounded asymmetric plus/flip trajectory executed 30M attempted transitions with 832,534 accepted. The elementary identity is exact; it did not attain rank11. The negative asymmetric result is a search result, not a proof.

## Mixed binary CRT

For the fixed polynomial chart evaluate the degree<=22 product polynomial at the three rational places (including infinity), one degree-two, two degree-three and three degree-four places, totaling exactly 23 scalar dimensions. Add one redundant degree-five place; its arbitrary binary-linear output map U supplies five free binary variables per output bit. All nonzero local kernel constraints have nonzero tags in F2^5; enumeration of compatible maximal five-tag assignments is complete for this output-map family. For projected symmetric multiplication through degrees1–4 the exact rank costs are `[0,1]`, `[0,2,3]`, `[0,3,5,6]`, `[0,4,6,8,9]`. Degree5 uses deliberately favorable Griesmer lower bounds `[0,5,8,10,11,12]`: a projected rank-r multiplication target has every nonzero scalar slice full rank d, so coefficient supports form a binary linear code of dimension r and minimum weight >=d. This permits a conservative negative result without claiming exact degree-five tensor ranks. All six irreducible quintic options were tested, 23,323,131 independent bases each, 139,938,786 overall; the optimistic rank lower minimum remained 45 for all. This excludes only the specified chart and place set, not arbitrary algebraic curves.

## Plane exchanges and native verification

A complete three-dimensional binary subspace has seven nonzero linear forms, and the XOR of their seven symmetric rank-one matrices vanishes. Adding an output vector to all seven coefficients is an exact tensor identity. Across 802 rank42 seeds (two real R6 charts normalized plus 800 independently verified GF8 projective chart seeds), 750,000 accepted neutral plane moves were tried; 180,000 accepted cross-block moves (21,535 downward/140,391 neutral/18,074 upward) also explored rank up to45. No rank below42 was found. These are bounded searches, not lower bounds.

Two explicit rank42 decompositions for the two projective classes were constructed and compared against the actual linked R6 tensor charts. A separate C++ long-division implementation verified all 16,777,216 multiplication pairs per candidate. Exact Boolean ANF verifies the full dirty-target/source mapping on all 2^36 assignments at each of two source charts, plus 2,048 fresh literal dirty-state replays per candidate/chart and a rejected omitted-gate control. Both candidates preserve 42 CCX, use 36 wires and no scratch, but their simple native frames have more CX than the 321/329-CX incumbents. No candidate promoted.

## Reproduction

All files are in one directory and `rank-r6-fixture.json` contains the exact R6 source tensor payloads, with bound original receipt hash. `portfolio.py`, `place_search.py`, and `binary_places.py` regenerate input tables. C++ helpers use a C++17 compiler. Reproduce the actual runs from this directory:

```sh
python portfolio.py
python place_search.py
python binary_places.py
for n in place_exact product_pair product_flip binary_places plane_walk plane_anneal; do g++ -O3 -std=c++17 "$n.cpp" -o "$n"; done
./place_exact place-input.txt place-best2.txt >place2.log
./product_pair product-pair-best.txt >product-pair.log
./product_flip product-pair-seed.txt product-asym-best.txt 14 15000 >product-flip.log
./binary_places binary-place-input.txt binary-place-best.txt 0 >binary-place.log
./plane_walk seeds.txt plane-best.txt 44 3000 >plane.log
./plane_anneal seeds.txt anneal-best2.txt 45 1000 >anneal2.log
python rank_study.py
```

`rank_study.py` binds the generated logs/source hashes, regenerates the local rank checks and projective class coverage, and reruns the independent multiplication/native proofs. It intentionally does not rerun the six expensive exhaustive/walk campaigns when assembling the receipt. Result `receipt/rank-study-result.json`. This work is an engineering result and several finite scoped negative theorems; it does not establish a general Langlands correspondence, absolute shtuka, or quantum computer advantage.
