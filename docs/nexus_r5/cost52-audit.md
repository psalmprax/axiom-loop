# R5 complete 889Q Cost52 bounded negative optimization audit

The original Cost52 donor is a complete 889Q decoder of 55,831,241 instructions,
334,716 static Toffoli-like gates, SHA256
`2279b0f8f7162783ef23529f09a835bb1938127480e743aaea6164a151b36060`.
No source/competition kit modifications.

## R4 terminal invariant applicability

R4's leading-coefficient identity D35*nB=1 was proved for the selected,
nonzero-nB, P32-zero experimental component borrowing the d-word storage at
donor prefix seam 15,220,793. Its precondition is essential; for arbitrary
initial d0 the identity is D35*nB=d0. The complete donor does not contain the
literal joint selector forward or roundtrip opcode signatures (297,390 and
678,012 instructions), borrowed endpoint (183,181), or normalizer (21,662).
All four full-stream literal matches = zero. This demonstrates that the scoped
R4 guard removal is not a literal splice into Cost52, **not** absence of every
semantically equivalent subcircuit. The alternate coherent terminal/closing
architecture remains unresolved.

## Independent non-overlapping optimization classes

1. **Commutation pair scan** over the complete opcode/operand stream, in
   unchanged classical guard scopes, allowing CCX cancellation, common product
   fanout, common factor at one target, or cubic phase cancellation when
   controls remained unchanged and target unread. 325,330 CCX and 7,994 CCZ;
   766,406 candidate comparisons; zero certified wins. This is a conservative
   latest-predecessor search, not every possible gate pair.
2. **Bounded nonlinear Boolean ANF support scan**: exact XOR/product in the
   Boolean ring (idempotent monomials), up to 8 terms and degree4, with fresh
   independent atoms on overflow. Tracks scratch and registered input
   supports, explicit conditions, conservative independent push guards, and
   measurement/reset value semantics. Checks zero/constant products, linear
   implications, available product-wire reuse, zero/quadratic phases and
   trivial/linear controlled swaps. All 334,716 nonlinear gates examined;
   zero certified rewrites. The frequent overflow weakening means no global
   no-go result. Counts and scope in anf.log.
3. **Affine diagonal cubic-phase triple/quadruple rank certificate.**
   7,994 actual CCZs scanned, permitting only affine CX/SWAP/X transports and
   harmless diagonal gates between selected phases in one guard scope.
   Extracted 504 triples and 756 quadruples. The top cubic ANF term is an
   exterior trivector; each CCZ on three independent affine linear forms
   contributes one decomposable 3-vector. Clifford quadratic or linear terms
   cannot change the cubic part. Contraction rank is the dimension of minimal
   supporting subspace; an m-term sum has support dimension ≤3m.

   * Triple contraction ranks: 18 rank6, 18 rank7, 468 rank8. Support >6 rules
     out 3→2. For the 18 rank6 groups (4 distinct tensor signatures), enumerate
     **all 1,395** 3-dimensional subspaces of GF(2)^6 via unique RREF, testing
     whether the complement is decomposable. Zero ≤2 decompositions.
   * Quadruple contraction ranks: 108 rank8, 648 rank10. Support >9 rules out
     4→3. For the 108 rank8 groups (43 unique signatures), enumerate all
     **97,155** 3-dimensional subspaces of GF(2)^8 as a first summand.
     4,177,665 exact first-summand trials; 43 complements have support rank≤6.
     Independently project each residual onto its supporting 6D space using
     a linear retraction, then enumerate the 1,395 rank6 3-planes to test
     ≤2 decomposition. Zero successful ≤3 decompositions. A constructed
     rank8 three-summand positive control returns 21 decompositions, and a
     rank6 two-summand control is also correctly recognized.

Projection to the minimal support loses no possible decomposition: any
representation in a larger vector space retracts linearly onto the support,
and exterior powers preserve decomposability (possibly yielding zero).
Thus these are exact negative certificates for the scoped affine diagonal
CCZ representation, not a proof of globally minimal Toffoli-like cost,
not an obstruction to new gate families or nonlocal architectures.

## Admission

No valid strict Cost52 nonlinear rewrite found. No alternative whole decoder
binary was built or tested; a fresh official run of unchanged inputs would
not establish progress. The previous Cost58 full candidate is not replicated
or promoted here. No benchmark or score change is claimed. The 887Q experimental
terminal/amplitude work is separate.

Reproduction: pinned user-provided Cost52 in r5-quantum/assets/f1cost52.kmb.
Compile each C++ scanner with g++ -O3 -std=c++17. Invoke scanners with source
path and TSV output. Run phase_rank.py, verify_phase_rank.py, then search_rank8
with rank8-signatures.txt. Run search_rank8 on rank8-positive-control.txt.
The read-only input artifacts are excluded from this evidence directory.
