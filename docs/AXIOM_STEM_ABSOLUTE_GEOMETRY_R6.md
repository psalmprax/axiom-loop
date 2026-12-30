# AXIOM-STEM Absolute Geometry R6 — coupled arithmetic and certified finite decisions

R6 takes the R5 review seriously: the original power/Dickson towers do not capture all coupled geometries. This is a tested research prototype, not an absolute shtuka over Spec Z, a proof of worldwide novelty, or a new competitive decoder submission.

## Main mathematical results

1. **Sharp finite-prime test:** for rank-n symmetric-character maps (polynomial, localized GL, determinant-one SU) into invariant integral Laurent rings, checking every prime p≤n+1 is equivalent to all-prime compatibility. Each such prime is individually necessary uniformly (except trivial SU(1)); cyclotomic counterexamples prove sharpness. Accepted maps are positive, invariant monomial multisets with the appropriate rank and determinant. The classification by all-prime preservation follows known splitting theory; our additional finite criterion is a candidate contribution.
2. **Coupled type-A rigidity:** the specified squaring map on determinant-one character rings uniquely determines every integral prime lift without a polynomial-degree assumption. The proof classifies its centralizer via power-stable root sets, a torus-cover argument and Weyl orbit sizes. The two-variable SU(3) nonconstant classification was already published in Lidl–Mullen 1986, Theorem 3.2; the general-rank proof and twists for general dilation are included without a priority claim.
3. **Correction candidate for Lidl–Mullen Theorem 3.3:** all integral maps commuting with H₂=(x²−2y,y²) are classified by five families. In particular F=(xy,y³) is dominant and satisfies F∘H₂=H₂∘F=(x²y²−2y³,y⁶), but is omitted by the printed 1986 statement. The corrected dominant family is (y^b D_(a−b)(x,y), y^(a+b)), a>b≥0. H₂ and H₃ together certify all-prime compatibility. Specialist and errata review still required before asserting a published correction as ours.
4. **Toric relative extension:** the quadratic R5 criterion works for any compatible mod-p-injective toric base, including nontriangular Weyl rings. A monic degree-q lift for an odd prime has an exact extension test and precisely two completions if accepted (opposite quadratic signs). Six even-nonmonic odd-prime cases remain unknown.
5. **Nonreduced extension:** normalized quadratic lifts over torsion-free nilpotent augmentations are classified by m_p D_p(y,d), with explicit line-unit, congruence, determinant and cross-prime cocycle constraints. The unit chart has an exact modulo-4 square test; the one-variable arbitrary-order branch has a parity criterion. This addresses the review's dual-number counterexample beyond order two.
6. **Coupled first-order deformation rigidity:** for n=3,4,5 on Z[ε]/ε² with α₂=2, base ψ_p(ε)=α_p ε and standard reduced character power maps, an even quadratic correction a extends iff it is DP₂ w−2w(P₂) for an affine vector field w in Z[e]_affine^(n−1)+Z·(e₁,2e₂,…,(n−1)e_(n−1))/n, with n|c(α_p/p−1) for every odd p, c the residue of w. Exact rational gauge recognition, matrix minor identities and Smith factors establish the finite-rank result. The full-prime corrections are uniquely DP_p w−α_p w(P_p), no later correction degree assumption. Independent referee confirmed rank3 and rank4/5 proof and exact data.
7. **Periodic obstruction:** SU(n≥3) cannot be λ-isomorphic to a triangular normalized R5 tower. Fixed algebra contains nonrational factors; exact torsion/Galois certificates and a totient DP count rational fixed factors without enumerating all geometric points. The ambient fixed-point theory itself is prior art.

## Executed validation

| Track | Exact evidence |
|---|---|
| Weyl morphisms | 120 matched rank3–6 panels, 596 admitted maps, 23,400 bounded constant vectors, 36 omitted-prime examples, 10 fractional root controls, 156 independent companion comparisons; 546 negative certificates, 2,331 tamper rejections |
| Coupled type-A | 137,781 bounded SU3 trace candidates, 8 exact solutions, 1,200 mutations, 4,356 orbit partitions, 891 prime congruence candidates, 840 general dilation/twist cases, 254 nonreal fixed witnesses |
| 1986 correction | 289,871 filtered exact polynomial-pair comparisons (three overlapping panels); 784 prime checks, 224 deliberate tamper rejections, 48 large-degree comparisons, 120 semigroup pair tests |
| Toric extension | 312 inputs: 72 accepted, 222 rejected, 6 unknown, 12 refused; 504 concrete prime maps, 189 literal commutations, 312 tamper checks |
| Nilpotent | 1,364 mod4 square profiles (62 admitted, 1,302 refused); 160 independent symbolic coefficient solves; orders2–8, multivariate non-diagonal base tests, omitted-prime and cross-prime negatives; see receipts |
| Coupled deformation | 72 A₂ affine and 72 structural negatives; 360 prime congruence checks, 111 fractional residue refusals; n4/5 constant matrix minors, 45 quadratic admissions and 135 prime admission checks including 59 refusals; independent referee verified all finite-rank proof certificates |
| Fixed algebra | 35 full panels, 17,481 points, 1,483 field components, 82,264 Galois actions; 15 Gröbner comparisons, 60 rational count certificates (25 large n≤256); 545 corrupt certificates rejected |
| Unified prototype | 26 entrypoint tests across 6 operations including unknown/refused cases |

These finite checks support exact constructions and proofs inside the stated domains, but are not independent professional peer review or formal kernel proofs of every theorem.

## Measured bounded performance

- Weyl orbit count DP versus matched optimized enumeration with group actions precomputed: 120/120 faster, **24.39× median**, minimum 1.34×. Charging setup separately per panel: 112/120 faster, 5.54× median. 40 singleton orbits at rank6: exact 9,366,819 combinations counted using 281 DP states (closed-form matched). Not general-purpose universal acceleration.
- Rational fixed-component DP: 4.21× median versus independent direct rational-only enumeration (same output); exact through 256 latent roots. Full fixed algebra orbit enumeration won 20/35, 1.25× median versus stronger direct oracle, with losses retained. Rational factors at n=256,m=2: 658,323,660,703 out of 2^255 geometric fixed points; no enumeration of 2^255 points.
- No new production decoder CCX result, QEC threshold, physical or LLM improvement has been measured in this wave.

## Unified entry point

Requires Python 3 and SymPy. Run:
    python axiom_r6.py request.json
    python test_unified.py

Every polynomial is a list of [exponent-vector, nonzero integer coefficient] rows. Example (the 1986 counterexample):
    {"operation":"dickson-centralizer","P":[[[1,1],1]],"Q":[[[0,3],1]]}

Other exact bounded operations:
- toric-extension: {base: SU3/SU4/SU3xT/GL3/Sp4/T3, prime: 2/3/5/7, F: sparse Laurent with last variable y}
- weyl-morphism: {dimension,rank,kind: su/gl-loc/gl-poly,coefficients: list of e_i images,generators: list of unimodular matrices}; no group generators means split torus.
- periodic-rational: {rank:1..256,power:2..2^63-1}
- coupled-deformation: {rank:3/4/5,odd_prime_multiplier:k,a:list of even quadratic correction polynomials}, specifying the actual all-prime base policy α2=2, αp=kp for every odd p.
- nilpotent-unit: {nilpotence_order:2..12,odd_prime_multiplier:k,d_coefficients:[1,...]}, specifying binomial maps αp=p for p<r or p=2, αp=kp odd p≥r, ensuring actual base Frobenius congruence.

'Unknown' and 'refused' are intentionally separate from mathematical rejection. The unified front end has explicit resource/domain caps and emits JSON proof witnesses, with direct literal or standalone independent replay according to route. Separate track modules support wider exploratory domains. Do not equate this front end with production implementation for general absolute shtukas.

## Reproduction and sources

Each track's PROOF/README and stored receipts identify the executable checks and closest prior art, including Clauwens (1994), Lidl–Mullen (1986), generalized Chebyshev/Weyl literature, classical splitting principle, recent Nie–Zhao work and λ-ring deformation/cohomology. The exact finite-prime criterion and residue-n coupled rigidity are candidate research contributions requiring a deeper bibliographic and external mathematical review. No broad novelty claim.
