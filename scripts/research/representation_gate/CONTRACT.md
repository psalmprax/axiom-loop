# R8 exact representation contract

## Goal and scope

This is an executable proof contract for **finite-dimensional explicit linear and bilinear maps over Q and prime fields F_p**. The contract is not a new field theory, arbitrary numerical tensor discovery, or proof of quantum advantage. Exact semantics, coordinate conventions and information loss are separate claims. Numerical tolerances are deliberately absent.

Classical background: multilinear rank and Tucker factorization (Tucker, *Some mathematical notes on three-mode factor analysis*, 1966, https://doi.org/10.1007/BF02289464; Kolda & Bader, *Tensor Decompositions and Applications*, 2009, https://doi.org/10.1137/07070111X). Kronecker matrix identity and rank product are standard linear algebra. The contribution here is a proof-producing representation/verification interface that distinguishes invertible coordinate changes from quotient factorizations, storage permutation and changed-characteristic specialization, with explicit semantic and rank witnesses. No mathematical priority claim.

## 1. Canonical data

An object has keys field, kind, shape, order, data. Field is exactly {"kind":"Q"} or {"kind":"Fp","p":p} for prime 2≤p≤2^31−1; the checker validates primality by trial division. Q coefficients are reduced canonical Fraction strings, F_p coefficients integers 0≤a<p; no implicit floating point or coercion. Checker shape axes are bounded 0..128 and dense coefficient count ≤32768, so unsupported large instances fail closed. Empty/zero dimensions allowed.

A linear map has shape (o,m), interpreted L:F^m→F^o. A bilinear map has shape (o,m,n), T:F^m×F^n→F^o, evaluation
 T(x,y)_k = Σ_i Σ_j T[k,i,j] x_i y_j.
Axes are fixed semantically [output,left,right]. order is a permutation of axis indices giving slow-to-fast storage order. For shape s and index i, serialized position is computed by recurrence pos=pos*s[axis]+i[axis] through order. Tensor layout does not change domain/codomain meaning; reindex mode merely permutes storage, preserving every coefficient. Row vec of A with shape m×n is index i*n+j, column vec is j*m+i.

No claim based solely on a digest: a caller supplies the intended source and request out of band. The certificate binds them by SHA-256 of canonical JSON. This prevents accidental substitution against a known request, not authentication or protection against a maliciously replaced caller input.

## 2. Rank proof contract

For each flattening axis i, form M_i with rows indexed by axis i and columns the remaining axes in increasing semantic order, row-major within those axes. For L, these are L and L^T. For T, they are the three mode unfoldings. A rank-r witness supplies r row and column indices R,C, inverse W^{-1} of W=M[R,C], and checks
 W W^{-1}=W^{-1} W=I_r,
 M=M[:,C] W^{-1} M[R,:].
The first certifies rank≥r; second certifies rank≤r. Rank 0 uses empty minor/inverse and confirms M=0. The independent checker uses literal exact matrix products, never producer RREF.

## 3. Isomorphic basis changes

Let V, U (and W in bilinear case) be square invertible matrices of output/left/right basis columns in original coordinates. The new map is
 L'=V^{-1} L U,
 T'[k,a,b]=Σ_{z,i,j}(V^{-1})[k,z] T[z,i,j] U[i,a] W[j,b].
The producer contracts consecutive modes. Checker instead proves coefficientwise
 V L'=L U,
 Σ_k V[z,k] T'[k,a,b] = Σ_{i,j} T[z,i,j] U[i,a] W[j,b]
for every old output index and new input index. Inverses on both sides for every matrix are explicit. Thus this is a full coordinate isomorphism: inputs and outputs recover uniquely, and mode ranks unchanged. Checker rejects singular bases even if a particular map's rank or values happen to remain unchanged.

## 4. Exact quotient factorization and simultaneous minimality

For a linear map L, take a surjective input map P:F^m→F^r, with right section S (P S=I), and injective output embedding J:F^s→F^o, with left retraction H (H J=I). There is a compressed L_c with
 L=J L_c P
iff ker P⊆ker L and im L⊆im J. Necessity follows directly; sufficiency, set L_c=H L S, then LSP=L and JHL=L. Uniqueness follows by applying H and S. This preserves map semantics, not all original x. If r<m, different x with same P x are intentionally identified; only the observable L(x) is guaranteed invariant.

For bilinear T, take P and Q input quotients (sections S,R), and J output embedding. Exact factorization
 T(x,y)=J T_c(Px,Qy)
exists iff T(ker P,y)=0 for all y, T(x,ker Q)=0 for all x, and span im(T)⊆im J. Then T_c(u,v)=H T(Su,Rv) is unique. For any x,y, x−S P x∈ker P and y−R Q y∈ker Q. Applying both annihilations and JH=I on image gives exact equality. By bilinearity, coefficient reconstruction is necessary and sufficient. This avoids mistakes from only checking random inputs.

Simultaneous minimal dimensions: let r_o,r_l,r_r be exact mode-flattening ranks of T. In any factorization, r_o≤dim compressed output, r_l≤dim compressed left input, r_r≤dim compressed right. This follows by viewing each mode flattening as a product with the corresponding J, P^T or Q^T. Conversely choose J independent columns of output unfolding; its image equals span im(T). Choose rows of P to be a basis for row space of the left-mode linearization x↦(T(x,e_j)) (transpose of the axis-left unfolding), and Q analogously. These exactly annihilate the left/right kernels, so the unique construction achieves shape (r_o,r_l,r_r) simultaneously. Same proof gives (rank L,rank L) for linear maps. The proof is classical multilinear rank (not a universal compression algorithm for arbitrary tensors or numerical approximation). Here it supplies a minimal exact representation *within independent linear quotient/embedding charts*. Nonlinear or alternative encodings are outside scope.

Producer supplies chart and section/retraction witnesses. Checker reconstructs every original coefficient directly and checks P S=I, Q R=I, HJ=I; rank witnesses certify minimality if requested. Request can optionally specify chart maps (including nonminimal, if minimal=false). A valid exact quotient may decrease dimensions and must not be described as fully information preserving. Checker records a separate per-axis full-coordinate flag based on full original dimension. It validates rank of each unfolding for both source and target.

## 5. Vectorized matrix action

For input X∈F^{m×n}, A∈F^{r×m}, B∈F^{s×n}, action Y=A X B^T. Given selected source/target vec orders, define the certified linear operator
 K[flat_target(i,j),flat_source(u,v)] = A[i,u] B[j,v].
Then vec_target(Y)=K vec_source(X). For both row-major, K=A⊗B; both column-major, K=B⊗A. Mixed orders insert permutation matrices. Checker validates every entry of K against explicit semantic indices, then the actual vectorized action, not merely a matrix rank.
 
The rank product rank K=rank A·rank B follows by choosing invertible row and column operations reducing A and B to diagonal rectangular blocks of identities and zeros; the induced Kronecker basis transformations are invertible, and canonical K has rank product. Producer supplies independent rank witnesses for A,B,K and an inverse of K if it is square full-rank. Checker verifies all. State recovery iff rank K=mn (injective), all target states covered iff rank K=rs (surjective), coordinate inverse iff both. Even correct matrix action may destroy information; rank preservation of one selected X is not an injectivity certificate. Zero-size cases have natural empty identities.

## 6. Changed characteristic

There is no field isomorphism Q→F_p. A rational coefficient whose reduced denominator is coprime to p belongs to the localization Z_(p), and reduction a/b↦(a mod p)(b mod p)^(-1) is a ring homomorphism on this subring. Explicit specialize mode checks each denominator and coefficient, recomputes rank witnesses in each field. It forbids denominator divisible by p and never claims coordinate recovery. Ranks of a specialization cannot exceed rational ranks because vanishing minors remain zero under this ring homomorphism. Rank may decrease: diag(1,2) has rank2 over Q and rank1 over F_2. An identity involving inverses only specializes when every required coefficient and inverse also lies in Z_(p); invertibility cannot be inferred merely from rational rank.

## 7. Verification architecture / adversarial controls

producer.py: exact Fraction/modular arithmetic, Gaussian pivot extraction and chart construction. checker.py: **no producer import**, no numerical solver or RREF; independent mixed-radix serialization parser, scalar dot sums and exact witness products. It computes the expected binding, checks field and shape, mode request constraints, all rank proofs, and every coefficient. This separation detects wrong transformations even when original/target rank traces, determinants or norms happen to agree.

Planned negative controls: noncanonical coefficients, composite modulus, swapped fields, rational denominator p, wrong layout/transposition even with regenerated valid rank proofs, changed tensor coefficient with same mode ranks, singular bases/false inverses, singular quotient chart not preserving map kernels, altered sections and minor inverses, false minimality, larger or changed source/request under stale binding, and incorrect Kronecker permutation. Rejected certificates report a specific reason. This is a finite coefficient checker, not a cryptographic signature, and cannot guarantee numerical hardware or physical fidelity.
