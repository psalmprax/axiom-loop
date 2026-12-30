# Independent quartic toric referee (separate peer review, not counted among million IDs)

Reviewed extension/PROOF.md, quartic.py and general.py. Verdict: specified and existential quartic criteria **sound in the stated split toric positive p^s slope family with admitted lower maps**. No issue requiring theorem correction found. Arbitrary slopes, arbitrary coefficient rings, full shtukas, and novelty claims remain outside scope.

## Linearization / finite support

Starting ψ_pη=aη+βη²+γη³+δη⁴ and F(η)=η−hη²+(h²−g)η³, direct coefficient expansion of ψ_p(F)−aF yields quartic residual D=δ−Q with Q=h_p(β²+2aγ)−3(h_p²−g_p)a²β. Quadratic and cubic vanish exactly using β=a²h_p−ah and γ=a³g_p−ag+β²/a. Thus K_pD_q=K_qD_p, K_p=a⁴S_p−a, and the dyadic recurrence r_i=A³r_(i−1)−D2_i/A is correct. The weighted sum D2_i/A^(3i) is precisely the terminal-zero obstruction. Odd q preserves dyadic index and shifts odd labels by q, hence K_q on finite odd-label support is injective by extreme absolute exponent. Therefore one rational commuting odd map forces vanishing orbit invariant, and the unique rational finite r gives all maps. Constant multiplier A⁴−A is nonzero. No infinite tail, degree truncation or arbitrary finite-prime inference occurs.

The integral chart C=η−Hη²+(H²−G)η³ with H=h−h0,G=g−g0, quartic chart coefficient zero and inverse coefficients (−u,2u²−v,−5u³+5uv), correctly transforms the lower coefficients to constants (factor C=F0^−1 F mod η⁴). Quartic correction uses C_p∘ψ_p∘C^−1 in normalized coordinates, not ordinary conjugation ignoring base action. The formula for d_p in the proof is exactly the η⁴ coefficient after substituting the inverse. Integral chart preserves generator Frobenius congruence in normalized Laurent coordinates; original polynomial support is checked separately. For nonconstant reconstructed r, denominators divide A by recurrence, and odd p3 integrality forces Ar=0 modulo A by finite extreme support. This proves integral r criterion.

## Constant arithmetic / exhaustive residue verification

Independently derived constant Q(a)=h a²(a−1)[(5a+2)g−3h²] from literal expansion. Computed δ_p/p via rational formula with h=B/[A(A−1)], g=(C−B²/A)/(A³−A), r=(D−Q(A))/(A⁴−A). Recomputed polynomial coefficient vector of (B³,BC,D) by evaluating (B,C,D)=(1,0,0),(1,1,0),(0,0,1), independently of extension implementation. All residue row sets agree:
- s1 mod8: (0,0,0),(0,0,4),(0,4,0); mod3: zero; mod7: (0,0,0),(0,5,4),(0,6,2).
- s2 mod64: (0,0,0),(0,0,32),(0,32,0); mod27: (0,0,0),(0,3,9); mod5,mod7 zero.

Since B odd and C,D even, the first parity rows vanish. The exact restrictions reduce to D+3BC=0 mod7 for s1 and BC+3D=0 mod9 for s2. Actual p7 or p3 enforces each necessary restriction; all possible prime residues are covered by the unit classes plus the one prime divisor of each prime-power modulus, proving sufficiency by CRT. Independently exact-rational checked 168 s1 and 176,128 s2 small representative input triples with admitted cubic constants, using primes 2,3,5,7,11,13,17,19,23,29,31. No disagreement. These checks are uncounted peer validation, not additional million campaign inputs and not substitute for the residue proof.

Existential D condition correctly gives s1 always solvable with some even D, s2 iff 3|C because B a unit mod3. For polynomial normalized twist τ>0, original quartic2 support requires normalized coefficients ≥2τ; after integral chart, D=0 and low nonconstant coefficients forced by chart shift. Recurrence low-degree r coefficients fixed permanently. Original quartic3 needs normalized support ≥τ, and higher r choices cannot change those coefficients. At p≥5 upward shift is harmless. In Laurent or τ=0 case r_nc=0 is a valid existential choice.

## Independent replay of prior 208 lower-admitted cases

Reconstructed all β_p,γ_p from archived actual h,g, then compared literal truncated polynomial substitutions on original normalized η through η⁴, using a separate sparse Laurent series multiplication implementation and no import of the extension code. Verified **201 accepted cases and 1,005 literal commuting maps**, checking exact quartic integrality/congruence/support.

The five polynomial support refusals independently follow from a nonzero commutator residual at degrees *necessarily zero* for both K2δ3 and K3δ2 when δ2 support≥2τ and δ3 support≥τ. With δ2=δ3=0, literal residual ψ2ψ3−ψ3ψ2 at a forbidden exponent proves failure no matter high coefficients:
- prior192, τ=5: exponent4 residual 86190.
- prior264, τ=4: exponent2 residual −94550940; exponent3 945239736.
- prior315, τ=2: exponent1 residual −298805796.
- prior378, τ=6: exponent4 residual 97832280.
- prior390, τ=6: exponent2 residual 126566730 (additional exponents3,4,5 nonzero).
Two Laurent constant refusals independently reproduced after literal integral chart transformation: prior322 (s2, B=−1531,C=−2464) and prior341 (s2,B=−2579,C=2176), both C not divisible by3. Therefore 201/208 extension successes and 7 genuine obstructions confirmed, not merely failed search.

## Important scope caveat

The all-zero slope branch was trivial at cubic order ε⁴, but ε⁵ now retains (ε²)^2, so quartic compositions can have nonzero terms. Do not extrapolate the earlier all-zero automatic admission or divide by a=0. The positive-power theorem explicitly excludes this case, and its own claims are unaffected. Mixed slopes and other nonreduced structures remain open here. No claim of global mathematical priority or full absolute shtuka was assessed.
