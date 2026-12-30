# Rank-four split discriminant anti-isometry atlas
## Exact 16-billion analytic typed domain; independent executed subdomain

### 1. Typed graphs, not raw numerical IDs

For every integer m≥1 let L_m be the even indefinite rank-two lattice
with Gram U(m)=mJ, J=[[0,1],[1,0]]. The rank-four orthogonal sum
L_m ⊕ L_m has signature (2,2), determinant m^4. Each labeled summand
has discriminant module D_m=(Z/m)^2, quadratic form

    q(x)=x_1 x_2/m mod Z,
    b(x,y)=(x_1 y_2+x_2 y_1)/m mod Z.

Every 2×2 matrix A=[[a,b],[c,d]] with 0≤a,b,c,d<m defines a different
embedded graph H_A={(x,Ax):x∈D_m}. Indeed its first projection is the
identity, so equality of graphs is equivalent to equality of actual
linear maps. The graph has order m², exactly the square root of the
rank-four discriminant order; this is a genuine typed gluing input,
not an ID nonce. We keep the two labeled summands and their coordinates
fixed, not quotient by their automorphism/isometry groups.

The analytic domain consists of all m=1..151 and the exact lexicographic
prefix of 38,364,404 of the m=152 matrices. The full completed fibers
contain Σ_{m=1}^{151}m^4=15,961,635,596 maps; the prefix brings the
total to 16,000,000,000. The local rank of a case is

    Σ_{j<m}j^4 + (((a m+b)m+c)m+d),
    Σ_{j=1}^n j^4 = n(n+1)(2n+1)(3n²+3n−1)/30.

This is a bijection from actual graph maps in the domain to local
IDs 0..15,999,999,999. If the campaign assigns global IDs 48,000,000,000
through 63,999,999,999, prefix this local rank by that offset.
No classification changes under the choice of ID.

### 2. Exact anti-isometry criteria

The graph H_A is quadratic-isotropic exactly when

    ac=0, bd=0, ad+bc=−1                (mod m).

Proof: q(x)+q(Ax) has numerator ac x_1² + bd x_2²
+(1+ad+bc)x_1 x_2. Its vanishing for all x is equivalent to
the three coefficients vanishing, by testing e_1,e_2,e_1+e_2.
Over any ring Z/m this reasoning is exact; it does not depend on
division by 2 or polynomial interpolation over a field.

The graph is bilinear-isotropic exactly when

    2ac=0, 2bd=0, ad+bc=−1              (mod m).

This is the matrix equation J+A^T J A=0. Taking determinants gives
(det A)²=1 mod m, so det A is a unit. Thus every admitted graph is
an actual (bilinear or quadratic) anti-isometry, and is primitive
with respect to each original orthogonal summand: it meets both
pure discriminant summands only at zero, because both projections
are injective. For m=1 all groups are trivial and the unique graph
satisfies these conclusions.

The three mutually exclusive classes are:
- even pass: quadratic-isotropic graph, yields even unimodular gluing;
- counterexample: bilinear-isotropic but not quadratic-isotropic graph,
  valid odd integral gluing but witnesses failure of a bilinear-only
  evenness criterion;
- refusal: not bilinear-isotropic, no integral overlattice gluing.
These are mathematical outcome classifications, not oracle failures.

### 3. Complete local classification and exact counts

Fix R=Z/p^e, e≥1. The cross condition ad+bc=−1 is a unit. At least
one of ad or bc is a unit in the local ring.

For quadratic isotropy, if ad is a unit then a,d are units; ac=0
forces c=0 and bd=0 forces b=0, with d=−a⁻¹. If bc is a unit the
analogous antidiagonal form has b unit and c=−b⁻¹, a=d=0.
The two disjoint families give exactly 2 φ(p^e) anti-isometries.

For odd p, 2 is invertible, so bilinear isotropy and quadratic
isotropy coincide. For p=2 and e≥2, 2ac=2bd=0 means ac,bd belong
to {0,2^(e−1)}, which are even. In the ad-unit branch both a,d are
odd and b,c∈{0,2^(e−1)}. Since b c=0 mod2^e for e≥2, d=−a⁻¹.
The offdiagonal entries are independently zero or half modulus.
The symmetrical bc-unit branch allows a,d independently zero/half,
with c=−b⁻¹. Both disjoint branches have 4 φ(2^e) each.
Thus bilinear anti-isometries number 8 φ(2^e), of which 2 φ(2^e)
are even. For p=2,e=1 the self bilinear equations vanish automatically,
and the cross condition is det A=1 over F_2: all six GL_2(F_2)
maps, whereas only identity and exchange satisfy q isotropy.

CRT applies coordinatewise to all four entries and all congruences;
it is an actual bijection of map sets, not just an order calculation.
With ω(m) the number of distinct primes,

    E(m)=2^ω(m) φ(m),
    B(m)=E(m) × {1 if m odd;
                 3 if v_2(m)=1;
                 4 if v_2(m)≥2}.

Define E(1)=B(1)=1. These count full-modulus even and bilinear
anti-isometries exactly. For each of m≤151, even=E(m),
bilinear-only=B(m)-E(m), nonintegral=m^4-B(m). For m=152 prefix,
enumerate only the explicitly admitted primary CRT products, convert
to exact canonical matrix rank and clip at the prefix limit;
the complement count is exact by elementary set cardinality.
No rejected map needs individual execution for this analytic proof.

A separate global row-congruence enumeration verifies completeness
without primary templates. Fix actual first row (a,b). The bilinear
self conditions are equivalent to c being a multiple of
m/gcd(2a,m) and d a multiple of m/gcd(2b,m). For each c write
d=s k, then solve

    (a s) k ≡ −1−b c (mod m)

by the ordinary linear congruence gcd criterion and modular inverse
of the reduced unit coefficient. This enumerates *exactly* every
bilinear-admissible graph, independently of any CRT template proof.
certificate.py verifies exact set equality of both methods and
hashes the sorted admitted rank+classification list for every modulus,
also for the final clipped prefix. This is a compressed exact
analytic certificate of all 16B classified graph maps.

### 4. Constructive rank-four gluing and integral primitive embeddings

The original Gram is diag(mJ,mJ). In rational coordinates, let
x_i=(J e_i,J A e_i)/m, i=1,2, and let f_1,f_2 be the original
basis of the second summand. These four vectors are an explicit
basis for the full inverse image of H_A in the dual lattice:
they include all graph-lift generators; m x_i minus appropriate
second-summand vectors yields J e_i of the first summand. The
basis determinant has absolute 1/m² and hence the index is m².
Its actual Gram is

    G_A = [[(J + A^T J A)/m, A^T],
           [A,                   mJ]].

Direct product of the rational basis numerator with the original
Gram gives this formula, including the offdiagonal blocks.
It is integral precisely under the bilinear conditions, even
precisely under the quadratic conditions. The determinant is
m^4/(m²)^2=1; the signature remains (2,2). Thus every admitted graph
gives an actual unimodular overlattice with both summands primitive.
The rank-four lattice is even iff quadratic isotropy holds.

In every even case there is a constructive U⊕U isometry:
the original e_1 in the first summand pairs to 1 with x_1,
and is isotropic. Replace x_1 by x_1−(x_1²/2)e_1; this is integral
and makes its norm zero. The resulting pair spans a unimodular
hyperbolic plane, and the orthogonal projection splits the
integral lattice as U plus its complement. The complement is
even unimodular signature (1,1), hence a binary indefinite even
lattice with absolute determinant 1. The primitive rational
null-vector normal form gives a literal U basis there as well.

rank4.cpp does not simply invoke the classification: it constructs
the rational graph basis, computes actual Gram entries and determinant,
completes the primitive e_1 coordinates to an integer basis by
extended gcd, projects its remaining generators orthogonally to the
first hyperbolic plane, constructs the second primitive null pair,
and checks the resulting 4×4 integer basis determinant ±1 and
full transformed Gram U⊕U. Every analytic allowed map in the 16B
domain is literally constructed; every even one receives the explicit
U⊕U certificate. The integral-bilinear-only cases have an odd diagonal
in the checked basis, so no integral change of basis could make the
lattice even.

### 5. Sharp concrete obstructions and scope

With m=2, A=[[1,1],[0,1]], the graph meets both pure summands trivially,
has order 4 and satisfies bilinear anti-isometry. But bd=1 mod2,
so q(e_2)+q(Ae_2)=1/2 is nonzero. Its lattice is unimodular integral
but odd. This is an actual parity obstruction with the same ambient
discriminant groups and graph order as a genuine even anti-isometry
(e.g. A=I for m=2). For any m, A=0 gives an order-m² graph, but for
m>1 the cross pairing 1/m is nonintegral; order alone is insufficient.
For a 2-power modulus e≥2, the half-modulus offdiagonal switches
exactly expose the six extra bilinear branches per φ(2^e).

The theorem classifies transverse graph gluings of two labeled split
rank-two discriminant modules (rank-four ambient); it does not
classify all non-transverse Lagrangian subgroups, arbitrary higher-rank
lattices, or indefinite discriminant modules with nonsplit rational
structure. The graph atlas is constructive and independent of a
particular real coordinate system, but no general arithmetic-scheme
or absolute-shtuka compatibility is asserted. The algebra is standard
finite quadratic-form/CRT theory specialized and verified here; no
mathematical priority claim.

### 6. Analytical coverage is not execution count

The native C++ executable runs direct pairing vs independent local
template classification on every matrix for m≤64, every matrix
in the entire clipped m=152 prefix, and 8,192 distinct coprime-stride
ranks for every m=65..151. For the sample, step is the least odd
integer≥31627 coprime to m^4, start=m²·271 mod m^4;
multiplication by step is a permutation modulo m^4, and 8192<m^4
proves uniqueness. The direct panel has 262,301,460 actual typed
cases, not 16B. Both exact criteria agree on every executed matrix;
complete direct fibers also reproduce the analytic counts.

Additionally every analytically admitted graph (52,147 cases) is
explicitly reconstructed and dual/primitive pairing conditions verified;
24,760 even cases are literally isometric to U⊕U. These overlap the
direct panel on 8,449 cases. The exact unique union actually tested
is 262,345,158 typed cases, containing all 24,760 even, all 27,387
bilinear-only, and 262,293,011 nonintegral refusals. The remaining
15,737,654,842 nonintegral graph maps are covered analytically by
the exhaustive congruence classification, not individually executed.

certificate.py uses independent global-row congruence enumeration:
1,182,180 explicit first-row pairs and 5,927,600 candidate c values,
53,119 complete bilinear-admitted matrices before prefix clipping,
152 exact comparisons of allowed sets (CRT vs row solver) and rank
hashes. These are certificate operations, not additional million
count increments. replay.cpp separately checks actual matrix panel
against the global-row generated admitted sets and hashes actual
rank/class streams per modulus.

Native sources, receipts, analytic per-modulus counts, actual per-modulus
counts and hashes, independent admitted rank certificates, and explicit
witnesses are small reproducible files. No raw 16B case materialization
or claim of 16B individually executed tests is made.
