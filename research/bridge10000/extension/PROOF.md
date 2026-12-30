# Higher nilpotent powers: toric relative Frobenius compatibility on ε³ and an exact ε⁴ obstruction

## Scope and established prior work
A genuine higher nilpotent extension of the earlier square-zero investigation, NOT an arbitrary λ-ring classification, absolute shtuka theorem, or novel priority claim. Yau's primary paper *Extensions of filtered λ-ring structures over the dual number ring* (2004 preprint, Theorem 3.1 and Example 3.3, https://citeseerx.ist.psu.edu/document?doi=78937d82f4ec999c7cfe52b9a2788e2bae04a477&repid=rep1&type=pdf) already treats constant-coefficient extension from Z[ε]/ε² to Z[ε]/ε³, its congruence and zero-slope case. Yau's *Cohomology of truncated polynomial lambda-rings* https://arxiv.org/abs/math/0501517 also treats classical truncated polynomial λ-rings including the next truncation. Thus the p^s constant-coefficient exponent restriction is established-mathematics territory. The stronger scoped derivation here is the toric relative, potentially variable Laurent coefficient dyadic-orbit/coboundary admission, unique rational form, finite-prime criterion and toric coefficient-resistant cubic obstruction. Sources checked at paper/abstract level; no exhaustive novelty search or formal external referee. Wilkerson's established torsionfree Adams-operation characterization gives λ-ring structures from compatible prime Frobenius lifts.

## 1. Setup: actual nonzero square of nilpotent
Let A be Z[t,t^-1], or Z[t] with τ≥0; R=A[ε]/(ε³), ε² nonzero, ε³=0. Fix integer twist τ and positive integer s. Let each prime p act on base by t→t^p, fix integers, and prescribe mod ε² linear coefficient p^s t^(τ(p−1)):
   Ψ_p(ε)=a_p t^(τ(p−1)) ε + b_p(t) ε², a_p=p^s.
Here b_p integral Laurent/polynomial as appropriate. For p2 the true Frobenius congruence ε→ε² mod2 requires b2≡1 mod2 (constant odd, all other coefficients even); for odd primes require b_p≡0 mod p. This differs fundamentally from square-zero where prime2 kills ε².

Work in Laurent extension (injective for polynomial A) with normalized η=t^(−τ)ε:
   Ψ_p(η)=a_p η+β_p(t)η², β_p=t^(τ(2−p)) b_p.
ψp ψq on η:
   a_q a_p η + [a_q β_p + a_p² β_q(t^p)]η².
Hence commute iff
   a_q β_p + a_p² β_q(t^p)=a_p β_q + a_q² β_p(t^q).      (1)
Define L_(a,p)h=a² h(t^p)−a h(t). Then (1) is L_(a_p,p)β_q=L_(a_q,q)β_p. These linear operators commute. Set A0=a2=2^s (use A0 to distinguish ring A); L_2=A0² S_2−A0 Id. Over Q Laurent it is injective: a nonzero nonconstant highest absolute exponent doubles, cannot cancel, and constant multiplier A0(A0−1)≠0.

## 2. First obstruction: variable-coefficient finite dyadic orbits
For each signed nonzero odd integer o, decompose exponent n=o2^i (i≥0). For Laurent polynomial f define E_o(f)=Σ_i f_(o2^i)/A0^i. Finite support makes sums exact. Every L_2 image has E_o=0 by telescoping. Converse: solve L_2(h)=f coefficient recurrence
   h_(o2^i)=A0 h_(o2^(i−1))− f_(o2^i)/A0, h_(o/2)=0;
if E_o=0, h vanishes at/after last nonzero f coefficient, so finite Laurent solution. If E_o nonzero, recurrence never terminates. Constant h0=f0/[A0(A0−1)] always defined over Q. Thus image characterized exactly by all E_o=0, no truncation approximation.

Suppose even one odd prime q with nonzero a_q admits rational commuting βq. Then L_2 βq=L_(a_q,q) β2. Odd q preserves dyadic index i, maps o→q o, so applying E across all chains yields
   a_q² shift_q E(β2) − a_q E(β2)=0.
The shift multiplies signed odd label by q; if finite sequence E nonzero, maximum absolute label increases and cannot cancel. Therefore E(β2)=0. Conversely when E=0, there is unique rational Laurent h=L_2^-1 β2; for every prime p,
   βp=L_(a_p,p)h.
Indeed L_2βp=L_(a_p,p)β2 by commuting operators, and injectivity yields uniqueness. All pairs commute (1) by same commuting operators. Equivalently rational coordinate ζ=η−h η² diagonalizes all maps to a_p ζ; integral h not required for rational equivalence.

This proves a precise new-to-project higher-order support obstruction: even if β2 obeys mod2 congruence and linear maps commute, a nonzero dyadic-chain invariant prevents any odd rational lift. E.g. β2=1+2t, A0 any even positive≥2: E_1=2, so no odd rational lift even though valid prime2 modulo2. This obstruction disappears when coefficients constant and is not captured by earlier square-zero parity criterion. Polynomial β2 implies h has no negative exponent (a minimal negative exponent would double in L_2 h and survive); hence h lies in Q[t]. With τ≥0, original b_p=t^(τ(p−2))βp remains polynomial if integral.

## 3. Exact integral criterion and all-prime extrapolation
Since β2 integer coefficients, recurrence yields h_n ∈ (1/A0)Z for n≠0 (multiply previous by A0, subtract β2_n/A0). Constant h0=B0/[A0(A0−1)], B0=β2_0 odd due prime2. For odd q, requirement βq/q integral:
   βq/q=q^(s−1)(q^s h(t^q)−h(t)).
At nonconstant exponents, take H=A0 h_nc integer polynomial. Mod A0, q odd unit, so congruence implies q^s H(t^q)−H(t)=0 mod A0. If nonzero coefficient at any nonzero exponent mod A0, its maximal absolute exponent shifts to q times beyond support; impossible. Thus even a single odd q imposes h_nc integral. Conversely integer nonconstant coefficients yield integral βq/q for all odd primes. This is a genuine lattice/integrality condition beyond the rational orbit admission.

Constant condition: h0 reduced denominator D has 2-adic valuation exactly s since B0 odd; odd part divides 2^s−1. For q odd, denominator must divide q^(s−1)(q^s−1). In particular q3 imposes v2(3^s−1)≥s. If s odd, valuation=1; if s even, valuation=2+v2(s) (elementary factorization or LTE); inequality holds exactly s∈{1,2,4}. Conversely for these s, odd q gives divisibility by 2^s because q²≡1 mod8 and q⁴≡1 mod16. Odd factors allowed by D:
- s1: no odd factor (2^1−1=1).
- s2: odd divisor of3; q(q²−1) divisible3 for every prime q.
- s4: odd divisor of15; q³(q⁴−1) divisible15 for every prime q (unit residual groups mod3/5 have exponent dividing4; if q=3 or5, q³ supplies that factor).
Thus allowed constants automatically integral at ALL odd primes, not finite test inference.

Under prime2 congruence and prescribed slopes a_p=p^s, full family exists iff E(β2)=0, h_nonconstant integral, s∈{1,2,4}. Equivalently **prime3 existence as an integral Frobenius lift commuting with supplied prime2 is necessary and sufficient for all-prime extension within this slope family**, because prime3 forces each condition and those conditions prove every prime. Full maps unique for prescribed β2, not uniqueness of isomorphism classes across different β2. Pairwise commutation by equation (1), correct modp on generators, torsionfree Wilkerson criterion. Result is scoped to these slopes, twists and split truncated polynomial rings.

Degenerate all-zero slope branch: if a2=0 and some odd a_q≠0 divisible by q, equation (1) would require a_q² β2(t^q)−a_q β2(t)=0. This forces β2=0 by highest-absolute-exponent and nonzero constant multiplier, contradicting β2≡1 mod2. Hence all slopes must zero. In that case Ψ_p(ε)=b_p ε², all compositions on ε vanish; any admissible b2≡1 mod2 and bq multiple q produce commuting maps. This constant-coefficient phenomenon known, toric case immediate.

## 4. Stronger higher truncation obstruction: ε⁴
Consider an admitted ε³ structure with nonzero slopes and ask to extend to A[ε]/ε⁴ preserving its quotient, same linear slopes and quadratic coefficients. Any endomorphism lifting it has normalized form
   Ψ_p(η)=a_p η+β_p η²+γ_p η³,
   γ_p=t^(τ(3−p)) c_p, c_p∈A.
Prime3 Frobenius now demands γ3=c3≡1 mod3 (constant coefficient ≡1; all nonconstant ≡0). Prime2 cubic coefficient c2 even. In particular γ2,0 integer (even); if polynomial A and τ>0, γ2=t^τ c2 has zero constant.

Apply rational coordinate ζ=η−h η², valid automorphism of Q Laurent truncated ring (linear1), to cubic order:
   Ψ_p(ζ)=a_p ζ+Γ_p ζ³,
   Γ_p=γ_p−2 a_p β_p h(t^p).
This is exact because βp=L_(a_p,p)h, cancellation at quadratic order, and ζ³=η³ mod η⁴. Commutation yields
   a_q Γ_p+a_p³ Γ_q(t^p)=a_p Γ_q+a_q³ Γ_p(t^q).
In particular constants satisfy
   (A0³−A0) Γ3,0=(a3³−a3) Γ2,0.
Define cross_p,0=[2 a_p β_p h(t^p)]_0:
   γ3,0=r γ2,0+C,
   r=(a3³−a3)/(A0³−A0), C=cross3,0−r cross2,0.     (2)
This necessary affine equation is independent of every nonconstant unknown cubic coefficient; a violated 3-adic congruence proves no possible full lift.

- s4: A0=16,a3=81. h0 denominator has 3-adic valuation≤1, h_nc integral. β2 integral, so cross2,0 denominator v3≤1. A0³−A0=4080 v3=1; a3³−a3 has v3=4; r has v3=3. Thus r γ2,0 and r cross2,0 each divisible by3 in Z_(3). β3 divisible3 and h coefficients have denominator v3≤1, a3 v3=4, so cross3,0 divisible3 too. Therefore γ3,0≡0 mod3 for any integral γ2, contradiction. **All admitted s4 toric ε³ structures fail ε⁴ extension with same quotient**, not just constant coefficients, independent of unknown higher terms.
- s2: A0=4,a3=9,r=12. h0=B0/12. Constant-product portions cross2,0=(2/3)B0², cross3,0=9B0². Nonconstant pair contributions to cross2 integral (since h_nc integer and β2 integral), r times them divisible3; nonconstant pair contributions cross3 divisible3. Thus C≡B0² mod3. If β2_0=B0 divisible3, no lift. Other B0 not decided by this necessary constant condition.
- s1 with polynomial A and τ>0: r=4, γ2,0=0 forcibly. Since all h exponents nonnegative no nonconstant terms contribute to constant product, cross2,0=2B0²,cross3,0=9B0², so C=B0². If B0 divisible3 then γ3,0=0 mod3, impossible. Extra obstruction is from polynomial lattice/positive twist. Remaining cases NOT proven extensible; full cubic Laurent/coefficient and congruence classification remains future work.

This next truncation argument is a toric-coefficient extension of a necessary constant obstruction, not priority claim over classical truncated λ-ring classifications.

## 5. Exact deterministic evidence
IDs0000–1599 only; all 1600 actual input tuples (base, twist, prescribed slopes, exact β2 polynomial) distinct, no ID nonce. 450 pass (400 constructive nonzero slopes,50 all-zero slopes);1050 counterexamples (400 nonzero dyadic invariant,300 rational nonconstant denominator,300 constant exponent,50 zero-even/nonzero-odd);100 refused invalid prime2 congruence. Independent coefficient recurrence solve for odd-map equation not using h formula: 3800 exact rational solves including800 admitted held-out prime11/13 maps;400 inconsistent recurrences for orbit obstructions. 10,350 literal actual unnormalized ε³ substitutions comparing pairs;1000 coefficient tamper checks rejected. Full family analytic not extrapolated. For 400 admitted nonzero-slope ε³ cases, equation(2) stores exact affine coefficients and detects191 provable impossible ε⁴ extensions (123 s4,55 s2 constant-divisible3,13 s1 positive-twist constant-divisible3). Remaining209 not settled by constant condition. These extra next-thickness checks are within existing case IDs, not inflated test count. No physical or computational resource advantage claimed by this theorem.

## Reproduce
Run python higher.py in this directory (standard library Fraction, no third-party solver, deterministic seed). cases.json includes each genuine input, first obstruction or accepted exact coefficient representation, and associated cubic obstruction where applicable. SHA256SUMS covers code, proof, results and run log.
