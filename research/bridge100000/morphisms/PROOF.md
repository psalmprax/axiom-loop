# Third-order multiplicative-coordinate λ-character admission (ε⁴=0)

## 1. Scope and target

Let M be a finite-rank free abelian lattice, G a group acting by lattice automorphisms, and R=Z[M]^G. Work in A=R[ε]/ε⁴. Use coefficient Adams identity on Z, monomial Adams ψ_k(u)=u^k, and ψ_k(ε)=(1+ε)^k−1. These commute, satisfy ψ_kψ_l=ψ_kl by literal composition, and satisfy ψ_p(a)≡a^p mod p for every prime p by the binomial theorem in characteristic p. A is torsion-free; the standard torsion-free commuting-Frobenius criterion supplies its λ-ring structure. Alternatively the following character argument constructs the exterior series directly and uniquely by Newton identities. This explicit family extends the previous ε³ weight-one example; no general third-order scalar weight, non-split extension, torsion, finite-prime sufficiency, or absolute-shtuka claim is made.

Write
X = Σ_u u(r_u+c_u ε+d_u ε²+e_u ε³)
with finite support, integer coefficients constant on G-orbits, and r_u≥0 integer. Zero multiplicities are permitted. Let r=Σr_u. The scope is an ordinary Laurent symmetric character target; this includes the reduced character multiset setting of the preceding ring-morphism theorem. A negative r_u already gives a pole in the reduced exterior series at t=−1/u, hence cannot be admitted. Conversely each r_u≥0 gives a reduced polynomial. For positive rank ambient character map from a rank-n polynomial GL-character ring, r≤n is required; localization at top exterior power requires r=n; determinant-one SU-character requires r=n and λ^n(X)=1.

## 2. Exact finite local criterion

For each monomial u:
- r_u=0: c_u=d_u=e_u=0.
- r_u=1: d_u=binom(c_u,2), e_u=binom(c_u,3).
- r_u=2: 2 e_u=(c_u−2)d_u−binom(c_u,3).
- r_u≥3: arbitrary integers c_u,d_u,e_u.

Here binomial integers are defined for negative integers by the polynomial formula. These conditions plus r≤n are necessary and sufficient for λ_t(X) to be a polynomial of degree ≤n. In particular **second-order admissibility does not imply an integral third-order lift**. At a rank-two monomial, odd RHS in the third-order equality forces half-integer e_u. Example r=2,c=1,d=1: the ε³=0 character is admitted since r≥2; the ε⁴ lift would require e=−1/2, impossible over Z. At r=1, c alone determines both higher coefficients.

## 3. Proof by binomial principal parts, including third-order cancellation

In the ambient Laurent ring set T=1+ε, so T is a line element. For each coordinate u, solve r+c ε+d ε²+e ε³=Σ_{j=0}³ n_j T^j, with
(n0,n1,n2,n3)=(r−c+d−e,c−2d+3e,d−3e,e).
The matrix is triangular with diagonal one over Z. Thus every such X is a virtual sum of line elements in the ambient ring. Its exterior series is the product over u of L_u(z)=∏_{j=0}³(1+z T^j)^{n_j}, z=ut; negative exponents are ordinary formal reciprocals, with integral coefficients. The full product is G-invariant. This exterior series obeys the required Newton power sums and is unique over the torsion-free rational extension, so no extra λ-coefficient divisibility condition is hidden.

Let w=z/(1+z). Expand each factor binomially modulo ε⁴. Equivalently use formal logarithms over Q, noting Σ_j n_j binom(j,k)=c,d,e for k=1,2,3. Then exactly
L_u(z)=(1+z)^r [1 + ε c w
+ ε²(d w+(binom(c,2)−d)w²)
+ ε³(e w+((c−2)d−3e)w²+(2e+(2−c)d+binom(c,3))w³)].

The cubic coefficient is the complete third-order cancellation identity; it includes interference of all three lower-order terms. At r=2 the w³ coefficient must vanish. At r=1 the ε² w² coefficient must vanish, then the ε³ w³ condition forces e=binom(c,3), which also kills ε³ w². At r=0, each first nonzero ε coefficient immediately yields a pole, so all tangents vanish. At r≥3 all w-powers are absorbed by (1+z)^r. Distinct monomials have distinct poles in the fraction field Q(M), and all other local factors have invertible constant term at a given pole in the local ring with nilpotents. Hence a pole cannot be removed by multiplying with factors at other monomials: if the product were regular, multiplication by the inverse of the other local factors would make this factor regular. This proves necessity and sufficiency locally and globally. Each admitted factor has degree ≤r_u, and the reduced product has degree exactly total r. This also establishes the numerator degree bound r+3m with denominator ∏_{u tangent support}(1+ut)^3, m=#tangent monomials. Consequently exact Newton recurrence through max(r,n)+3m (at least n+1) decides polynomial truncation; no reliance on a finite sample of primes.

Independent log-coordinate check: δ=log(1+ε), ψ_kδ=kδ, and the character coefficients in δ are g=c,h=d+c/2,i=e+d+c/6. In x=log(−ut), the three power-sum kernels have principal parts 1/x,−1/x²,2/x³. The ε³-admission obstruction in δ-coordinates is 2i−g h+g³/6=0 at r=2. Substitution yields exactly the displayed criterion. At r=1 the lower condition h=g²/2 makes the mixed x⁻² terms cancel as well. This supplies a separate symbolic consistency check, not an assertion that δ is integral.

## 4. Determinant, morphisms and tensor

For an admitted polynomial, its leading exterior coefficient is obtained by the highest-degree term in each local factor, equivalently z→∞ in the bracket: λ^r(X)=∏_u u^{r_u} T^{Σ_u c_u}, a unit. Thus a rank-n localization admits precisely r=n; the SU determinant-one quotient additionally requires product monomial=1 and Σ c_u=0 (over Z, coefficient of ε detects this integer). The universal ring of symmetric polynomials in n line elements gives a unique λ-morphism sending its first elementary character to any X admitted at rank n: send jth elementary character to λ^j(X), and use universal symmetric-polynomial Newton identities to check λ-operation preservation. Rank-zero padding is allowed only in the polynomial case. Conversely a λ-morphism must send the first character to such an admitted X. This concerns morphisms *from* that universal ring, not an exhaustive endomorphism classification for arbitrary non-reduced targets.

If two characters are admitted for ranks n,m respectively, their tensor/product is admitted for rank nm by universal elementary-symmetric polynomials of pairwise products. The theorem applies even to non-split characters: the identities are polynomial identities in elementary symmetric functions and hold in any λ-ring. The reverse implication fails. Example a rank-one 1+ε+ε² is not admitted; multiply by a pure rank-three character 3 to obtain 3+3ε+3ε², admitted (rank three permits any tangent). This is not a license to admit the invalid factor.

A rank-two local character can be admitted but not split into two monomial line elements over the same integral ambient ring. A line with monomial u0 has form u0 T^a, a∈Z, by the r=1 criterion. If u has r_u=2, splitting requires integer a,b satisfying a+b=c and ab=binom(c,2)−d; equivalently the discriminant c²−4(binom(c,2)−d) is a nonnegative square (parity follows). Third-order coefficient then agrees by the rank-two relation. Example c=0,d=−1,e=1 gives discriminant −4, a genuine admitted non-split character over Z[M][ε]/ε⁴, though not a claim about all extensions.

## 5. Executable validation and limitations

The engine uses the explicit local criterion. The separate Newton oracle constructs each power sum by literal binomial substitution of ε, then computes exterior coefficients via kλ^k=Σ_{j=1}^k(−1)^{j−1}λ^{k−j}ψ_j(X) using exact integer Laurent arithmetic. It checks divisibility, polynomial cutoff and determinant. A third, separate implementation independently replays the serialized inputs via virtual line multiplicities and direct binomial polynomial products in w, substituting w=1−(1+z)^−1 to check principal parts. The third implementation does not import the first or second. It independently multiplies tensor operands and verifies serialized products.

Scope of executable tests: 16,000 distinct inputs over M=Z, G trivial; 5,000 single-coordinate, 6,000 two-coordinate coupled, 3,000 GL/SU determinant, 2,000 tensor pairs. 20,000 character evaluations including both factors and product; 158,066 nonzero Newton terms; independent virtual-line replay 245,303 nonzero principal coefficients. No disagreement/errors. 7,104 passes, 8,304 refusals, 592 counterexamples (200 third-order half-integer obstruction cases and 392 product admissible with an inadmissible factor). 972 admitted cases had a nonsplit rank-two local discriminant. These counts are case counts, not counts of distinct mathematical discoveries: e.g. the 200 obstruction cases vary attempted third-order coefficient. The exact unique-input SHA is recorded in summary/verification.

Production callers should validate finite canonical Laurent inputs, nonnegative rank, legal kind, coefficient ring and G-orbit invariance before using this proof-gated criterion. Executable input builder canonicalizes sorted roots and zero-elided tangent coefficients; it is not an untrusted JSON parsing gate. Neither arbitrary scalar Adams lifts, higher nilpotence beyond ε⁴, nor general noncommuting/non-reduced geometry, torsion, or all-STEM conclusions have been proved. Standard λ-ring/virtual-character tools are established mathematics; this explicit ε⁴ criterion and validation are new to this project, worldwide priority unverified.
