# Independent scoped cubic extension referee (not part of assigned 100k case count)

Reviewed extension/cubic.py and the antecedent bridge10000/extension/PROOF.md. Result: **mathematical admission criterion sound within the explicitly prescribed positive prime-power slope family**, subject to its existing second-order admission premises. Not a general classification of arbitrary cubic λ-thickenings, torsion, invariant-ring quotient descent or absolute shtukas. No originality claim.

## 1. Normalization and commutation

Let η=t^(-τ)ε in Laurent extension, β_p=a_p² h(t^p)−a_p h(t), a_p=p^s. With ζ=η/(1+hη)=η−hη²+h²η³ modulo ε⁴, independently expanding the substitutions gives
Ψ_p(ζ)=a_p ζ+[γ_p−β_p²/a_p]ζ³.
Thus Γ_p=γ_p−β_p²/a_p has commuting condition K_p Γ_q=K_q Γ_p, K_p=a_p³ S_p−a_p. K_2 injective by extreme support and nonzero constant multiplier; its finite Laurent image is precisely weighted dyadic orbit sums E_o(Γ_2)=0 with weights A^(-2i), A=2^s. An odd q preserves dyadic index, multiplies odd label by q; K_q induced on finite orbit labels is injective by extreme support. Therefore one rational commuting odd-prime lift requires Γ_2 in K2 image and produces unique rational g with Γ_p=K_p g. This rederives the complete corrected formula as γ_p=K_p g+β_p²/a_p, with degree/support control (finite recurrence, no infinite Laurent expansions). For polynomial Γ_2, negative exponents in g cannot occur by extreme support.

## 2. Integrality including Laurent cross terms

Assume previously admitted β2 and h, s∈{1,2,4}, h_nonconstant integral, b=β2,0 odd and h0=b/[A(A−1)]. Write b_p'=a_p h(t^p)−h(t) so βp=a_p b_p'. Then
γ_p/p=p^(s−1)[a_p² g(t^p)−g(t)+(b_p')²].
At p2, β2,nonconstant∈A Z, hence β2²/A has integral nonconstant coefficients (constant may have denominator A). K2 recurrence forces g_nonconstant∈(1/A)Z. At odd p, p^(s−1)(b_p')² has integral nonconstant coefficients: for s1 the constant b_p',0=(p−1)b/2 is integral; for s2 it is (p²−1)b/12, integral except possibly p3 where multiplication by p^(s−1)=3 cancels the sole odd denominator of cross terms. Thus p3 condition on nonconstant coefficients reduces modulo A to (a3² S3−1)(A g_nonconstant)=0; by maximal absolute exponent, g_nonconstant is integral. Conversely this integrality suffices at every odd prime for nonconstant coefficients. Opposite-sign exponents do contribute to constant terms in Laurent rings and must NOT be omitted. Their contribution is integral in p^(s−1)(b_p')², and a multiple of p in γ_p.

Let Q_p=βp²/a_p and z=γ2,0. Then g0=(z−Q2,0)/[A(A²−1)]. For s1, denominator divides 12, and p²−1 divisible by 24 for odd primes p≥5. Thus all those prime constant congruences follow. At p3 the exact test is γ3,0=4(z−Q2,0)+Q3,0 ≡1 mod3. This includes Laurent cross terms. For s2, denominator divides 240; p(p⁴−1) divisible by 240 for any prime p≥5, including p5 (factor p supplies 5). At p3 the constant identity reduces to γ3,0≡b² mod3 since Q2,0=b²/4+4I, Q3,0=4b²+9J, I,J integers. Thus all primes follow exactly iff b not divisible by3. s4 excluded by previous constant 3-adic obstruction independently of variable terms: h0 has v3≥−1, the ratio (a3³−a3)/(A³−A) has v3=3, and the cubic constant is divisible by 3 no matter integral choice of γ2,0. This contradicts prime3 Frobenius.

## 3. Polynomial positive twist

γ2=t^τ c2 must have no degrees below τ. For τ>0, z=0. In s1 polynomial setting (not Laurent), opposite-sign cross terms absent, so γ3,0=b². Necessity and sufficiency of this constant condition follow above. At n=1…τ−1,
g_n=A² g_(n/2) [when n even] + Q2,n/A.
The nonconstant part of b_2' is integral, constant b/A. Hence Q2,n/A=(b_2'^2)_n is integral for s1; for s2 its fractional part is (b/2)(b_2')_n, half-integral exactly when h_n odd since (b_2')_n≡−h_n mod2. Earlier g entries must be integral, so no fractional cancellation from recursion. For s2 the additional necessary and sufficient condition is all h_n even for 1≤n<τ. With any valid constant g0, recursively assign the finitely many low positive coefficients, then set remaining g_n=0. For untreated n≥τ, Q2,n integral/even since β2,n∈A Z and symmetric constant/nonconstant cross term 2b β2,n/A even; K2 g_n divisible by A, so γ2 integral/even. At p≥3 the original cubic coefficient shifts by τ(p−3)≥0, so no hidden support defect. For Laurent base or polynomial τ=0, s1 may choose any even z meeting the mod3 condition (exists because 4·2 is a unit mod3); s2 may take z=0. Fixed γ2 mode requires literal prime2 integral/support verification, which cubic.py checks.

## 4. Degeneracy and scope caveat

For the all-zero slope branch from previous ε³ theorem, any allowed b_p lifts by arbitrary cubic c_p with c2 even, c3≡1 mod3, other c_p≡0 modp. A map sends ε to order≥2, so any two compositions on ε vanish modulo ε⁴, including quadratic cross contributions; base maps commute. This trivial branch does not require the nonzero-slope formula (division by a_p would be invalid). The new test generator covers admitted positive-power slopes only, so should not be advertised as new evidence for zero slopes. Arbitrary mixed slopes, slopes not p^s, and nonsplit targets are outside this criterion; no conclusion for those families.

## 5. Separate prior-record replay

Read all 209 prior records whose constant condition was undecided, using their recorded h coefficients and the mathematical criterion above, with an independent inline exact Python Fraction calculation (no import from cubic.py or base_higher.py). All 209 classifications agree: 208 constructive passes; one genuine additional obstruction. The latter is prior ID63, polynomial τ=5, s=2, β2,0=−1055, h3=−13. The forced degree 3 coefficient in g is −13715/2, invalid over Z; no choice of higher degree can repair it. Independently recalculated the proposed cubic polynomials and every Frobenius coefficient at p=2,3,5,7,11,13,17,19,23,29,31 for all 208 admitted rows: 2,288 checks, zero failures including polynomial support. All-prime correctness comes from the proof, not sampling. These checks are a separate peer review, not additional counted mathematical inputs.

No mathematical defect found in the complete scoped criterion. Recommended publication wording: exact classification for split toric one-generator ε⁴ thickenings with prescribed p^s normalized linear slopes and admitted ε³ quotient, both fixed c2 and existential c2; trivial all-zero branch separately. The input generator/tests remain narrower than a theorem for all λ-rings.
