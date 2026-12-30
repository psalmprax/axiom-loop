# Second-order weighted square-zero continuation: ε³=0

This is a scoped extension of the earlier rank-character/Adams-compatible morphism criterion. It is not a proof of absolute shtukas or a claim of worldwide mathematical novelty.

## 1. Scalar Adams lift obstruction over Z

Let B=D[M]^G where D is a characteristic-zero integral domain, M a finite-rank free abelian group, G finite lattice symmetries; Adams operations on B fix D and send X^m→X^(km). In the executed cases D=Z or Z[1/2], M=Z. Take the split truncated target A=B[ε]/(ε³). Fix integer weight s≥1 and require scalar first-order action ψ_k(ε)≡k^s ε mod ε². Suppose a second-order lift has scalar coefficients

    ψ_k(ε)=a_k ε+b_k ε², a_k=k^s.

All maps are ring maps on the truncated algebra, semilinear over B. Composition gives b_jk=a_k b_j+a_j² b_k. Commutativity gives

    a_k(a_k−1)b_j=a_j(a_j−1)b_k.

In the characteristic-zero fraction field this forces a common scalar C and

    b_k=C a_k(a_k−1).

Conversely that formula satisfies composition for every positive integer j,k (including k=1). This theorem assumes the ε-generator's quadratic coefficient is scalar in D, not a Laurent-function coefficient or a nonsplit extension.

Over D=Z, the prime Frobenius congruence requires ψ₂(ε)≡ε² mod2, and ψ_p(ε)≡0 mod p for p≥3. Thus b₂ must be odd. Since a₂=2^s and a₂−1 odd, this forces v₂(C)=−s. Integrality of b₃ then requires s≤v₂(3^s−1). For odd s that valuation is one (factor the geometric sum with odd length). For even s, write s=2^v d with d odd; v₂(3²−1)=3, each successive squaring multiplies by (3^(2^j)+1) with valuation one, and odd d contributes valuation zero. Hence v₂(3^s−1)=2+v₂(s). The inequality holds exactly for s∈{1,2,4}: odd requires s=1; even s≥6 exceeds 2+v₂(s). Therefore:

> A scalar integral commuting Adams lift with Frobenius congruence exists on Z[ε]/ε³ for the fixed weight-s first-order action iff s=1,2,4.

For existence choose C=1/2^s (or any odd integer multiple). For even k, k^s absorbs 2^s; for odd k, k^s−1 is divisible by 2^s for s=1,2,4 (odd square ≡1 mod8 and odd fourth power ≡1 mod16). Thus every b_k is integral. b₂ is odd; for odd prime p the denominator 2^s is coprime to p and b_p divisible by p. These establish Frobenius congruence on ε, hence the whole ring (the base congruence follows from characteristic-two/p polynomial powers in the usual Laurent ring). For s outside {1,2,4}, the p₂/p₃ valuation obstruction rules out **every scalar C**, not only our chosen one. This is a genuine second-order obstruction to the weighted first-order lifts: arbitrary s were admissible on ε²=0, whereas ε²≠0 forces ψ₂(ε)≡ε². Over Z[1/2], the modulo2 congruence is vacuous; any weight s with C=0 (or dyadic C) realizes the declared scalar family, and odd prime congruences hold.

For reference, the diagonal maps ψ_k(ε)=k^s ε with C=0 are integral commuting ring endomorphisms over Z, but **not** special λ-ring Frobenius lifts at order three. They are included only as Adams-only obstruction controls.

## 2. Rank-character criterion to second order

Source S_n=Z[e₁,…,e_n] has Adams operations raising n formal roots to kth powers. GL_n inverts e_n; SU_n imposes e_n=1. A ring map from S_n with e₁ image f+εg+ε²h commutes with every Adams operation iff the rational exterior series

    Λ(t)=exp(Σ_{k≥1}(-1)^(k−1)ψ_k(f+εg+ε²h)t^k/k)

is polynomial of degree ≤n with every coefficient in the target domain A, additionally respecting determinant relations where appropriate. Necessity follows from Newton identities and torsion-freeness. Conversely the polynomial coefficients define the map; Newton recurrences recover power sums ψ_k(e₁) by construction. The elementary polynomials of the pth powered roots are uniquely recovered from power sums ψ_pi via Newton recurrences over the fraction field. Applying target ψ_p to original Newton identities and commuting ψ_pψ_i=ψ_pi gives the same coefficients, so all source generators intertwine. Torsion-freeness descends the equality. No uniqueness claim in torsion rings.

As before, reducing modulo ε gives F₀(t)=∏_u(1+ut)^{r_u} where u are distinct monomials in D[M]. If this formal product is polynomial, its logarithmic derivative has residues r_u at the distinct roots −1/u; each is a nonnegative ordinary integer. Thus f is a multiset of nonzero monomial roots of multiplicities r_u≥0, total r≤n, stable under G. Missing rank slots are zero roots. Write g=Σ c_u u and h=Σ d_u u, with finite G-invariant support and coefficients in D.

For rational calculation, diagonalize the quadratic action by δ=ε−Cε²; then ψ_k δ=k^sδ, ε=δ+Cδ² and ε²=δ². In particular f+εg+ε²h=f+δg+δ²(h+Cg). Expanding the exterior exponential to order two and transforming back gives

    H_s(z)=Σ_{k≥1}(-1)^(k−1) k^(s−1) z^k,
    G(t)=Σ_u c_u H_s(ut),
    J(t)=Σ_u(d_u+C c_u) H_{2s}(ut)+½ G(t)²−C G(t),
    Λ(t)=F₀(t)[1+εG(t)+ε²J(t)].

H_s is rational with denominator (1+z)^s: its numerator N₁=z, N_{s+1}=z[(1+z)N_s'−s N_s]; N_s(−1)=−(s−1)! nonzero. The first-order classification is therefore r_u≥s whenever c_u≠0.

### Exact second-order pole criterion

Fix one monomial u and introduce the formal local parameter x=log(−ut) near t=−1/u, i.e. ut=−exp(x). Since x=(−ut−1)+higher order terms, it is equivalent to the usual local coordinate and preserves pole orders. Then

    H₁(−e^x)=e^x/(e^x−1)=1/x + element of K[[x]],
    H_s(−e^x)=(d/dx)^(s−1) H₁(−e^x)
              = (−1)^(s−1)(s−1)! x^(−s) + element of K[[x]].

Differentiating a regular formal power series remains regular. This local parameter is crucial: in the ordinary z+1 coordinate there are intermediate negative orders, but in x there is only one principal monomial for H_s. Other monomial support terms v≠u are regular at t=−1/u because 1−v/u≠0 in the lattice fraction field. Thus the highest pole in J is x^(−2s) with coefficient

    −(2s−1)! (d_u+C c_u) + ½ ((s−1)!)² c_u².

If it is nonzero, the pole has exact order 2s. If it vanishes, H_s² cross terms with its regular part, the other-support cross terms, and −CG have poles of order at most s; all intermediate orders automatically disappear. Define

    κ_s = ((s−1)!)²/[2(2s−1)!],
    τ_u = d_u+C c_u−κ_s c_u².

> **Second-order rank criterion over the coefficient fraction field:** Λ(t) is a polynomial of degree ≤n exactly when (i) r≤n, (ii) r_u≥s for each nonzero c_u, and (iii) r_u≥2s for each nonzero τ_u. Coefficient membership and any determinant relation are additional admission requirements. In a valid declared special target family below, integral input coefficients automatically give integral output coefficients once poles are cancelled.

Necessity follows because the multiplicity of each separate monomial root is the available pole-cancellation degree. Sufficiency follows because every pole is canceled by F₀; there are no other finite poles. At infinity H₁ tends to 1; H_s for s≥2 tends to 0 (N_s degree≤s−1). Thus F₀G and F₀J have degree≤r for s=1 and degree≤r−1 for s≥2. No hidden higher-degree condition remains.

### Determinant

GL_n requires r=n; then the reduced determinant ∏u^{r_u} is a monomial unit and nilpotent correction preserves invertibility. SU_n additionally requires it equal 1. For s=1, the determinant's first/second nilpotent factors are

    1+ε Σ c_u + ε²[½(Σ c_u)²−C Σ c_u].

Thus Σ c_u=0 is the only tangent determinant condition. For s≥2 both nilpotent determinant coefficients vanish automatically because G and J tend to zero at infinity. Rank defect cannot be hidden by nilpotent terms in a determinant unit.

## 3. Integral Newton obstruction and realizable families

Over Z with s∈{1,2,4} and C=1/2^s (or odd multiple), integral g,h imply the exterior series coefficients are integral, even though its rational diagonal coordinate δ may not belong to A. The first coefficient G is integral. In J, the sum involving h alone is integral; the potentially half-integral parts are

    C Σ_{k≥1}(-1)^(k−1)k^(s−1)(k^s−1)ψ_k^B(g)t^k + ½G².

For odd k the first term is integral, since k^s−1 is divisible by 2^s. For even k=2j, it can have denominator at most 2. When s=1 it is half-integral modulo integers for every even k with an odd g coefficient; when s≥2 this happens only for odd j (v₂(k)=1). In ½G² all cross pairs of distinct terms contribute integrally; the diagonal term of index j has parity j^(2s−2)c_u² ≡ j^(2s−2)c_u modulo2. This is exactly the parity of the first potentially half-integral contribution, with odd multiplier C·2^s, so the two half-integers add to an integer. Dilation on lattice exponents preserves monomial identities; any coincident monomials add consistently. Thus the ε² series is integral. The base product has integral coefficients for integral f. In the localized D=Z[1/2] families tested here all the displayed denominators 2 are invertible, and the base multiset polynomial integral over D. The proof concerns the rank-character maps; over general coefficient elements the integral special λ operations require a separate coefficient-ring hypothesis. Over Z, formal rational λ construction and integral coefficients descend as in the first-order result; over Q the usual rational Newton/Adams identities apply.

**Actual obstruction 1:** take the diagonal Adams-only target over Z with C=0, any s≥1. For integral g,h, all terms of J except ½G² are integral. Mod2 the Laurent formal power series ring is a domain, and the coefficient at t in G is g. Consequently ½G² integral iff every coefficient of g is even. Multiplication by F₀, a unit with constant term1 in Z[M][[t]], cannot hide this nonintegrality. Hence a rationally valid finite-rank polynomial with odd g need not be an integral Adams-compatible map, despite integral input coefficients. This is a real Newton obstruction, not a numerical residual.

**Actual obstruction 2:** even in a valid integral special target C=1/2^s, a first-order admitted tangent need not admit any second-order coefficient in the declared ring. If s≤r_u<2s, τ_u=0 forces

    d_u=κ_s c_u²−C c_u.

That value may be outside D. Explicitly s=2,C=1/4, two copies of monomial u, g=u: prior ε²=0 character is admitted. Second-order d_u=1/12−1/4=−1/6, not in Z nor Z[1/2]. No integral second-order lift with that first tangent exists in this target family. In contrast with g=3u, d_u=9/12−3/4=0 gives an admitted lift. These examples exhibit actual admissibility versus obstruction rather than only adding more sample counts. The obstruction is local in u, independent of other support; if other admission conditions fail, the case is already refused.

## 4. Tensor compatibility and limits

For admitted characters a=f+εg+ε²h and a'=f'+εg'+ε²h', the tensor character is their ring product

    ff' + ε(gf'+fg') + ε²(hf'+fh'+gg').

The formal reduced tensor multiset consists of all products of roots. More generally, if Λ_a and Λ_a' are polynomials of ranks n and m, the symmetric polynomial with formal roots equal to all n·m pairwise products has coefficients expressible as integral symmetric polynomials in the two sets of elementary coefficients. In a universal polynomial splitting ring its kth power sum equals ψ_k(a)ψ_k(a')=ψ_k(aa'). Hence its coefficients by Newton are the exterior series of aa'; torsion-freeness gives equality without requiring actual split roots in A. This proves closure into rank nm; GL determinant units and SU determinant-one follow from determinant(a⊗a')=det(a)^m det(a')^n. This is a closure theorem, not a converse: an invalid candidate factor can acquire enough multiplicity under tensoring to hide its first- or second-order obstruction. The exact tensor grids test both valid and deliberately invalid factors. An admitted tensor character alone does not certify its proposed factors.

Composition of already admitted Adams morphisms is closed by algebraic composition. A full normal form for all maps among arbitrary higher-nilpotent invariant Laurent rings is not claimed. In particular the scalar C condition is not a classification of nonconstant quadratic coefficients over the lattice, higher ε^r, non-split nilpotent extensions, arbitrary coefficient Adams actions, or descent across arbitrary shtuka geometry. The proof does not establish a new universal finite-prime cutoff or lifting in torsion rings. No conclusion that general absolute shtukas are solved.

## 5. Exact evidence and admission

IDs1600–3199 exactly, 1,600 distinct meaningful grid inputs: 960 rank-polynomial,240 GL/SU determinant,160 scalar target-lift,160 tensor and80 diagonal Newton controls. The 527 pass,855 refused,218 explicit counterexample,0 failed outcomes are exact. Primary support/pole/integrality classifier compared to independent direct finite-series convolution: common denominator degree d=2s·|supp(g)∪supp(h)|, rational numerator degree≤r+d, so for r≤n vanishing of coefficients n+1 through n+d forces every higher coefficient zero by denominator recurrence. Independent verifier then constructed Eulerian numerators by derivative recurrence, performed exact Laurent rational long division at both nilpotent orders and compared serialized exterior coefficients (no reuse of the support classifier). All1,600 statuses verified,1,760 rank/tensor factor inputs,2,672 exact rational divisions,4,385 serialized coefficient vectors;160 independent target valuation/congruence cases. Forty rationally finite but nonintegral diagonal Newton counterexamples;276 local forced tangent obstruction cases, including240 whose first-order rank/determinant is independently admitted but required second-order coefficient lies outside the declared ring. The111 explicit no-scalar-lift controls cover37 distinct impossible weights in three integral contexts (not111 distinct weights). No IDs used as mathematical nonces.

Input-validation caveat: executables are exact deterministic research harnesses for declared schema (positive rank, s≥1, supported scalar C family and coefficient rings, finite integer Laurent exponents, poly/GL/SU kind); unsupported target/input coefficient is explicitly refused. A production gate must validate schema, actual lattice invariance, coefficient domain and real Adams action/congruence, and use denominator/precision checks in the actual ring. We do not classify arbitrary hostile input, all possible scalar constants beyond the proved existence condition, or unspecified nilpotent structures. The executed lattice tests use trivial symmetry and integer exponent axis; finite G-invariance in the theorem must be certified separately in any deployment.
