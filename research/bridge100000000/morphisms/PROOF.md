# Infinite-depth integral splitting theorem and arbitrarily late finite-depth admission

## 1. Scope

This continues the prior arbitrary-depth diagonal moment theorem, **not** a classification of arbitrary λ-rings or absolute shtukas. Let M be a finite-rank free abelian lattice, G act by lattice automorphisms, and work in Z[M]^G[[ε]], T=1+ε. The prescribed Adams maps are ψ_k(u)=u^k on monomials, ψ_k(T)=T^k. On each finite truncation these commute and satisfy prime Frobenius congruence, and the torsion-free characterization gives the specified special λ-structure; the completed object is the compatible inverse limit. All coefficients are ordinary integers. We do not allow arbitrary scalar Adams lifts, torsion, non-split nilpotent rings, localized coefficient rings, infinite rank, or uncontrolled support. Finite support of reduced character is assumed; by the earlier finite-depth rank criterion no monomial of zero reduced multiplicity can acquire a tangent at any order.

For one local monomial u, its reduced multiplicity is r≥0 and its character is
u [r+Σ_{k≥1} c_k ε^k].
The earlier diagonal-moment theorem identifies rank-r admission modulo ε^(d+1): define P_m=Σ_{k≤m} k! S(m,k)c_k, E_0=1 and Newton E_m via mE_m=Σ_{j=1}^m (−1)^(j−1) E_(m−j)P_j. Admission iff E_(r+1),…,E_d vanish. If d≥r the first r coefficients fix a monic degree-r polynomial
f(Y)=Y^r−E_1Y^(r−1)+…+(-1)^r E_r
whose algebraic roots α_1,…,α_r determine every higher rational continuation coefficient uniquely:
c_k=Σ_i binom(α_i,k).
This follows from equality of moments and δ=logT, X/u=Σ_i e^(α_i δ), through any finite d. This formula applies to the compatible rational continuation when every finite rank-r lifting is sought.

## 2. Infinite-order admission iff the exponents split over the integers

**Theorem.** A finite-rank local character admits compatible integral rank-r continuations to every finite nilpotence depth if and only if all the algebraic moment roots α_i are integers. Equivalently, every such all-order integral character in the prescribed completed target splits locally into a finite multiset of genuine line elements u T^a, a∈Z. This is stronger than finite-thickness admission, where nonsplit characters exist.

**Proof.**
The converse is immediate: negative as well as positive integer binomial coefficients are integers; u T^a is a genuine line element and r line elements give rank r at all depths.

For necessity, uniqueness of the rational continuation implies that if integral continuations exist to arbitrarily high depths, they have compatible coefficients, namely all c_k above, and the full formal series
F(ε)=Σ_i (1+ε)^(α_i)
has integer coefficients. Choose a nonnegative integer N so Re(α_i+N)>0 for every i (finite set). Then (1+ε)^NF(ε) still has integer coefficients. For any complex number β with Re β>0, the binomial coefficients binom(β,k) tend to zero: if β is a nonnegative integer this is immediate; otherwise the ratio of successive magnitudes is |1−(β+1)/(k+1)|. Since Re(β+1)>0, for sufficiently large k it is at most 1−c/(k+1) for some c>0. The product tends to zero by the harmonic-series divergence. Thus every coefficient of (1+ε)^NF tends to zero as k→∞. Being integer, it is eventually exactly zero. Hence the multiplied series is a polynomial in ε, equivalently in T=1+ε.

Substitute the formal logarithmic parameter T=e^δ into the polynomial identity. The finite sum Σ_i e^((α_i+N)δ) equals a finite linear combination of exponentials e^(jδ) for nonnegative integers j. Distinct complex exponentials are linearly independent as formal series: the first K derivatives at zero form a Vandermonde system on K distinct exponents. Each distinct α_i+N occurs on the left with positive integer multiplicity, so its exponent must occur among the polynomial's nonnegative integer exponents. Therefore α_i∈Z for all i. End proof.

Because local rank conditions for distinct monomials are independent by their distinct poles, the theorem applies coordinatewise to the full character. G-invariance requires the finite line multiplicity data to be constant on G-orbits, not arbitrary independently chosen gauges. Rank-n GL-polynomial source maps are obtained by total multiplicity ≤n; localized GL requires equality, SU additionally product monomial=1 and sum integer line exponents=0 (determinant as before). This is a fixed-target result; no worldwide priority claim is made. The proof is elementary once the finite moment theorem is available, and uses no unverified analytical conjecture.

## 3. No uniform finite-depth cutoff even at rank two

**Corollary.** For any finite D≥2, there is an integral rank-two character modulo ε^(D+1) that has no compatible integral continuation to every depth. A fixed finite-depth test cannot certify the infinite-order splitting property on this unbounded coefficient domain.

Start with two integer exponents a,b, sum S=a+b and product Q0=ab. Replace Q0 by Q=Q0+L D!, keeping S fixed, where L is a positive integer large enough for discriminant S²−4Q<0. The new moment roots are genuinely noninteger. Power sums satisfy P_0=2, P_1=S, P_m=SP_(m−1)−QP_(m−2), hence are congruent to original split moments modulo D! for all m by induction. The numerator of c_k is a signed Stirling-first-kind integer combination of those moments, so for every k≤D the new numerator is congruent to its integer-binomial split counterpart modulo k! (since k! divides D!). Thus all c_1,…,c_D are integers. The finite moment theorem gives rank-two admission at that depth. Yet the infinite splitting theorem excludes all-order extension. A particularly simple family uses a=b=0 and Q=D!, yielding S=0,c_2=−D! and negative discriminant. This gives arbitrarily delayed obstructions; it does not assert the first obstruction occurs at D+1.

The finite theorem also permits examples with later-than-previously-tested failures. The campaign below found 56,000 first failures at order8 and 22,000 first failures at order10. Finite-through-10 counterexamples mean counterexamples to a proposed cutoff, *not* refutations of the moment theorem.

## 4. Native campaign: exact domain, oracle and receipts

Exactly 16,000,000 distinct inputs, IDs16000000…31999999, all rank-two, typed horizon10 and infinite-continuation question (prior finite panels only tested depth≤7). For index i=ID−16000000, S=floor(i/4000)−2000 ∈[−2000,1999], j=i mod4000, p=S mod2 ∈{0,1}. Define discriminant Δ:
- j=0…1999: m=2j+p, Δ=m², split controls;
- j=2000…2999: m=2(j−1999)+p, Δ=m²+4, positive nonsquare near-miss controls;
- j=3000…3999: m=2(j−3000)+p, Δ=m²−4·10!, negative discriminant finite-through-10 controls.

The mathematical input is (rank=2,horizon=10,infinite=true,c1=S,c2=binom(S,2)−Q) with Q=(S²−Δ)/4 integral. The grid is injective: S recoverable from c1, Q recoverable from c2, then Δ recoverable from S,Q; the three discriminant classes are disjoint, and m strict increasing within class. For middle Δ, m≥2 and m²<Δ<(m+2)² of same parity, so no integer square; last Δ negative since m≤1999 and 4·10!>m². No nonce or ID masquerades as a mathematical parameter. The third class directly implements the arbitrary-depth corollary at D=10. Every instance is individually evaluated, with no inference of counts from repeats.

Primary arithmetic: exact characteristic recurrence for P_k, signed Stirling-first-kind numerator N_k=Σ_{m=1}^k s(k,m)P_m=k!c_k. Independent per-case oracle: in quadratic algebra Q[Y]/(Y²−SY+Q), multiply the literal falling-factorial factors Y,Y−1,…,Y−k+1. If remainder is a+bY, trace is 2a+Sb; compare to each N_k, not just integrality. Infinite splitting evaluated by adjusted integral discriminant square criterion and separately by monotone integer root search over a≤S/2. All ten coefficients and both splitting decisions checked for each case. The signed 128-bit primary arithmetic is safe over the entire generated range: |S|≤2000, |Q|≤5,000,000 and root moduli≤5000. |P_k|≤2·5000^k. Sum of absolute Stirling terms is bounded by 2·Π_{j=0}^{k−1}(5000+j)≤2·5009^10<2^127. Scalar remainder recurrence a'=-Qb−ja,b'=a+(S−j)b has weighted norm |a|+5000|b| increasing by at most factor 5009 per step, also within 128-bit bound. Intermediate products/sums follow these same bounds. Hashing uses unsigned conversion deliberately for canonical two's-complement bytes, not signed overflow.

A separate native replay (replay.cpp) reconstructs all 16M inputs via direct discriminants, independently multiplies explicit 2×2 companion matrices for the falling-factorial trace, uses separate monotone integer root search, and reproduces all 160 SHA256 block digests. The complete independent replay was additionally re-run with undefined-behavior sanitizer enabled and exited 0 (including signed overflow checks). Each block contains 100,000 cases; case digest bytes are fixed-width signed LE 128-bit integers for ID,S,c2,Q,Δ,family,status,first failed order, ten numerators, then actual roots or zero sentinel for nonsplit. Summary digest is SHA256 of concatenated ASCII block digests. Compact witnesses retain each block's first pass/refusal/counterexample, with all exact numerators; separate Python replay checks all 480 witnesses, ledger continuity, count totals and digest. Full case data need not be materialized as JSON; source and exact domain regenerate it.

Results: 8,000,000 pass (actual infinite-split), 3,980,000 refused (first nonintegral coefficient occurs by order10), 4,020,000 counterexamples (rank-two integral through order10 but no infinite integral continuation). All 160,000,000 coefficient comparisons, 16,000,000 independent splitting decisions, and full replay block hashes agree. First failed order distribution: 2,000,000 at 3; 1,668,000 at4; 234,000 at6; 56,000 at8; 22,000 at10. 12,020,000 passed every finite coefficient through 10; of these 8M split indefinitely, 4.02M do not. This sharply distinguishes finite admission from infinite classification.

This is exact character arithmetic in one explicitly prescribed target, not a physical quantum result, not a universal mathematical representation, and not a claim that one finite benchmark implies unlimited mathematical generalization. The all-order theorem and no-cutoff corollary are rigorously scoped new-to-project results; worldwide priority has not been established.
