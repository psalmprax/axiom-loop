# Complete GEO R39+ phase-polynomial audit (bounded no-go)

## Result and provenance

The exact inspected complete decoder is the 900-qubit GEO Swarm100 source, raw KMB SHA-256 `b39c833126cf8720670580f1174e474476265211b7b06cf83c9224a687817d09` (161,250,044 instructions, 317,207 Toffoli-like instructions). This is an actual literal-stream scan, not a reconstruction or a padded narrow decoder.

No certified strict T-like reduction was obtained in this track, so **no candidate binary or new competition score is claimed**. The baseline remains unchanged. This excludes every strict replacement of any subset of 2 through 6 CCZ gates by fewer arbitrary decomposable cubic phase terms inside the specified 90 maximal eligible affine/diagonal windows. It does not exclude larger subsets, nonlinear frame changes, guarded affine effects with changing guard expressions, or whole-circuit rewrites.

## Literal windows and canonical charts

The scanner traversed all instructions, including both operand and classical-condition columns. It partitions at every non-affine operation (including CCX, HMR, reset, classical writes, guarded opcodes, and guard push/pop). Within a window, the outer guard stack may be nonempty but is constant; the phase identity is required on the active branch for every basis input, and is trivially unchanged on inactive branches.

Of 6,473 CCZ instructions, 4,121 are isolated under this conservative partition. The other 2,352 form 84 windows of 25 CCZ and six windows of 42 CCZ. Each window is pulled into the frame immediately before its first CCZ. Linear forms follow CNOT, SWAP, and X; affine constants do not affect the top-degree homogeneous squarefree cubic component. Source Z/CZ gates have degree <= 2 and therefore cannot change this obstruction. The coordinate basis is chosen by deterministic incremental GF(2) elimination of complete linear forms, preserving all linear relations. This gave exactly two canonical charts, of lengths 25 and 42, so exact analysis on each covers all 90 literal occurrences.

The six-subset analysis collapses further by order-preserving canonical coordinate equivalence. Subsets and counts are explicit, not fictional agent executions.

| subset size | unique chart subsets actually calculated | literal occurrence subsets covered |
|---|---:|---:|
| 2 | 1,161 | 30,366 |
| 3 | 13,780 | 262,080 |
| 4 | 124,580 | 1,734,180 |
| 5 | 903,798 | 9,566,928 |
| 6 | 5,422,886 | 46,351,116 |
| Total | 6,466,205 | 57,944,670 |

## Exact obstruction

For a phase over computational-basis bits, its cubic Boolean ANF is a trivector over GF(2). For three linear forms a,b,c the top squarefree cubic component is their exterior product a∧b∧c. Every physical CCZ conjugated by an invertible affine frame contributes one decomposable trivector. Clifford phase repair can alter only degree <=2; it cannot remove an obstruction in the degree-3 component.

For a trivector P, let its support dimension r be the rank of the contraction flattening Λ²V* → V. A sum of k decomposable trivectors has support dimension at most 3k. For any covector x, contraction i_x(P) is an alternating 2-form; its matrix rank is basis-invariant and at most 2 times the number of terms on which x is nonzero. We use both support dimension and the complete distribution of contraction ranks as exact integer invariants.

**Two to four terms.** All pairs have disjoint 3-space intersections, and their support rank is 6. Every three-/four-term subset of chart25 is excluded by support dimension. Chart42 has seven triple survivors with support rank6; each was checked against every one of the 1,395 distinct nonzero decomposable wedges in a 6-dimensional support (the Grassmannian Gr(3,6)(GF2)). None has a two-wedge decomposition. Its 357 four-term survivors have support rank9; a three-wedge representation would necessarily be a direct sum of three 3-spaces. Its nonzero-covector contraction rank distribution must be {2:21,4:147,6:343}. All 357 observed distributions differ.

**Five terms.** The 8,244 surviving support tests comprised 8,197 at rank12, five at rank10, and 42 at rank9. For rank12, four wedges force a direct sum of four spaces; the number of rank2 contractions must be28. None matches. Rank10 with four wedges would admit at least one rank2 contraction by choosing a nonzero covector annihilating the other three spaces, whose span is at most 9; all five actual residuals had zero rank2 contractions. For rank9, the same zero-rank2 observation forces every triple of the four hypothetical term spaces to span all 9. Normalizing three direct components as coordinates makes the fourth the graph (I,I,I), up to invertible block bases. Its contraction-rank histogram is {4:49,6:294,8:168}; neither measured histogram matches. The independent Python survivor replay used 31 unique classes and reproduced the C++ count distributions exactly.

**Six terms.** All 118,573 support survivors were represented by 186 canonical class records, grouped by rank and source chart. For r>12, a hypothetical five-wedge decomposition has at least 5*(2^(r-12)-1) rank2 contractions, because each complement of four terms has dimension at least r-12, and the five annihilator subspaces intersect pairwise only at zero (the entire support is spanned by the terms). Every r=14/15 case, and the 126 chart42 rank13 cases, violates this lower bound. The remaining 100 chart25 rank13 cases have exactly seven rank2 covectors. Five disjoint nonzero annihilator sets with total <=7 force a single annihilator of dimension2 and four of dimension1. For every candidate 2-space in the observed rank2 locus, its contraction planes recover the corresponding 3D wedge; subtracting it yields support10 and zero rank2 contractions, contradicting the preceding four-wedge criterion. All seven candidate lines per class were checked.

For r=12 with no rank2 contraction, every four of five hypothetical term spaces must span all12, so four direct components normalize the fifth to the diagonal graph (I,I,I,I). The resulting histogram {4:70,6:420,8:1925,10:1680} differs from the 21 actual cases. For the other 1,512 rank12 cases, all seven rank2 contractions have combined support W of dimension3. Subtract the unique wedge on W; the residual support B is dimension9 with W∩B=0 and the previously rejected four-wedge rank9 signature. If every four hypothetical term spaces span all12, the diagonal-graph model is impossible by histogram. Otherwise a nonzero covector annihilating four terms produces rank2 contraction in W, so the remaining term has a 2-plane inside W. Projection onto B kills that term, leaving at most four wedges representing the impossible rank9 residual. These cases are therefore excluded.

The seven remaining r=9 subsets are full six-term GF(8)-type blocks, whose all 511 nonzero covector contractions have rank6. A five-wedge representation would force every triple of term spaces to span all9: a nonzero covector annihilating a triple would activate only two terms and have contraction rank <=4. This already rules out <=4 terms by annihilating at most two terms. Normalize the first three spaces as direct components, the fourth as the diagonal graph (I,I,I), and the fifth as (I,A,B). Every triple must span9, requiring A,B,A+I,B+I,A+B invertible. There are exactly 48 possible A or B and 576 compatible pairs. Every pair was independently enumerated, all rejected by a contraction rank different from6 within the first12 nonzero covectors. This completes the bounded six-term obstruction.

## Independent negative semantics checks

A separate native-stream pass attempted to remove CCX compute/uncompute sandwiches by transporting diagonal phases, with exact induced CZ/CCZ repair; none admitted. Another attempted CCX-to-HMR sinking with affine fan-out and inverse-transpose transport of both original control covectors (including affine offsets). The nonlinear extension additionally transports δ=ab through CCX whenever the additional control is provably a member of span(a,b) with known value on ab=1; it allows the delta to toggle a new target exactly when that value entails it. 267,232 unguarded CCX labels were tracked; 14 exact nonlinear delta transfers were accepted locally and 44,924 nonlinear conflicts refused, but all labels eventually encounter a semantic barrier; no safe full HMR sink. These scans are conservative, not complete impossibility proofs.

Eight positive/negative mathematical unit tests passed (including genuine two-to-one and three-to-two compression controls, exact Grassmannian cardinality, direct-sum liveness, arbitrary basis relabeling, and exact support compression/rehydration). The source is frozen and no native candidate replay is claimed.
