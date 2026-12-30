# Independent scoped mathematical review — square-zero extension and morphism results

Reviewer: separate implementation track, not author of either workstream. No new
numbered cases generated; reviewed derivations and existing code/receipts.
This is internal peer review, not external referee or novelty verification.

## Extension — accepted within stated hypotheses
I independently recovered the commuting equation for G in
Phi_q(y)=P+G, P=D_q(y,d), q odd, using M²=0:

    sigma2(G)(y²−2d) − P G
      = m partial_y D_q(y²−2d,d²) − B_q(m).

The right side has degree at most 2q−2. If n=deg G>q, cancellation against
the monic P forces deg sigma2(G)=(n+q)/2. Applying coefficientwise sigma2
again replaces d by d² (semilinearity) and leaves the same degree bound. Thus
n−q is divisible by every power of two, impossible for a positive finite
integer. This proves the claimed degree bound without assuming injectivity of
sigma2. It also works when M has zero divisors as a module, because multiplying
a nonzero leading module coefficient by the monic polynomial cannot erase it.

For q=3, with G=a y³+b y, comparison y^6 gives sigma2(a)=a; y^4 gives
b=−3m−3da; y² then forces sigma2(m)=dm by torsion-freeness. Even coefficients
of G vanish by parity in the commuting equation. This independently checks
the key all-prime necessity.

Differentiating the universal Dickson composition identity with respect to d
verifies the derivative correction. Subtracting m partial_d D_q reduces the
remaining equation to a constant residual. For nonzero H of degree <q,
monicity makes PH's degree strictly larger than the substituted sigma2 term.
Consequently any nonzero solution has degree q, whose leading coefficient c
is fixed by sigma2; subtract cP and the lower-degree residual vanishes.
The remaining coefficient equation is exactly

    2 d^q c = B_q(m) − q d^(q−1)m.

Regularity of multiplication by d and torsion-freeness gives uniqueness.
Regularity modulo each odd q, separately required in the theorem, is the
necessary step for inferring c is divisible by q; it must not be silently
replaced by rational invertibility. The Dickson parameter derivative is
divisible by q by universal polynomial reduction mod q. Genuine Frobenius
congruence, not simply rational commutation, follows.

All-prime extrapolation is justified by uniqueness of the same reduced
centralizer equation for D_(pq), since base coefficient maps commute.
The two compositions commute with Phi2, have identical coefficient map
and identical reduced Dickson polynomial, so are equal. Independently,
given d'=d+m and c_p above, Dickson homogeneity shows composition factor
1+B_p(c_q)+q c_p, and combining the coefficient equations over the
localization where d is regular gives
2d^(pq)(B_p(c_q)+q c_p)=B_pB_q(m)−pq d^(pq−1)m. Pairwise commutation follows
also through this cocycle identity.

For the concrete A0 power family, after eigencondition the correction is
(q/2)t^(−r)(A0^((q−1)/2)v−v). q=3 forces A0v=v mod2 in the Laurent
case and A0v=v exactly when polynomial and r>0. These conditions propagate
to all integer powers, so all odd primes follow algebraically, not from
the finite panel. Caveat: equality D=r+s assumes v is nonzero (all concrete
tested v appear nonzero). If v=0, m=0 and the unperturbed Dickson family
exists independently of that monomial exponent equality. Include this
trivial degenerate case if documenting an unrestricted concrete family.

Existing extension cases independently recounted: 375 maps, 86 cases of
integral parity with negative polynomial exponent obstruction, 80
nonintegral instances, total independent solver rank3384. The finite
composition solver restricts exponent basis; the global theorem, rather
than finite linear-system inconsistency alone, proves refusal beyond that
basis.

## Morphisms — accepted within the specified positive-monomial and weight scope
For A_s over Z or Z[1/2], split nilpotent ε²=0, positive integer weight
s with psi_k(ε)=k^s ε (or annihilated weight0 for k>1), and x=Σ t^u+εg(t),
Newton's logarithmic exterior-series identity gives

    lambda_z(x)=F0(z)[1+ε Σ_u g_u R_s(t^u z)],
    F0=∏_u(1+t^u z)^(multiplicity u),
    R_s(w)=(w d/dw)^(s−1) w/(1+w) for s≥1.

R_s has exact pole order s at w=−1 over characteristic zero: differentiation
increases pole order by one and the leading coefficient stays nonzero.
Distinct u are distinct linear factors over Q(t) with pairwise disjoint
poles; no cancellation with other terms can eliminate a pole at u. Thus
every nonzero g_u requires multiplicity at least s. Conversely, these
multiplicities remove every denominator already over the Laurent coefficient
ring, giving polynomial exterior-series coefficients. R_s at infinity is 1
for s=1 and 0 for s≥2; after multiplication by F0, polynomial degree is
at most r=deg F0. Therefore rank≤n requires r≤n; actual determinant unit
requires r=n; determinant-one requires Σu=0 plus Σg_u=0 for s=1 only.
For annihilated s=0 the perturbation is ε z g(t), needing spare rank
whenever g≠0. The independent rational numerator/denominator long division
is a valid finite algebraic cross-check and not a finite-prime extrapolation.

For unit generator t under a morphism, a unit lift is c t^m(1+ε a(t)).
psi2 line compatibility over torsion-free coefficients forces c=c²=1 and
2^target_weight a(t²)=2a(t) (with zero in the annihilated target). Finite
Laurent support forces a constant unless the term vanishes. Hence a≠0
requires target weight1. For ε↦εh(t), same dilation argument forces
positive source/target weights equal and h constant; if both ideals
annihilated, any Laurent h works. This proves all-prime generator
commutation within specified weight model; matching finite checks alone
would not be sufficient for arbitrary Adams families.

Tensor product closure follows existing lambda operations on finite rank
characters (or multiplicative root convolution and perturbation identities
within this model). Admitted products do not imply individually admissible
factors; reported counterexamples are plausible and independently replayed.
Exceptional omitted-prime weight construction also genuinely refutes any
uniform finite-prime cutoff across arbitrary square-zero actions. Torsion
reduction control concerns inability to lift a fixed chosen integral weight;
it does not classify lambda ring structures in characteristic p, where
Newton division is not injective.

## Scope-sensitive implementation cautions
The rank classifier code assumes internally generated, well-typed inputs
(nonnegative integral weights and ranks, positive monomial exponent multiset,
two recognized coefficient rings and valid kind tags). It is not currently an
external fail-closed generic parser: unknown ring/kind, negative weights, etc.
need explicit validation if API exposed. The map composition function's
int(tangent) conversion is exact for its integral-tangent case panel but
would truncate fractional tangent in Z[1/2] if the API purports to admit such
maps. Scope it to integral tangents or retain exact fractions with serialization.
These are API-generalization issues, not counterexamples to the scoped
mathematical statements. No claim beyond split square-zero modules, prescribed
Dickson reductions, specified monomial character class or finite exact
computational bridge is justified. No proof of new fundamental absolute shtuka
theory, complete general lambda morphism classification or quantum-decoder
superiority is implied.

## Final proof-document cross-check
The finalized morphism PROOF.md additionally derives positivity of the reduced
monomial coefficients (rather than assuming it): the logarithmic derivative
of the reduced exterior series has residue r_u at t=−1/u, and a polynomial
logarithmic derivative has root multiplicities that are positive integers.
This validates the claimed reduction over a characteristic-zero coefficient
domain with fixed-coefficient Adams operations. The extension from one-variable
Laurent exponents to a finite-rank free abelian lattice is mathematically
sound for this rank criterion (distinct monomials remain distinct rational
functions and the poles stay distinct); executed code/tests remain
one-dimensional. The author explicitly separates general Adams-commuting
maps from integral special lambda operations on arbitrary coefficient rings,
which avoids an unjustified integrality claim. The proof also explicitly
distinguishes nilpotent nonsplitting inside the given ring from splitting after
some other extension. Having read the complete final documents, I find no
mathematical contradiction in their stated scoped theorems. The input-parser
and fractional-composition cautions above remain implementation boundaries.
