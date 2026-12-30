# Independent scoped review: higher nilpotent extension and second-order morphisms
Internal peer review by a separate implementation track, not an external
mathematical referee. No additional numbered cases generated. We reviewed
the derivations, code and exact recorded evidence, not priority claims.

## Toric ε³ extension
In normalized Laurent coordinate η=t^(−τ) ε, the maps have
Ψ_p η=a_p η+β_p η². Literal composition through degree two gives
a_q β_p+a_p² β_q(t^p)=a_p β_q+a_q² β_p(t^q). Thus the operator notation
L_(a,p)=a² S_p−a, S_p:f(t)↦f(t^p), is correct. The L commute.
With A0=2^s≠0,1, injectivity on finite rational Laurent polynomials
follows by maximal absolute exponent doubling (constant multiplier
A0(A0−1) is nonzero). No infinite formal Laurent support is admitted.

For signed nonzero odd orbit label o, recurrence for L_2 h=f is
h_(o2^i)=A0 h_(o2^(i−1))−f_(o2^i)/A0, h_(o/2)=0. Its terminal
coefficient is a nonzero scalar multiple of
E_o(f)=Σ_i f_(o2^i)/A0^i. Thus the vanishing of every finite dyadic
orbit invariant is exactly finite Laurent image membership.
An odd prime q preserves dyadic index and multiplies signed odd label
by q. Applying E to L_2 β_q=L_(a_q,q) β_2 yields
a_q² shift_q E−a_q E=0. For a_q≠0 this finite-support relation
forces E=0 by maximal absolute label. Conversely unique rational
h exists and β_p=L_(a_p,p)h solves all pairwise relations algebraically.
This is a proof, not sampling finitely many primes.

Nonconstant coefficients of h lie in A0^−1 Z by recurrence; β_q/q
integrality over Z forces the nonconstant part integral already at
any odd q, via dilation on mod A0 coefficients, since q is invertible
mod A0 and the maximal absolute exponent of a finite nonzero support
cannot remain after q dilation. This is separate from rational
image admission. Polynomial β_2 gives polynomial h and τ≥0 preserves
polynomial support when unnormalizing. Negative τ polynomial claims
are not admitted.

The constant denominator v2 is exactly s because the constant coefficient of β_2 is odd.
For a_3=3^s, v2(3^s−1)=1 when s odd and 2+v2(s) when s even.
Consequently the requirement v2≥s holds precisely for s=1,2,4.
For those three exponents the odd factors of 2^s−1 are 1,3,15:
q^(s−1)(q^s−1) is divisible by the relevant factor even if q equals
one of its prime divisors (the q power supplies it). Thus all-prime
integrality and Frobenius congruence follow from the analytic criterion,
not the tested primes3,5,7,11,13. This exponent restriction is in the
prescribed p^s slope family and has prior classical constant-coefficient
work (acknowledged Yau); do not generalize to arbitrary choices of
a_p or claim it as newly invented mathematics.

If a_2=0 and any odd a_q≠0 with q|a_q, compatibility would imply
a_q β_2(t^q)=β_2(t). Finite support makes β_2 constant, and a_q≠1
forces zero, contradicting β_2≡1 mod2. Hence all slopes zero in this
branch; degree-two maps compose to zero on η. This argument includes
negative nonzero a_q divisible by q, not only tested positive powers.
For zero slopes in ε⁴, degree-two/three terms still compose to zero
mod ε⁴, so the nonzero-slope obstruction must not be extrapolated.

## ε⁴ obstruction
For a lift with γ_p cubic coefficient, the coordinate ζ=η−h η²
gives Ψ_p ζ=a_p ζ+Γ_p ζ³, Γ_p=γ_p−2a_p β_p h(t^p). This follows by
literal expansion; no cubic correction in the coordinate itself
is required because ζ³=η³ modulo fourth power. The cubic commutation
equation then reduces at Laurent exponent zero to

    γ_3,0 = r γ_2,0 + cross_3,0 − r cross_2,0,
    r=(a_3³−a_3)/(a_2³−a_2),
    cross_p,0=[2 a_p β_p h(t^p)]_0.

Constant extraction is valid for finite Laurent polynomials:
dilation preserves exponent zero and introduces no coupling with
unknown nonconstant γ. Nonconstant known h,β can contribute to
cross terms, so they cannot simply be dropped in Laurent case.

For s4, r has v3=3, h coefficients have denominator v3≤1, β2 integral,
and β3 divisible3. Therefore r γ2,0, r cross2,0 and cross3,0 are
multiples of3 in the localized-at-3 integers. This forces γ3,0≡0 mod3
for any integral γ2,0, contradicting the actual p3 Frobenius congruence
γ3≡1 mod3. Holds for all admitted s4 toric coefficients.
For s2, r=12; constant contribution cross2=(2/3)B0²,
cross3=9B0²; Laurent nonconstant contributions to r cross2 and
cross3 are multiples of3. Therefore γ3,0≡B0² mod3; if B0 divisible3
there is an obstruction, otherwise this condition alone decides
nothing. For s1 polynomial τ>0, normalized γ2=t^τ c2 has zero
constant and no nonconstant products can contribute at exponent0.
Then r=4, cross2=2B0², cross3=9B0², hence γ3,0=B0². The same
divisible3 obstruction follows. These are necessary obstructions,
not positive ε⁴ extension results in the remaining cases.

Existing cubic receipts independently recounted400 admitted nonzero-slope
inputs:123 all-s4 impossibilities,55 s2 divisible3,13 s1 positive-twist
divisible3, total191 impossible and209 undecided. The proof of
non-existence preserves the prescribed quotient and slopes; does not
exclude unrelated higher nilpotent structures. Classical truncated λ-ring
higher obstructions already exist in the literature; no verified priority
claim for these toric refinements.

## Second-order ε³ rank/morphism criterion
For the stated constant-correction family ψ_k ε=k^s ε+
C(k^(2s)−k^s)ε² and ψ_k ε²=k^(2s) ε², the formal Newton exterior
series has ε first tangent G=Σ g_u H_s(ut) and ε² term
J+G²/2, J=Σ(h_u+Cg_u)H_(2s)(ut)−C G. I independently checked
the key higher-pole cancellation in a local formal parameter, not
just leading coefficient cancellation in z+1: set z=−exp(w).
Then H_1(z)=e^w/(e^w−1)=1/w+regular, and H_s=(d/dw)^(s−1)H_1
has only one polar term (−1)^(s−1)(s−1)! w^(−s).
H_s²/2 has leading +(s−1)!²/2 w^(−2s) and remainder at worst
pole order s; H_(2s) has leading −(2s−1)! w^(−2s) and regular remainder.
Thus H_s²/2+κ_s H_(2s), κ_s=(s−1)!²/[2(2s−1)!], has pole
order≤s. This is stronger than cancellation of one Laurent term
in z+1 and validates the stated second-level reduction for all s≥1.
Cross terms H_s(ut)H_s(vt), u≠v, have pole order≤s at each
root due disjoint toric monomial poles. Therefore after first-level
m_u≥s on g_u support, the second coefficient has remaining
order2s exactly at nonzero
τ_u=h_u+Cg_u−κ_s g_u². Requiring r_u≥2s there is necessary
and sufficient for absence of poles. Degree at infinity is then
≤rank r, since H_1→1 and H_s→0 for s≥2. For determinant one,
sum g=0 when s1 makes both highest ε and ε² corrections vanish;
pure h cannot alter degree-r coefficient since H_(2s)→0. For s≥2
all highest tangents vanish automatically.

Over Z or Z[1/2], in the actual special target family Frobenius
congruence/commutation and torsionfreeness give λ operations;
for Z[1/2], mod2 is vacuous and every allowed dyadic C is
admitted for positive integral s. For diagonal Adams-only over Z,
C=0 fails p2 Frobenius congruence on ε when ε²≠0, so no arbitrary
special λ structure claimed. Formal Newton integrality of
a particular exterior polynomial iff g even follows from λ2
ε² coefficient g²/2 (distinct doubled exponents; no cancellation
of odd diagonal entries), while g even makes G²/2 integral.
The criterion is confined to this exact constant C, fixed base
and positive rank monomial setup; arbitrary toric h(t)-dependent
Adams corrections from the extension track are not covered by
this morphism classification.

No physical quantum superiority, universal λ-ring classification,
absolute shtuka construction, or external theorem novelty claim
follows from these valid scoped results.

## Independent prior-art source check
I checked Donald Yau's primary paper, *Extensions of filtered λ-ring
structures over the dual number ring*, Theorem 3.1 and its proof,
https://citeseerx.ist.psu.edu/document?doi=78937d82f4ec999c7cfe52b9a2788e2bae04a477&repid=rep1&type=pdf .
It states the constant-coefficient extension criterion as divisibility
of b_q²−b_q by the 2-adic factor of b_2, derives the quadratic Adams
commutation equation, and explicitly treats b_2=0 in Example 3.3.
Substitution b_p=p^s and the displayed valuation calculation give the
tested exponent restriction. Thus neither the zero-slope finding nor
the constant-coefficient 1,2,4 condition is a mathematical priority
claim. The potentially new-to-project content is the finite Laurent
orbit obstruction, toric integrality and coefficient-resistant
higher-order argument; no exhaustive prior-art search has established
that these are globally novel.
