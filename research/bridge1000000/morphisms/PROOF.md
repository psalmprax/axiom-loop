# Arbitrary-order multiplicative-coordinate λ-characters: diagonal moment admission

## 1. Precise setting

Let d≥1 be arbitrary, M a finite-rank free abelian lattice with group G acting by lattice automorphisms, and R=Z[M]^G. In A_d=R[ε]/(ε^(d+1)), put T=1+ε. The prescribed Adams operations are ψ_k(u)=u^k for monomials u, ψ_k(T)=T^k, coefficients fixed on Z. They commute, compose multiplicatively, and satisfy ψ_p(a)≡a^p mod p for prime p, directly from the binomial theorem. A_d is torsion-free; the standard torsion-free Adams/Frobenius characterization supplies its special λ-ring structure. The operations restrict to G-invariants. This is a fixed split multiplicative-coordinate target, not a classification of all λ-structures on nilpotent rings. No claim about arbitrary Adams lifts, torsion/nonsplit thickening, nonfree lattice, arbitrary invariant quotient descent, or full absolute shtukas is implied.

Write a candidate first character
X=Σ_u u [r_u+Σ_{k=1}^d c_{u,k}ε^k], with finite support, integer coefficients constant on G-orbits, r_u≥0 integer. Negative reduced multiplicity gives a pole at t=−1/u and must be refused. A monomial with r_u=0 may formally be in tangent support. We classify polynomial λ_t(X) of rank ≤n (polynomial GL-type); for localized GL require exact reduced rank n and unit determinant, and for SU require determinant one.

## 2. Arbitrary-depth criterion in diagonal moments

For each local coordinate suppress u and write c=(c_1,…,c_d), r=r_u. Define
P_m = Σ_{k=1}^m k! S(m,k)c_k, 1≤m≤d,
where S(m,k) is Stirling numbers of the second kind. Define E_0=1 and Newton elementary moments
m E_m = Σ_{j=1}^m (−1)^(j−1) E_(m−j) P_j.
Then **local λ-polynomial admission of rank r is equivalent exactly to**
E_(r+1)=E_(r+2)=…=E_d=0.
For r≥d this condition is empty; for r=0 all c_k vanish. The E_m are integers for integer c. Thus total rank ≤n holds iff all local conditions hold and Σ_u r_u≤n. This diagonal criterion avoids checking every mixed principal coefficient separately. It also provides a constructive lifting theorem, discussed below.

## 3. Proof: virtual lines and the surprising sufficiency of diagonals

Let C(ε)=r+Σ c_k ε^k. In the T-basis,
C(T−1)=Σ_{j=0}^d n_j T^j,  n_j=Σ_{k=j}^d (−1)^(k−j) binom(k,j)c_k (with c_0=r).
All n_j integers, Σ n_j=r. This is a virtual sum of line elements u T^j in the ambient Laurent ring. The λ-series of this coordinate is therefore
L_u(z)=∏_{j=0}^d (1+z T^j)^(n_j)
      =(1+z)^r W(w,ε),
z=ut and w=z/(1+z), where
W(w,ε)=∏_{j=0}^d (1+w(T^j−1))^(n_j).
The products for negative n_j use the usual formal binomial reciprocals; truncated at ε^(d+1), W is a polynomial in w of degree ≤d with coefficient of w^m divisible by ε^m. Its coefficients are integral on integer input. The exterior series agrees with the prescribed Adams power sums by Newton identities and hence is the special λ-series. It is G-invariant.

Over the rational function field in M, each coordinate u has separate pole z=−1. Other local factors have invertible reduced value at that pole, so are units in the local ring with nilpotents. No product can hide a nonzero principal part of an individual local factor. Within one factor, w^m has pole order m; a highest nonzero power of w exceeding r remains a pole after multiplying (1+z)^r. Hence local polynomial admission iff W has w-degree ≤r.

**Necessity.** Since T^j−1=jε+O(ε²), the coefficient of ε^m w^m in W is [v^m]∏_j (1+jv)^(n_j). Its Newton power sums are ∑ n_j j^m. Substituting T=e^δ and ε=e^δ−1 shows
∑ n_j j^m = m! [δ^m] Σ c_k(e^δ−1)^k = P_m.
Thus the diagonal coefficient is exactly E_m; it is integral, because the virtual-line product has integral Taylor coefficients. If w-degree ≤r, all E_m for m>r vanish.

**Sufficiency, including ALL mixed coefficients.** Work temporarily over Qbar with formal parameter δ=log(1+ε). If r≤d and the stated upper diagonals vanish, form the monic polynomial
f(Y)=Y^r−E_1 Y^(r−1)+…+(-1)^r E_r.
Let α_1,…,α_r be its algebraic roots, counted with multiplicity (for r=0, empty multiset). Their power sums p'_m match P_m for 1≤m≤r by Newton identities. The same identities inductively give p'_m=P_m for r<m≤d, since E_m vanish for these m. Now write
log(1+w(e^(jδ)−1)) = Σ_{m=1}^d j^m A_m(w) δ^m mod δ^(d+1),
where A_m(w) is universal, obtainable by setting j=1. The equality follows solely by formal substitution δ→jδ, with no division by j. It remains valid for any algebraic j. Summing with virtual multiplicities n_j shows
log W = Σ_m P_m A_m(w) δ^m
      = Σ_i log(1+w(e^(α_i δ)−1)) mod δ^(d+1).
Formal log/exponential are inverse in the nilpotent ideal, so
W = ∏_{i=1}^r (1+w(e^(α_i δ)−1)) mod δ^(d+1).
This product has degree ≤r in w. The vanishing of every higher mixed coefficient over Qbar implies its vanishing over Z for integer input, by injectivity of coefficient extension. Thus the diagonal condition is sufficient. The algebraic roots need not be integers, need not be Laurent line elements of the original ring, and are a proof auxiliary, not a splitting claim. If r>d, degree bound ≤d already proves admission. This proof works for arbitrary finite d, not just the experimentally tested orders.

## 4. Unique rational continuation and integral obstruction

For actual multiplicity r≤d, the first r coefficients c_1,…,c_r determine P_1,…,P_r and E_1,…,E_r. If one asks for rank-r continuation to greater depth, the same monic polynomial f determines all remaining moments by the recurrence
P_m=Σ_{j=1}^r (−1)^(j−1) E_j P_(m−j),  m>r.
The triangular Stirling equation has diagonal m!, so it uniquely determines
c_m=[P_m−Σ_{k<m} k! S(m,k)c_k]/m!
over Q. The rational continuation automatically satisfies the diagonal condition. It yields an admissible integral extension exactly when every forced c_m is integral. No higher-order adjustment can repair a failing denominator at earlier order.

Examples (coordinates listed as c_1,c_2,…):
- Rank two, lower (-2,-2) forces c_3=6, c_4=−25/3. It admits the previous ε⁴ order integrally and cannot extend to ε⁵ over Z.
- Rank two, lower (-2,-1) forces c_3=4,c_4=−6,c_5=7,c_6=−217/30; hence ε⁶ admitted, ε⁷ obstructed.
- Rank three, lower (-2,-1,-2) forces c_4=7,c_5=−23/2.
- A rank-one line has unique c_k=binom(c_1,k), recovering integral multiplicative line characters.
These derive from the recurrence, not a claim that every earlier order failure has the same denominator. In the limit d→∞ further integrality/line-root restrictions may arise; no complete infinite-order integral classification is claimed.

## 5. Determinants, tensors, morphisms

For admitted local polynomial L_u, its highest-degree coefficient is obtained by w→1:
λ^r(X)=∏_u u^(r_u) T^(Σ_u c_(u,1)).
This follows since ∑ j n_j=c_1 for each coordinate. It is a unit. A localized GL map therefore requires total rank n (not only ≤n). SU requires total rank n, determinant monomial exponent zero, and Σ c_1=0 (over Z the coefficient of ε detects this). The universal ring of symmetric polynomials in n line elements supplies a unique λ-morphism by sending elementary generators e_j to λ^j(X) once such a character is admitted. Newton and universal symmetric-polynomial identities ensure preservation. Conversely any such λ-morphism must send its first character to an admitted X. This is a source-specific classification, not arbitrary morphisms among nilpotent thickenings.

Product/tensor of admitted rank-r and rank-s characters has admission at rank rs by universal symmetric polynomial identities of pairwise products. The converse fails: increasing multiplicity can absorb previously unrepresented higher moments. Test products are computed directly in Z[ε]/ε^(d+1), and both factors and product tested. An inadmissible factor is never licensed by an admitted product.

## 6. Independent finite validation

The primary algorithm computes the Stirling transform and elementary moments, not mixed exterior coefficients. The independent Newton oracle substitutes literal (1+ε)^k−1 into each input power sum, performs k λ^k=Σ_{j=1}^k(−1)^(j−1)λ^(k−j) ψ_j(X) in truncated integer ε arithmetic, and checks above-rank truncation. For rational forced extensions it uses exact denominator/factorial scaling without rounded arithmetic: if common denominator L, replace power sums by L times power sums and scale λ^k by L^k k!; recurrence then uses integer products, giving exact rational coefficients. For a coordinate, denominator (1+z)^d and numerator degree≤r+d follow from the literal virtual-line expansion; therefore checking coefficients r+1,…,r+d (at least degree1 for r=0) suffices to decide truncation. It may terminate early at a nonzero coefficient. No finite-prime extrapolation or floating-point approximation is used.

Tested d=4,5,6,7 corresponding to ε^5,…,ε^8, M=Z and trivial G in the multi-coordinate determinant cases. Exactly 160,000 distinct inputs, IDs160000–319999, randomized deterministic coefficient choices and actual root/count/tangent data, no nonce. 64,000 local complete-character cases, 32,000 prescribed lower-coefficient continuation cases, 32,000 GL/SU paired-coordinate determinant cases, 32,000 tensor pairs. The local-only cases mathematically fix a single monomial; the dimension/rank of each input is an actual parameter. Multi-coordinate conditions checked using pole independence and literal local top-coefficient product; no claim of testing arbitrary G or arbitrary source rings. Tensor operands and resulting character all independently evaluated.

Results: 67,174 passed, 70,743 correctly refused, 22,083 explicit counterexamples, zero agreement failures. The counterexamples consist of 14,248 integral continuation obstructions (rationally admitted unique extension, nonintegral forced coefficient) and 7,835 product-admitted/inadmissible-factor counterexamples. 256,000 character evaluations including factors/products and 5,367,329 exact nonzero exterior terms. Separate streaming replay checks serialized witnesses, lower-prefix constraints, determinant/top-coefficient, tensor products and statuses, with no import of the primary moment theorem. Hashes and timing in summary/verification.

Standard λ-ring, Newton, Stirling and virtual-character machinery is established mathematics. The diagonal arbitrary-depth reduction, constructive recurrence and exact validation are a new-to-project synthesis; worldwide priority has not been established. Appropriate production input validation must enforce lattice choice, G-orbit invariance, finite canonical supports, integer coefficients and nonnegative declared rank; this scratch generator is not an untrusted JSON parsing gate. Neither this result nor numerical coverage implies a universal mathematical representation, new physics, quantum advantage or general STEM superiority.
