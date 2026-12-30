# Embedded finite-prime local-global atlas for rational lattices

## The reconstruction criterion

Let C≅Z^n be a fixed ambient lattice (e.g. the saturation of a rational
subspace together with an integral basis). Let N≥1 with prime factorization
N=∏p^a. For each p|N supply an **embedded** submodule
U_p⊂C/p^a C, specified by exact finite generator residues in the same ambient
coordinates. There is a unique lattice L satisfying

  NC ⊂ L ⊂ C,     image(L mod p^a C)=U_p
  and               L = { x∈C : x mod p^a C ∈ U_p for all p|N }.

The condition NC⊂L is essential: without it, reductions at the listed
prime powers do not uniquely encode the source lattice. The theorem requires
full prime support for the declared N; when N=1 the atlas is empty and L=C.
The constructor creates

  L = span_Z [ N I_n | e_p G_p for p|N ],
  e_p = (N/p^a) ((N/p^a)^(-1) mod p^a) mod N,

where G_p columns lift generators of U_p. The idempotent e_p is 1 modulo p^a
and 0 modulo every other listed prime power. Hence the constructed lattice
maps exactly onto ⊕ U_p under C/NC ≅ ⊕ C/p^a C. Surjectivity onto the stated
direct sum follows by independently lifting each local residue and summing
the e_p-scaled lifts. Conversely all columns lie in the simultaneous
preimage; the discrepancy between any two lifts is in NC. This proves
equality, not just determinant agreement.

Let L_p be the inverse image of U_p in C. Then

  C/L ≅ ⊕ (C/p^a C)/U_p,
  [C:L] = ∏ [C:L_p].

The decomposition follows by quotienting the explicit CRT isomorphism by
⊕U_p. Individual local Smith invariants give abstract local quotient
groups, but do not determine their embeddings in C; that missing data is
necessary to reconstruct L itself.

## Minimal conductor atlas (not just fixed-N replay)

For each p|N define e(p) as the least k≥0 such that
p^k C ⊂ L_p, equivalently p^k(C/p^a C)⊂U_p. This exists with 0≤k≤a.
Then N_min=∏p^e(p) is the smallest positive conductor of L (generator of
{t∈Z:t C⊂L}). Indeed the exponent of C/L is the lcm of local quotient
exponents, and each p-primary exponent is precisely p^e(p).
If e(p)=0 the chart has U_p=C/p^a C and contributes no condition.
If e(p)<a, reduce G_p modulo p^e(p); because p^e(p) C⊂L_p,
the resulting inverse image is the same L_p. These reductions preserve
L exactly while eliminating provably redundant prime charts and residue
precision.

Given basis matrix B of L in C, an independent global formula is

  N_min = lcm denominators of entries of B^(-1);

t C⊂L iff tB^(-1) has integral entries. This criterion does not depend on
selecting a Smith basis or counting rank. The implementation uses local
integer triangular membership to find all exponents first and independently
checks the inverse-denominator formula, then rebuilds from reduced charts.

## Rational denominators, coordinate gauge

For a rational lattice Λ=(1/D)L inside C⊗Q, D>0 fixed, the above atlas for
L plus D uniquely reconstructs Λ. A point x∈C⊗Q belongs to Λ iff Dx∈C
and Dx passes all local membership tests. D and N have distinct roles;
primes in D are not automatically restrictions on L. If chart coordinates
are scaled by a positive integer t, use (t L,t D,t N); the rational lattice
is unchanged but its integral index scales by t^n. Under a unimodular ambient
coordinate matrix V∈GL_n(Z), residue generators transform as V G_p modulo
p^a, and the reconstructed lattice is V L. The proof is literal congruence
covariance and CRT uniqueness. General rational non-unimodular maps are
not permissible coordinate changes without tracking induced lattice/index.

There is also a canonical smallest denominator for Λ:
  D_min = D/gcd(D, all entries of B),   B_min = B/gcd(D, entries B).
This is the lcm of the denominators of every coordinate of the rational
basis B/D; D'Λ⊂C iff D' makes all its generators integral. Since the property
is basis-independent, this is a genuine minimal denominator, not fitted
precision. After this reduction, recompute the smallest conductor of B_min.

## Explicit failures of weaker representations

1. **Prime omitted:** if U_p is proper, silently replacing it by the full
   module enlarges L by the exact factor [C:L_p]. In C=Z², N=6,
   U_2={x≡0 mod2} and U_3={y≡0 mod3} give L=2Z⊕3Z. Omit the
   2-chart and (1,0) becomes admissible. A missing prime with a proper
   condition cannot be inferred from rank.
2. **Embedding lost:** at a fixed p^a, the local lattices
   p^a Z⊕Z and Z⊕p^a Z have the same quotient Z/p^a and same
   determinants, but (1,0) distinguishes them. This persists through
   arbitrary ambient unimodular charts and any common rational scaling.
3. **Wrong conductor:** L=2Z⊕Z with N=1 is not covered; its reduction
   mod1 is indistinguishable from C. The source admission checks
   N B^(-1) integral before extraction; otherwise refuses.
4. **Wrong denominator:** the same numerator lattice with D=1 and D=2
   generally represents different rational lattices; D cannot be dropped.
   A nonintegral scaled coordinate Dx is refused before residue tests.

## Independent tests and bounds

1,600 distinct literal input cases IDs4800–6399: 1,000 reconstructions
from independently constructed full-rank source lattices, 200 independent
local-only arbitrary embedded subgroup families (including zero generator
and rank-deficient local charts), 200 invalid-support / exponent / residue /
conductor refusals, 200 counterexamples (100 missing proper prime, 100
identical abstract quotient with wrong embedding). Dimension 2–4.
The oracle evaluates gcd of **literal maximal integer minors** via
independently implemented fraction-free Bareiss determinants, verifies
embedded inclusion of all reconstructed basis vectors in all original
local modules, determinant index and 7,200 independent membership probes.
These facts together prove equality with the unique simultaneous
preimage; no source normal form is trusted by this oracle.
Additional explicit additive subgroup closure and full residue-space
enumeration bypass both determinant and normal-form machinery on bounded
spaces. Unimodular covariance and rational scaling are checked for every
valid case. Local minimal-atlas and independent global denominator formulas
are checked for every valid case. All auxiliary replay evidence remains in
the same counted cases; it does not inflate the 1,600 count.

The module is intentionally finite, bounded integer arithmetic. It does
not prove new number-theoretic CRT results, arbitrary number-field or
adelic stack descent, archimedean compatibility or full absolute shtuka.
The contribution is an exact executable embedded atlas, certificate,
minimal-support algorithm, and concrete gluing/precision obstruction.
