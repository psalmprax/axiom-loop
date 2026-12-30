# Square-zero extension of the rank-character morphism criterion

## Scope and main theorem

This is an exact extension of the earlier reduced Laurent-character morphism calculation, not a proof of absolute shtukas or a claim of new universal mathematics. Let D be a characteristic-zero integral domain, K its fraction field, M a finite-rank free abelian group, and G a finite subgroup of lattice automorphisms. Write B=D[M]^G and let the Adams operations on B fix D and send X^m to X^(km). In the executed cases D=Z or Z[1/2], M=Z, G trivial or inversion. The proof below works for any such lattice and fixed coefficient domain in the Adams-compatible-map sense.

Take the split square-zero target A_s=B⊕εB with ε²=0. For integer s≥1 let

    ψ_k(f+εg)=ψ_k^B(f)+k^s ε ψ_k^B(g).

For s=0 in this report use the distinct **annihilating** convention: ψ_1=id, ψ_k(εg)=0 for k>1. These are commuting ring endomorphisms; ψ_j ψ_k=ψ_jk. For D=Z or Z[1/2] the prime endomorphisms satisfy the Frobenius congruence modulo p: the target ε coefficient of ψ_p is divisible by p and (f+εg)^p≡f^p modulo p. Formal λ coefficients are integral over the stated D: the base product uses binomial coefficients in D, and the nilpotent correction below has integral k^(s−1) coefficients, or only its first term for annihilation. Over K the usual rational Newton/Adams identities define the special λ operations, so their identities descend when the operations preserve the torsion-free subring. More generally the theorem concerns Adams-commuting maps and the formal exterior polynomial, without assuming arbitrary D has integral λ operations on every element.

Source: the universal elementary symmetric ring S_n=Z[e_1,…,e_n] whose Adams operations raise the n formal roots to the k-th powers. GL_n means invert e_n; SU_n means impose e_n=1. These source relations are preserved by Adams operations. A unital map from S_n is determined by the image of its generators. If its image of e_1 is f+εg, commuting with all prime Adams operations is equivalent to commuting with all positive-index Adams operations by composition. The Newton identities imply in A_s⊗Q (and hence by torsion-freeness in A_s):

    Λ(t) = Σ_{j=0}^n φ(e_j)t^j
         = exp(Σ_{k≥1} (-1)^(k−1) ψ_k(f+εg)t^k/k),
    φ(e_0)=1, φ(e_j)=0 for j>n.

Conversely, if that formal series is a polynomial of degree ≤n with coefficients in A_s, those coefficients define the ring map and ensure all Adams compatibility. Indeed Newton recurrences recover every power sum as ψ_k(f+εg). For any p, the elementary symmetric polynomial in the p-th powered formal roots satisfies the same Newton recurrence with power sums p_{pi}. Applying target ψ_p to the Newton recurrence uses commuting ψ_pψ_i=ψ_pi, and torsion-freeness makes division by j unique. Thus the coefficient images intertwine ψ_p on every source generator. The e_n unit or determinant-one relation must additionally hold for GL_n/SU_n.

### Reduced character first

Write f=Σ r_u u with distinct Laurent monomials u=X^m in the ambient D[M]. Reducing Λ modulo ε yields F0=∏_u(1+ut)^{r_u} as a formal power series over K(M). If F0 is polynomial, its logarithmic derivative is

    F0'/F0 = Σ_u r_u u/(1+ut).

At each distinct root t=−1/u, the residue of this rational function is r_u. The logarithmic derivative of a polynomial in characteristic zero has at its roots positive integer multiplicities, so each nonzero r_u is a nonnegative ordinary integer. Thus f is a finite multiset of nonzero monomial roots, stable under G, with total r=Σr_u≤n. Zeros can pad the universal rank n source; they do not occur in f. Converse is immediate. This argument also covers nonintegral coefficients in the localized ring: a rational coefficient such as 1/2 cannot become a finite-rank multiplicity merely because the coefficient ring contains it.

## Exact uniform-weight square-zero lift criterion

Let g=Σ c_u u be any G-invariant finite Laurent polynomial with c_u∈D. Then for s≥1

    Λ(t)=F0(t) (1+ε Σ_u c_u H_s(ut)),
    H_s(z)=Σ_{k≥1}(-1)^(k−1) k^(s−1) z^k=N_s(z)/(1+z)^s.

Here N_1=z and the recurrence H_{s+1}=z H_s' gives

    N_{s+1}=z[(1+z)N_s'−s N_s].

N_s(−1)=−(s−1)! by induction, nonzero in the characteristic-zero fraction field. Hence H_s has **exact pole order s** at −1. The distinct monomial denominators 1+ut have different roots in K(M); one support term cannot cancel a pole of another. Therefore

> For s≥1, the rank-n Adams-character lift exists exactly when every monomial u with c_u≠0 occurs in the reduced multiset with multiplicity r_u≥s, all coefficients lie in D, and f,g are G-invariant. Assume r≤n as above.

Necessity follows from pole order; sufficiency from divisibility. For s=1, numerator degree is one, and F0 Σ c_u H_1(ut) has degree ≤r. For s≥2, recurrence gives deg N_s≤s−1 (the leading degree-s term cancels in the first derivative step and subsequent derivative preserves the bound), so the nilpotent correction has degree ≤r−1. Thus polynomial degree ≤n automatically once divisibility holds. The rational denominators divide F0 by exact multiplicity, leaving products of integral polynomials; the output coefficients lie in D. G-invariance follows by the invariant sum construction.

### Determinant conditions

GL_n requires r=n, since base e_n otherwise zero and cannot be a unit. If r=n its base value is the unit monomial ∏u^{r_u}, and a square-zero perturbation preserves invertibility. SU_n additionally requires product monomial=1. For s=1 the highest ε coefficient is the product monomial times Σ c_u, so SU also requires Σ c_u=0. For s≥2 the correction degree≤r−1, hence there is no further tangent determinant condition. In the annihilating convention s=0, the λ series is

    Λ(t)=F0(t)(1+ε g t).

If r<n, arbitrary g is admitted (subject to coefficient/invariance); if r=n, highest extra degree n+1 coefficient equals the nonzero product monomial times g, hence requires g=0. Full-rank GL/SU lifts are thus rigid along this ideal. With spare rank a nilpotent line εg is admissible, whose higher powers and higher Adams images both vanish.

### Splitting and explicit higher-weight examples

For s=1 and r_u≥1, distribute c_u as coefficients of ε among the r_u roots u(1+εa); each such root is a line element because its kth power and ψ_k agree. This gives a splitting in the ambient Laurent square-zero ring (an individual root need not be G-invariant, so do not claim splitting inside B^G itself). For s≥2 a rank-one character cannot carry nonzero ε coefficient, since its reduced multiplicity is at most one. Therefore an admitted finite-rank character with nonzero g at multiplicity≥s is **not a sum of line elements even in this ambient square-zero ring**. It may of course split after a different extension, not considered here.

Example s=2, B=Z, r_1=2, g=1. H_2(t)=t/(1+t)^2, so

    Λ(t)=(1+t)^2+εt=1+(2+ε)t+t².

This is an SU(2) Adams-compatible morphism with determinant1, but not a sum of two line elements in A_2. The reduced monomial-only classification cannot be applied to nonreduced targets without the lift criterion. Another example s=3 with root u repeated twice and nonzero g at u fails: pole order3 remains despite two copies, hence exterior coefficients above degree2 are nonzero. Weight-2 with root u repeated twice admits g=u/2 in D=Z[1/2], but D=Z refuses the coefficient itself.

## Composition and tensor compatibility

Adams-compatible ring maps are closed under composition. For explicit square-zero Laurent coordinate maps between A_s and A_t in one variable (same fixed coefficient ring), write

    x↦y^m(1+aη),   ε↦η h(y),  η²=0,

where a∈D. Reduction of a Laurent unit line element is a monomial of coefficient1. By the rank-one criterion (or ψ_p of the line element), nonzero a is allowed only for t=1. On the square-zero generator, source/target Adams compatibility requires

    scale_t(p) h(y^p)=scale_s(p) h(y),

where scale_s(p)=p^s for s≥1, or zero in annihilating convention. If s=t≥1, finite support and exponent dilation imply h constant: a nonzero finite support invariant under multiplication by p has only exponent zero. If both annihilating, arbitrary Laurent h works. If weights differ, h=0: when both nonzero, the same finite-support argument forces a constant, then p^s≠p^t kills it only if zero in a torsion-free domain; if one side annihilates, injectivity of dilation forces zero. These conditions are also sufficient. They classify this explicit Laurent-coordinate map class, not arbitrary morphisms among invariant quotients.

For a second map y↦z^n(1+bθ), η↦θ k(z), the composite acts as

    x ↦ z^(mn)(1+θ[m b + a k(z)]),
    ε ↦ θ h(z^n)k(z).

Under the admitted weight cases the bracket is constant when relevant. Multivariable monomial substitution uses the corresponding exponent matrices and tangent sum. Composition tests compare direct and sequential action on actual Laurent polynomials including negative exponents and square-zero terms, not just map labels.

For two admitted characters f+εg and f'+εg' with reduced multisets of ranks r and r', the tensor product character is

    ff'+ε(g f'+f g').

Multiplicities of each product monomial w are Σ_(uv=w) r_u r'_v. If the weight is s≥1 and the tangent coefficient at w is nonzero, some nonzero g_u f'_v or f_u g'_v term contributes, and that contribution already supplies multiplicity ≥s. (Other terms/cancellations can only reduce the support of the tangent.) Hence the product again satisfies the pole criterion for rank bound nn'. For annihilating ideals, a nonzero product tangent requires at least one original nonzero tangent with spare rank, so rr'<nn'. GL and SU determinant conditions follow from the product multiset; in weight1 the tangent sum of the product is r'Σg+rΣg', preserving determinant-one. Direct sum similarly adds multiplicities/tangents. This is a closure theorem; the converse is false: with weight2, candidate u+εu of rank1 is refused, while 2v of rank2 is valid, yet their product 2uv+2εuv of rank2 is admitted. Tensoring can conceal a lift obstruction; one must certify factors before treating a product as tensor product of actual source morphisms.

## Limits: variable prime actions and torsion

There is **no universal finite-prime cutoff across arbitrary square-zero Adams actions**. Pick any finite prime test set P and omitted prime q. Define ψ_p(ε)=pε for p∈P and all other ordinary primes except q, but ψ_q(ε)=q²ε; extend the scalars α_k completely multiplicatively with α_1=1. All Adams maps commute, and prime Frobenius congruence holds since p divides α_p. The square-zero λ correction has integral coefficients α_k/k because k divides α_k. Thus this can also be regarded as a torsion-free special λ extension by the rational construction and integrality. The rank1 candidate 1+ε satisfies ψ_p(1+ε)=(1+ε)^p for every tested p, yet fails at q by (q²−q)ε. It cannot be admitted based solely on a uniform finite cutoff such as the reduced-ring bound. This does not refute the earlier finite-prime theorem in its reduced domain or assert that no finite test exists for a fixed uniform-weight family.

Torsion requires separate hypotheses. In F_l[ε]/ε² with l prime, Adams scaling p^l ε equals p ε modulo l for every p by Fermat's theorem (including p=l), so the rank1 candidate 1+ε passes every prime Adams relation. It has no lift to a rank1 map into the fixed integral target A_l over Z: every integer lift of its tangent is c≡1 modulo l, hence c≠0, and the integral ε coefficient of λ²(1+cε) is c(1−2^(l−1))≠0. This is an explicit Adams-compatible lifting obstruction. It is not a classification of special λ operations in torsion rings: Newton division by integers is no longer unique, and Adams compatibility alone does not generally determine a λ structure. Integral lifting requires the extra pole/admission test, not only modular consistency.

## Exact evidence and scope

IDs160–319 only, 160 distinct deterministic cases: 60 rank-polynomial,40 determinant,20 annihilation,10 composition,10 tensor,10 finite-prime-cutoff,10 torsion-lifting. `engine.py` implements the support criterion and independent finite-series coefficient convolution/denominator bound, then independent Newton reconstruction of power sums and elementary generator Adams checks. `verify_cases.py` independently constructs N_s from the derivative recurrence, multiplies rational numerators/common denominators and performs exact Laurent polynomial long division (monomial-unit leading denominator); verifies all cases without using the support classifier. Formal series bound: with d=s·|supp g|, numerator degree≤r+d≤n+d when r≤n, so vanishing of coefficients n+1 through n+d forces all further by denominator recurrence; the implementation also checks n+1 and r+1. Annihilation is polynomial directly. Rank/determinant refusals retain a first nonzero coefficient or failed coefficient/invariance/determinant witness. Tests use exact Python Fraction coefficients, no numerical approximations or fitting.

77 admitted checks,61 refused,22 explicit counterexamples (10 finite-prime,10 torsion-lift,2 tensor converse), no failed tests. 36 higher-weight non-split finite-rank characters,1,228 finite Adams generator checks,60 composition polynomial comparisons. Independent third verifier checked150 rational long divisions (including factor/product tensor repeats),329 serialized λ coefficients, and260 composition generator checks. Evidence is not proof of unrestricted nonreduced rings: higher nilpotent order, nonsplit extensions, torsion general λ structures, nontrivial coefficient-ring Adams, arbitrary affine schemes/shtuka descent, and triangular-to-nontriangular classification beyond these exact square-zero targets remain open.

Input-validation caveat: these executable routines are exact research harnesses for the declared deterministic schema (rank n≥1, nonnegative integer weight or annihilating convention, integral Laurent exponents, coefficients in the named Z/Z[1/2] rings, supported polynomial/GL/SU kind, explicit inversion flag). They are not a production hostile-input parser, do not claim a general automorphism-group recognizer, and do not accept arbitrary coefficient-ring declarations as certificates. A production admission gate must validate schema, coefficient-ring membership, actual Adams endomorphisms/congruence where λ-structure is claimed, and supported lattice invariance before invoking these criteria. Unrecognized nilpotent structure or nontrivial coefficient Adams must be refused unless separately certified.
