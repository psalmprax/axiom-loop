# Scoped Constantterm/gln bridges: points, shtukas, period rings

Input: Challenge.lean SHA256 7192667d9446d5714487fb3907e57df3184e74b949f0810ab0477fc7f0b54e1d, public commit 2e2c0bfdd88e.
Baseline AXIOM-LOOP stage 91fe28bb09c20a22acb2413d4f656a30fd34bdf4. Existing `general_semilinear.py` is finite field linear algebra; `kisin_modules.py`, `prism_descent.py` cover an integral polynomial Kisin prism and finite free power covers. The new quadratic local-ring descent and rational/DP ring experiments complement, rather than replace, those models. No equivalence to the full Challenge namespaces is established. None of the three headline theorems is proven.

## Integral Lang-like descent

Let R=(Z/p^n)[x]/(x²+t x+u), with irreducible reduction mod p. Conjugation σ(x)=-t-x lifts residue Frobenius. The discriminant is a unit (irreducible quadratics over finite fields are separable). For Aσ(A)=I define F(v)=Aσ(v); then F²=I. Put c_i=e_i+F(e_i), d_i=x e_i+σ(x)F(e_i). Both are F-invariant, and

    σ(x)c_i - d_i = (σ(x)-x)e_i.

The right scalar is a unit; thus these 2r invariant columns span R^r over R. Reduce mod p; choose r independent columns via Gaussian elimination. The resulting G is invertible over the finite local ring by Nakayama/invertibility mod p, and Aσ(G)=G. This proves descent for every valid p,n,r in the family including p=2, with no division by 2. Necessity follows by substituting A=Gσ(G)^-1. If G,H are solutions, σ(H^-1 G)=H^-1 G; fixed scalars are base-ring elements because σ(x)-x is a unit. Tensor and reduction preserve the cocycle and gauge identities. The implementation and randomized generated solutions independently verify these facts over 640 cases, plus exhaustive rank-one p=2,n=3. This is quadratic unramified descent, not ShtukaTheory.LangTheoremOverIntegers (which quantifies over adic rings and ultrafilter-indexed lattices), not construction of an absolute shtuka.

## Points and zeros

For finite-field smooth E:y²=x³+ax+b, independently enumerate points over Fp and Fp² (including infinity). The characteristic polynomial of geometric Frobenius is U²-a_p U+p where a_p=p+1-#E(Fp), and the root-power sums follow s0=2,s1=a_p,s_n=a_p s_(n-1)-p s_(n-2). Check #E(Fp²)=p²+1-s2 against separately enumerated roots. This standard elliptic-curve identity supplies a bounded algebraic point-count / zero-polynomial relation, not the Challenge's analytic Riemann-zeta equality. Also encode affine P by line [1,x,x²,y], accept arbitrary nonzero generator scaling, recover coordinates by division, check the exact curve equations, and verify chord/tangent addition and Frobenius equivariance. Infinity is deliberately rejected by affine graph API; singular curves rejected. The Challenge uses much more general bundle pullbacks, heights, HardFlags, Hilbert spaces, and analytic spectral multiplicities, which these tests neither instantiate nor prove.

## Integral divided powers and toy period-ring identities

The free integral DP polynomial ring has basis e_i=X^i/i!, e_i e_j=binom(i+j,i)e_(i+j). For A in its augmentation ideal define γ_n(A)=A^n/n! in Q[X]. Integrality follows by grouping terms of A^n by multiplicities m_i: coefficient in e_D (D=Σ i m_i) is the product of a_i^m_i times D!/(∏ (i!)^m_i m_i!), counting partitions into indistinguishable blocks of sizes i. All identities follow in the injective rational-polynomial embedding; exact finite tests evaluate both coordinate systems independently. The augmentation ideal restriction is substantive: γ_n of arbitrary constants need not preserve integrality.

Toy rational Laurent-polynomial ring B=Q[t,t^-1,L] is **not** Fontaine's Bst. Define φ(t)=p t, φ(L)=p L, N=d/dL. Monomial differentiation proves Nφ=pφN. Since Q has characteristic zero, ker N=Q[t,t^-1] and integration in L is a preimage, proving surjectivity. Affine substitutions t→a t,L→L+b t (a≠0) yield automorphisms preserving the φ and N relations. These are exact algebraic analogues of selected periodRings Laws fields. The counterexample over Fp has N(L^p)=0 and L^(p-1) outside the image, so finite-characteristic reduction cannot replace the characteristic-zero exactness statement. Actual period rings, adic-completed PD universal properties, Galois action, and p-adic Hodge functors remain missing.

Run `python test_shtuka_models.py` or `shtuka.run_study({...})` (source-pinned adapter). Tests use only Python standard library. Proof arguments here are mathematical explanations, not Lean-kernel proofs.
