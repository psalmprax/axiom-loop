# Relative Frobenius lifts over split square-zero modules: exact nonunit obstruction

This is a scoped ring-theoretic extension of the earlier R5/R7 toric and R8 square-zero experiments, not a classification of all lambda-rings, all nontriangular lifts, or absolute shtukas. No global mathematical novelty or priority claim.

## Theorem (semilinear square-zero relative extension)

Let A be a Z-torsionfree commutative ring with commuting unital ring endomorphisms psi_p over every prime p satisfying psi_p(a)=a^p modulo pA. Let M be a Z-torsionfree A-module. Assume a chosen d in A is a line parameter, psi_p(d)=d^p, and multiplication by d is injective on M and on M/qM for odd primes q. Example: any mod-p injectively toric base with nonzero coefficient-one monomial d and finite free M. This includes A=Z[t] and Z[t,t^-1]; d need NOT be a unit.

Let B_p:M→M additive psi_p-semilinear maps, commuting pairwise, B_p(M) subset pM. Write B_2=2 sigma_2, well-defined uniquely by torsionfreeness, with sigma_2 psi_2-semilinear. Do NOT assume sigma_2 injective. These data define commuting Frobenius lifts on split square-zero ring R=A⊕M, by psi_p(a+v)=psi_p(a)+B_p(v), multiplication (a,v)(b,w)=(ab,aw+bv), M²=0.

Fix m in M and on R[y] choose Phi_2|_R=psi_2 and Phi_2(y)=y²−2(d+m). Prescribe reduced odd prime maps on A[y] to be Dickson polynomials D_q(y,d); equivalently seek Phi_q(y)=D_q(y,d)+G_q(y), G_q in M[y], Phi_q|_R=psi_q. Dickson convention D_0=2,D_1=y,D_n=yD_(n-1)−dD_(n-2), identity D_n(z+d/z,d)=z^n+(d/z)^n.

Then full commuting Frobenius-lift family with these reductions exists iff:
1. sigma_2(m)=d m (equivalently B_2(m)=2d m).
2. For every odd prime q,
   (B_q−q d^(q−1) Id)m belongs to 2 d^q M.
If it exists it is unique, with
   Phi_q(y)=D_q(y,d)+m ∂_d D_q(y,d)+c_q D_q(y,d),
   2 d^q c_q=B_q(m)−q d^(q−1)m.
The formal derivative is in the Dickson parameter before specialization to d.
If only the q3 lift is under consideration, condition 1 is necessary already, and together with condition 2 for q3 is sufficient. For a lone odd q≠3 the theorem asserts sufficiency and uniqueness under condition1, not that condition1 is necessary for that isolated q.

### Step A. Exact commuting equation
Put f=y²−2d, P=D_q(y,d), D_q'(x,d) partial derivative in x. Universal Dickson identity D_q(f,d²)=P²−2d^q follows by substitution y=z+d/z (injective into Laurent polynomial ring over universal coefficient ring).
Square-zero multiplication and semilinearity give
   Phi_2(P+G)=D_q(f,d²)−2m D_q'(f,d²)+B_2(G)(f)
   Phi_q(f−2m)=P²+2PG−2d^q−2B_q(m).
Hence commute iff
   sigma_2(G)(f)−P G=m D_q'(f,d²)−B_q(m).       (E)
RHS degree≤2q−2.

### Step B. Degree bound without sigma_2 injective
Suppose deg G=n>q. P monic; PG degree n+q>2q−2. Cancellation in (E) requires 2 deg(sigma_2 G)=n+q, so deg(sigma_2 G)=(n+q)/2>q. Apply coefficientwise sigma_2 to equation (E); semilinearity sends f to y²−2d², P to D_q(y,d²), RHS still degree≤2q−2. Inductively all degrees n_i of sigma_2^i G would be q+(n−q)/2^i integers>q. Impossible because nonzero integer n−q cannot be divisible by all powers of 2. Thus deg G≤q even if leading coefficients are killed by sigma_2. This removes an earlier unnecessary injectivity assumption.

### Step C. Necessity of eigencondition from q=3
For q=3, P=y³−3dy and degree bound gives G=c3 y³+c2 y²+c1 y+c0. Compare coefficients in (E):
- y^6: sigma_2(c3)=c3.
- y^5: c2=0.
- y^4: c1=−3d c3−3m.
- y^3: c0=0.
- y²: LHS=−3 sigma_2(m)−9dm, RHS=−12dm.
Torsionfreeness implies sigma_2(m)=d m. A full prime family always includes3.

### Step D. Unique correction given eigencondition
Differentiate universal identity D_q(y²−2d,d²)=D_q(y,d)^2−2d^q in parameter d:
   d ∂_d D_q(f,d²)−P ∂_d D_q(y,d)
      =D_q'(f,d²)−q d^(q−1).
Thus G0=m∂_d D_q satisfies (E) except constant residual q d^(q−1)m−B_q(m). Let H=G−G0; it satisfies L(H)=that constant, with L(H)=sigma_2(H)(f)−P H, deg H≤q.
If deg H<q and H≠0, monic P gives highest degree q+deg H>2 deg H, so cannot equal constant. If deg H=q with leading c, comparison y^(2q) gives sigma_2(c)=c. Then L(cP)=−2d^q c by Dickson identity. Subtract cP; remaining term degree<q satisfies a constant residual, hence zero. Therefore H=cP and 2d^q c=B_q(m)−q d^(q−1)m. Uniqueness by regularity of d and Z-torsionfreeness.

Conversely if divisibility equation holds with c in M, use compatibility:
   sigma_2(B_q m)=d^q B_q m
by B_2 B_q=B_q B_2 and eigencondition. Likewise sigma_2(q d^(q−1)m)=d^q(q d^(q−1)m). Apply sigma_2 to divisibility equation (psi_2 d=d²); infer 2d^(2q)(sigma_2 c−c)=0, hence sigma_2 c=c. Formula therefore satisfies (E) exactly.

### Step E. Frobenius and all-prime commutation
For odd q, reduce divisibility equation modulo q; RHS zero because B_q(M) subset qM. d multiplication regular mod q on M and 2 invertible mod q imply c in qM. D_q(y,d)=y^q modulo q as universal polynomial identity (substitute y=z+d/z in characteristic q and use injectivity); hence ∂_d D_q divisible by q. Thus G_q in qM and Phi_q is genuine Frobenius lift, not merely commuting rational map. Phi_2 obviously Frobenius mod2. The same centralizer uniqueness proof applies to reduced D_n for arbitrary integer n>=2 with prescribed semilinear B_n and psi_n on A, not just primes. For odd primes p,q satisfying conditions, the two compositions Phi_p Phi_q and Phi_q Phi_p both commute with Phi_2, have same coefficients on R by base commutation, and share reduced D_(pq)(y,d) by Dickson composition identity. Uniqueness implies equality. Therefore all prime lifts commute; in torsionfree ring Wilkerson's established Adams-operation criterion supplies lambda-ring structure. The theorem concerns fixed split extension, fixed Phi_2, and prescribed Dickson reductions; non-split, higher nilpotent powers, torsion, d zero divisors, or arbitrary unknown reduced lifts are not covered.

## Exact constructive nonunit obstruction and finite family criterion
Examples use A=Z[t] or Laurent ring, M=A², d=t^D, m=t^s v, v integer vector, B_p=p t^(r(p−1)) C_p psi_p on module coordinates, C_2 a chosen matrix and C_p=A0^((p−1)/2) for odd primes. C_2 and A0 commute. Eigencondition here requires C_2 v=v and D=r+s. Then
   c_q=(q/2) t^(−r)(A0^((q−1)/2)v−v).
In Laurent base, membership for all odd primes equivalent A0 v=v mod2 (q3 already forces it; all powers then preserve v mod2). In polynomial base r>=0, if r>0 membership further requires A0 v=v exactly (q3 forces; all powers preserve). Thus for this concrete family q3 membership plus eigencondition decides ALL primes by matrix algebra, no finite-test extrapolation. Coupled non-diagonal A0 allowed; C2 singular projection allowed. In polynomial base d can be nonunit: e.g. r=1,s=0,D=1, v=(1,0), C2=I, A0=3I. q3 coefficient c_3=3 t^(-1) v passes integer parity, fails polynomial ideal condition. Laurent base admits full family; polynomial base does not. This strict distinction is absent in R8 with d=1. For Laurent, same example G3=(3/t v)y³−12v y. There is no alternative polynomial lift because of uniqueness.

## Independent exact evidence, 160 distinct deterministic input cases
IDs0..159, each input explicitly records base, exponents, m vector, C2 and odd matrix generator; deterministic distinct input JSON. 61 pass exact full-family criterion;89 mathematical obstruction counterexamples to a naive parity-only/degree-unbounded extension;10 refused because B maps fail base commutativity, exact matrix-commutator witness; no failed tests. For 125 cases satisfying eigencondition,3 odd primes each:
- 375 direct literal compositions on actual split square-zero polynomials, with integer/rational coefficients preserving exponents.
- Independent sparse fractional linear system solves unknown correction polynomial coefficients using literal composition residual columns, not derivative formula. It matches unique closed formula, independent total rank3384. Broad homogeneous exponent basis (all compatible y degrees through q) tested; theorem establishes global uniqueness beyond finite basis.
- 375 pairwise odd composition comparisons, including rational Laurent diagnostic candidates that fail integral admission.
- 86 instances pass integer parity yet fail polynomial ideal membership (negative exponent);80 fail integrality.
- 25 eigen-mismatch cases q3 linear system inconsistent, with coefficient necessity theorem guaranteeing global refusal.
- Singular sigma2 projection cases include3 valid all-prime family passes (and exact obstruction cases).
- Additional 250 high-degree perturbation negatives including singular sigma2 killed directions, and122 admitted held-out prime11/13 literal checks against2 and3.

Independent solver basis is not chosen by inserting formula coefficients; it builds literal commutation columns for every candidate term within broad homogeneous support and solves exact rational equations. It cannot alone certify impossibility over all exponent supports; analytic uniqueness/eigen theorem supplies that. Exact physical experiments or quantum compiler benefits not claimed.

## Prior art / scoped novelty
Commuting Frobenius lifts as lambda-geometry are established: James Borger, Lambda-rings and the field with one element, https://arxiv.org/abs/0906.3146. Clauwens's one-variable reduced classification (power/Chebyshev) is classical: https://doi.org/10.1016/0022-4049(94)90061-2. Dual numbers and deformation theory of filtered lambda-rings have substantial prior art: Donald Yau, Moduli space of filtered lambda-ring structures over a filtered ring, https://arxiv.org/abs/math/0209031; Michael Robinson, The cohomology of lambda-rings and Psi-rings, https://arxiv.org/abs/1101.2976. The explicit semilinear module formula, nonunit ideal obstruction, q3 necessity and degree argument without injective sigma2 are the stronger scoped derivations here; not a claim that no earlier work has these consequences. These sources were identified by primary abstract/publisher review, not exhaustive novelty search or independent journal referee.
