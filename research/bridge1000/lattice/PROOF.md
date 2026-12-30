# Integral saturation and embedded gluing theorem

## Scope and theorem

Let L,M be arbitrary finitely generated integral sublattices of Z^n (not
necessarily primitive), with saturated lattices
A = (L ⊗ Q) ∩ Z^n and B = (M ⊗ Q) ∩ Z^n.
Define I=A∩B, J=L∩M, H=A+B, K=L+M, C=sat(H).
The six quotients A/L, B/M, I/J, H/K, C/H, C/K are finite; the zero-rank
case is the trivial finite module. There are canonical exact sequences

  0 → I/J --x ↦ (x+L,−x+M)→ A/L ⊕ B/M
    --(a,b) ↦ a+b+K→ H/K → 0,

  0 → H/K --inclusion→ C/K --quotient→ C/H → 0.

Proof: saturation inclusions have finite indices in equal-dimensional
rational spaces. The intersection also has equal rational rank because
denominators can be cleared simultaneously. The first map is injective
since its kernel in I is J. The sum map is onto by definition of H,
and annihilates the first map. Conversely if a+b=l+m then a−l=m−b is
in I and represents the pair modulo L,M. The second exact sequence is
the quotient of nested lattices K⊂H⊂C. No real metric or chosen basis is
used. This proves both sequences for arbitrary rank or codimension.

For every prime p, primary decomposition preserves exact sequences
(annihilator Bezout idempotents give complementary p-primary summands).
Hence the finite module Z_(p)-lengths satisfy

  ell_p(A/L)+ell_p(B/M)=ell_p(I/J)+ell_p(H/K)
  ell_p(C/K)=ell_p(A/L)+ell_p(B/M)-ell_p(I/J)+ell_p(C/H).

Summing lengths weighted by log(p) yields the exact integral-index identity;
this is the nonprimitive gluing term missing from a saturation-only
description. It is not a new independent real-angular height identity.

## Constructive embedded certificate

Choose integer bases for A,B,I,H,C (not an orthogonal frame). Let X and Y
be coordinate matrices of the generators of L and M in A and B. Let P,Q
be the inclusion matrices of I into A and B. Then the presentation

  R = [[X,0,P],[0,Y,−Q]],

has coker(R) ≅ H/K. If G is the column-coordinate sum map A⊕B→H and
N is the concatenated K generator matrix in H coordinates, then
G R = [N | 0]. The diagonal I inclusion has primitive image: it is
exactly ker(G), and G maps onto the free abelian module H. This condition
is checkable by its unit Smith factors.

Let E be the inclusion H→C, in integer bases. The other quotient is

  C/K = coker(E N),   C/H = coker(E).

Thus the pair of matrices E,N, not merely their separate invariant
factors, is sufficient to reconstruct every p-primary extension and
the global torsion group. Under a basis change of H by U and C by V,
both unimodular, E becomes V^-1 E U and N becomes U^-1 N; their product
changes by V^-1. Generator basis changes likewise right-multiply by a
unimodular matrix. Smith factors and all p-primary conclusions survive.
A nonunimodular change need not preserve the lattice and is inadmissible
as an integral coordinate transformation.

Smith decomposition S D T diagonalization provides saturation basis
S^-1[:,0:r] and integral kernel T[:,r:] (using D=S generator T).
Applying the kernel of [A,-B] gives primitive or nonprimitive
intersection exactly, without dividing by rational-coordinate denominators.

## Sharp obstruction: group summaries do not encode extensions

Take Z^3 with A=<e1,e2>, B=<e1,e2+2e3>.
Then H=<e1,e2,2e3>, I=<e1>, C=Z^3.
Compare two configurations, with the same M=<2e1,e2+2e3>:

  L_split=<2e1,e2>,
  L_nonsplit=<e1,2e2>.

In both configurations A/L, B/M, I/J, H/K, and C/H are all Z/2.
Nevertheless K_split=<2e1,e2,2e3>, giving C/K_split=(Z/2)^2.
For K_nonsplit=<e1,2e2,e2+2e3>, the last 2x2 determinant is 4 and its
entries have gcd 1, so C/K_nonsplit=Z/4. Both have total index 4,
but the 2-primary filtration and group exponent differ. This is a
counterexample to any bridge that stores only ranks, total heights, or
abstract invariant factors of the separate input quotient modules.
Replacing 2e3 by d e3 for even d yields Z/2⊕Z/d versus Z/(2d).
Full embedded E,N is necessary in this sense; no claim that this
particular representation is uniquely minimal.

## Validation

run.py constructs 120 valid cases of rank 3–5 in ambient dimension 3–6,
20 deliberate tampered Smith-factor claims (same rank), and 20 distinct
pairs of the above obstruction, with literal integer ambient and
generator unimodular changes. Independent direct model: fixed analytic
intersection e1 and sum basis e1,e2,d e3 plus unused/independent axes,
all Smith invariant factors recovered from gcds of all minors via an
independent pure-integer Bareiss determinant, no Smith decomposition.
presentation.py checks the actual extracted basis-map matrices,
primitive kernel relation, Smith factors of complete gluing
presentations and determinant-gcd oracle again. Case IDs 480–639.

The exact sequences and Smith/minor methods are classical lattice and
module algebra. The contribution here is explicit bridge integration,
proof-producing invariance and a discriminating obstruction against
dropping the embedding. These do not solve the absolute shtuka over Z,
construct a general arithmetic stack, or establish new mathematical
priority. General higher-order sheaf descent and real/archimedean
compatibility are not proved by these examples.
