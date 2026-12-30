# Complete scoped cubic extension criterion (relative toric ε⁴)

This is a finite coefficient theorem for split truncated polynomial algebras with prescribed lower-order Frobenius lifts and prime-power slopes. It resolves all 209 previously undecided ε⁴ cases of this family, NOT general non-split nilpotent rings, unknown slopes, higher arbitrary powers, or absolute shtukas. No claim of global novelty or priority.

## 1. Setup and exact criterion

Let A=Z[t,t^-1], or Z[t] with τ≥0. Given ε³ structure in the preceding theorem, with a_p=p^s and s∈{1,2,4}, normalized η=t^-τ ε (in Laurent extension), β_p=a_p² h(t^p)−a_p h(t), h rational Laurent, all h_nonconstant integral, constant h0=b0/[A0(A0−1)], A0=2^s, b0=β2_0 odd. For polynomial case h is polynomial. The actual original ψp(ε) coefficients linear a_p t^(τ(p−1)), quadratic b_p=t^(τ(p−2))β_p. All lower maps already valid.

Seek extension to A[ε]/ε⁴ preserving lower data:
   Ψ_p(η)=a_p η+β_p η²+γ_p η³,
   γ_p=t^(τ(3−p))c_p, with c_p∈A.
Prime2 requires c2 even, prime3 requires c3≡1 (mod3) (constant 1, all other coefficients0), p≥5 requires c_p≡0 modp.

Put K_(a,p)(g)=a³g(t^p)−a g(t), and P_p=β_p²/a_p. Then all rational finite cubic lifts commuting with prescribed Ψ_2 are uniquely given, whenever they exist, by
   γ_p=K_(a_p,p)(g)+P_p.                                      (C)
For a given γ2, let C2=γ2−P2. Define weighted nonconstant dyadic invariants E_o(C2)=Σ_i C2[o 2^i]/A0^(2i) for each signed odd nonzero o. Rational finite lift exists iff E_o(C2)=0 all o. Then unique g=K_2^-1(C2), explicit coefficient recurrence
   g_(o2^i)=A0² g_(o2^(i−1))−C2[o2^i]/A0, initial0,
   g0=C2[0]/[A0(A0²−1)].
All primes' maps via (C). Polynomial γ2 and β2 imply polynomial g.

For s1 or2 and specified integral c2 even, full integral Frobenius lift exists iff the rational condition holds, all g_nonconstant coefficients are integers, and:
- s1: γ3,0=4(γ2,0−P2,0)+P3,0 ≡1 mod3. (Laurent cross terms can affect P2 constant; do not silently substitute β2_0²/2 there.)
- s2: b0 not divisible by3.
For s4, no lift for any even integral c2 (the already proved constant obstruction). A single prime3 integral Frobenius lift commuting with supplied prime2 is necessary and sufficient for all-prime extension within this restricted family with prescribed γ2; all q≥5 constraints follow analytically. Existence not inferred from testing primes.

When γ2 is NOT prescribed, complete existential criterion:
- s4: impossible.
- s1: all Laurent cases and polynomial τ=0 cases extend; polynomial τ>0 extends iff b0 not divisible3.
- s2: require b0 not divisible3. Laurent and polynomial τ=0 then extend. Polynomial τ>0 additionally require h_n even for all 1≤n<τ.
Thus earlier constant-only obstruction was incomplete: a nonconstant polynomial lattice obstruction exists, and the complete criterion now resolves it.

## 2. Derivation of rational formula / orbit condition
The earlier ε³ result gave β_p=L_(a,p)h=a² h(t^p)−a h(t). Rational coordinate ζ=η−h η² (invertible since linear coefficient1) kills quadratic terms, and directly
   Ψ_p(ζ)=a_p ζ+Γ_p ζ³,
   Γ_p=γ_p−2a_p β_p h(t^p).
Composition on ζ modulo ζ⁴ shows compatibility iff K_p Γ_q=K_q Γ_p. Now define C_p=γ_p−β_p²/a_p. Identity
   2a_p β_p h(t^p)−β_p²/a_p
    =a_p³ h(t^p)^2−a_p h²=K_p(h²)
implies Γ_p=C_p−K_p(h²). Operators K_p commute, hence cubic compatibility iff K_p C_q=K_q C_p. K_2 injective on Q Laurent: highest absolute nonzero exponent doubles and cannot cancel; constants multiply A0(A0²−1)≠0. Its image is exactly the vanishing weighted dyadic invariants, by recurrence and terminal tail. Any rational finite odd-q lift implies E(C2) vanishes: odd q preserves dyadic index, equation K_2 C_q=K_q C2 gives a_q³ shift_q E(C2)−a_q E(C2)=0. Nonzero finite E impossible by maximal absolute label under q dilation. Conversely E=0 yields g=K_2^-1 C2 unique; C_p=K_p g solves all pairs; injectivity gives uniqueness for every prescribed γ2. A negative exponent in g would double to uncancellable minimal exponent of C2, hence polynomial C2 gives polynomial g.

## 3. Integral constraints for fixed cubic coefficient
Write β2=b0+A0 f, f ordinary integral Laurent with f0=0, since h_nc integral. For s1/2, P2=β2²/A0=b0²/A0+2b0 f+A0 f²; all nonconstant coefficients are even integers. For valid integral c2, C2_nc integer, and coefficient recurrence yields every g_nc denominator dividing A0. For odd q, with s=1 or2, P_q integral because βq divisible q, and division by a_q=q^s of its square is integral. Thus integrality of γq forces K_q(g) integral. Put G=A0 g_nc integer, reduce K_q(G) modA0. q odd invertible modulo2^s; finite nonconstant support modA0 cannot satisfy a_q² G(t^q)−G(t)=0 by maximal absolute exponent. Hence G≡0 modA0, g_nc integral. Conversely integral g_nc makes K_q(g)_nc divisible q for every q.

### s1 constants / prime3
A0=2. C2,0=γ2,0−P2,0 where P2,0=b0²/2+integer even correction from f² terms (Laurent only). g0 denominator divides12; for q≥5, q(q²−1) divisible12q, hence K_q(g)_0 divisible q. P_q divisible q because βq divisible q and a_q=q. Thus every q≥5 automatic. For q3, K_3(g)_0=24 g0=4(γ2,0−P2,0). P3 divisible3; require γ3,0≡1. The exact constant equation above handles Laurent mixed signs. In polynomial base P2,0=b0²/2, P3,0=3b0², so γ3,0=4γ2,0+b0².

### s2 constants / primes3 and5
A0=4. P2,0=b0²/4+4 integer correction; g0=N/240 for N integral. K_3(g)_0=(9³−9)N/240=3N, hence multiple3. β3=3²(3² h(t³)−h), β3/3 nonconstant coefficients multiple3, constant2b0. P3=(β3/3)² therefore ≡b0² mod3 as polynomial. Require b0 not divisible3.
At q5, K_5(g)_0=(25³−25)N/240=65N, multiple5. For q≥7 prime, q⁴−1 divisible240, so K_q(g)_0 multiple q. For q≥5, βq/q=q(q² h_q−h) is divisible q in integral coefficient ring because denominator of h0 divides12, coprime to q, and h_nc integral. Thus P_q=(βq/q)² divisible q²; all q≥5 automatic. This is explicit prime5 check, not finite extrapolation.

### s4 necessity
Prior ε³ theorem allows s4 only in addition to s1/2. For any proposed integral cubic γ2, g0=(γ2,0−P2,0)/(16³−16) has denominator v3≤1 (P2,0=b0²/16+integer correction). At q3, K_3 constant multiplier 81³−81 has v3=4, so K_3(g)_0 has v3≥3. β3 coefficients have v3≥3 (h0 denominator v3≤1, h_nc integral), hence P3=β3²/81 coefficients divisible by3 in Z_(3). Thus any rational candidate γ3 constant divisible3, cannot be Frobenius ε³ mod3. No s4 lift even allowing arbitrary nonconstant cubic coefficients.

For polynomial given c2, g polynomial and actual c_p=t^{τ(p−3)}γ_p polynomial for p≥3. Prime2 support already part of input. For Laurent, exponent unrestricted. This completes fixed coefficient sufficiency/necessity. All prime maps commute rationally, integral and correct congruence by above; torsionfree Wilkerson Adams characterization gives full λ-ring structure.

## 4. Existential construction of an admissible c2
Laurent and polynomial τ=0: choose g_nc=0, then γ2_nc=P2_nc even integral, and support permitted. For s1 choose even γ2,0 satisfying exact q3 residue (three choices0,2,4 cover residues); s2 if b0 not divisible3 choose γ2,0=0. Solve g0 from K2 constant. Polynomial τ>0 requires γ2=t^τ c2 supported at degrees≥τ (c2 polynomial), hence γ2,0=0. This forces s1 b0 not divisible3; s2 already same. Low positive exponents 1≤n<τ require K_2(g)_n=−P2_n, hence recurrence
   g_n=A0² g_(n/2) + P2_n/A0 for n even,
   g_n=P2_n/A0 for n odd.
For integral g_nc, this possible iff every P2_n divisible A0 in that range. s1 A0=2, automatically (P2_nc even). s2 A0=4, P2_n=2b0 f_n+4(f²)_n, so 4 divides iff f_n even iff h_n even because f(t)=A0 h_nc(t²)−h_nc(t). These are exact independent lattice conditions; if any fails then no integral g possible. If all pass, construct g_n recursively for n<τ and set other nonconstant g coefficients0: γ2_nc even integral and supported≥τ. The fixed theorem then supplies all-prime lift and explicit maps. Thus existential criterion complete with actual construction, not a search upper bound.

Example new obstruction: s2,dummy twist τ=2, A=Z[t], h0=1/12 and h1=1. The ε³ extension exists (β2=1−4t+16t²), but P2_1=−2; γ2_1=0 demanded because τ=2. Recurrence g1=P2_1/4=−1/2, contradicting integral odd-prime criterion; impossible although constant prime3 condition passes. This distinguishes polynomial lattice from Laurent case.

## 5. Prior unresolved cases and 16,000 deterministic exact cases
Previous bridge10000: 400 admitted nonzero-slope ε³ cases,191 provable impossible ε⁴ from constant obstruction,209 undecided. Current complete criterion classifies prior209 in prior209.json (208 constructive full-prime cubic extensions, 1 exact new polynomial low-coefficient obstruction). Total208 admit /192 impossible among those400. For each admitted case explicit γ2 and g supplied, independently solved q3/5/7 coefficient equations and literal ε⁴ composition, plus heldout primes11/13. No remaining undecided in this fixed family among those prior400. Degenerate all-zero slope branch not part of this theorem or 209 targeted cases.

New IDs00000–15999 exclusively: 8000 existential inputs across valid ε³ slope families s1/2/4, polynomial/Laurent and twists; 4000 specified admissible γ2; 1000 specified dyadic orbit obstruction;1000 specified nonconstant rational denominator;1000 specified prime3 constant failure;1000 invalid prime2 cubic congruence. Real distinct input tuples contain lower β2 coefficients, ring, twist, slope and actual c2 where specified, not ID nonce. For rational fixed cases independently solve K2(C_q)=K_q(C2) by coefficient recurrence for q3/5/7; verify γq equals explicit formula; literal composition direct on unnormalized original ε basis, including cross term 2 a b in cubic coefficient. For admitted heldout primes11/13 literal commute checks. Exact direct tamper adds constant to cubic q3 map and literal comparison detects. Analytic theorem gives global conclusions; finite panel not full-prime inference. Final measured counts in run log and cases, same IDs no duplication. No claim of physical evidence or improved quantum circuits.

## 6. Established math and limits
Classical constant-coefficient extension literature already exists: Donald Yau, *Extensions of filtered λ-ring structures over the dual number ring* (2004 preprint, https://citeseerx.ist.psu.edu/document?doi=78937d82f4ec999c7cfe52b9a2788e2bae04a477&repid=rep1&type=pdf), *Cohomology of truncated polynomial lambda-rings* https://arxiv.org/abs/math/0501517 and *On lambda-rings and topological realization* https://arxiv.org/abs/math/0501515 discuss truncated rings. The latter includes known Z[x]/x⁴ classifications; do not present constant specialization as new. Borger's established Frobenius geometry https://arxiv.org/abs/0906.3146. New-to-project contribution is complete exact relative toric variable-coefficient cubic criterion and polynomial support obstruction under fixed slope family, with constructive all-prime maps and dyadic admission. No exhaustive novelty search or peer-reviewed priority. Extending to ε⁵, arbitrary slopes, nonsplit algebras, multivariable toric maps or unknown quotient structure requires further work; not settled by this theorem.

Reproduce with python cubic.py (standard library Fraction; base_higher.py archived prior exact routines). Reads prior bridge10000/extension/cases.json for prior209 supplementary file. Results compact streamed to cases.json upon full completion.

## Final measured totals (completed)
16,000 distinct inputs and IDs0–15999, 7,826 pass full-prime criterion, 7,174 constructive counterexamples, 1,000 invalid cubic2 refused; zero failed. Existential8,000: 3,826 admitted, 4,174 impossible (2,567 s4; 919 s2 constant; 532 s1 positive-twist constant; 156 new s2 low-coefficient ideal obstructions). Specified8,000:4,000 admitted;3,000 counterexamples (one thousand each cubic dyadic orbit, nonconstant cubic denominator, prime3 constant);1,000 invalid prime2 refused. 29,478 independent rational coefficient solves, 1,000 independent inconsistent recurrence checks, 74,608 literal original ε⁴ pair compositions,15,652 held-out p11/13 maps,9,826 literal tamper negatives rejected. Actual runtime139s. Prior all400 rechecked: 208 admitted/192 impossible, exactly confirms all191 previous impossibilities and adds old ID63 as new polynomial low-coefficient obstruction (n=3, h_n=−13 odd, required P2_n/A=−13715/2). See summary.json.
