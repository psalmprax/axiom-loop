# ConstantTerm bridge: section, p-curvature, and covers

This study targets exactly three declarations in the supplied, pinned
ConstantTerm/gln Challenge.lean (commit 2e2c0bfdd88e, SHA-256
7192667d9446d5714487fb3907e57df3184e74b949f0810ab0477fc7f0b54e1d).
All three source declarations end in `sorry`. None is claimed discharged.
The receipt records exact declaration lines/hash and 73 named source
references, with their full-general proof status explicitly false.

## Exact constructive curve-existence subclaim

The section theorem includes existence, over every number field, of a smooth
proper geometrically connected curve of genus at least two. An explicit
example is the smooth projective normalization of
(y^2=x^5-x+1). With (f=x^5-x+1), we have (5f-xf'=5-4x).
A common root would be (5/4), but (4^4 f'(5/4)=2869\ne0) in
every characteristic-zero field. Thus the quintic has five simple roots.
Since its degree is odd, it is not a square over the algebraic closure, and
the connected double cover has six simple branch points including infinity.
Riemann–Hurwitz gives (2g-2=2(-2)+6=2), hence (g=2).

The independent Lean4.19 file `CoversScoped.lean` checks the explicit
integer polynomial coefficient Bézout identity
(A f+B f'=2869), where
(A=3125+2500x+2000x^2+1600x^3)
and (B=256-625x-500x^2-400x^3-320x^4).
The coefficient and nonzero certificates are axiom-free. The curve
construction and genus formula remain mathematical reasoning, not a Lean
proof of the source theorem. Additional Kummer exponent and dual-number
arithmetic identities use standard Lean logical axioms only.

## Finite section and tower models

For (G=C_n\rtimes_a C_m), a section is determined by ((k,1))
with (k(1+a+\cdots+a^{m-1})=0\pmod n). Geometric kernel
conjugation changes (k) by ((1-a)t). The study independently obtains
sections from powers and verifies the full finite homomorphism condition,
then compares the cyclic norm criterion and direct conjugation orbits.

329 actions, 2,361 sections, 565 conjugacy classes, and 33,783 kernel
conjugation comparisons were executed. Central cyclic extensions include
98 split and 73 nonsplit cases; 87 Heisenberg generator lift pairs prove
the noncommuting obstruction in those finite examples. On twelve finite
tower maps, 68 section lift queries included 14 genuine no-lift cases.
Finite surface relator assignments were independently enumerated and
counted by group convolution (46,416 actual assignments).

These are finite algebraic analogues only. They neither identify rational
points with étale fundamental-group sections of number-field curves nor
prove any general anabelian reciprocity, geometricity or tower statement.

## Exact p-curvature

The literal source higher matrix recursion is
(H_0=I, H_{m+1}=qH_m'-m q'H_m+H_m A).
For (y'=A/q,y), (H_m/q^m) represents the m-th formal derivative.
For the connection (\nabla=D-A/q), characteristic-p Leibniz gives
(\psi(D)=\nabla^p-\nabla_{D^{[p]}}). When (D=d/dx), (D^p=0)
on (\mathbb F_p(x)), and a generic invertible horizontal fundamental
matrix in a differential extension gives (\psi(D)=-H_p/q^p).

Three independent computation routes are used: source polynomial right
recurrence, direct rational-function quotient-rule iteration on each
basis column, and truncated Taylor ring (\mathbb F_p[t]/t^p) at
non-poles. Tests cover 288 labelled connections (285 distinct systems),
801 jet checks, 58 scaled derivations, 38 rational gauge changes and
58 common-denominator model rescalings. Explicit Laurent Kummer families
have 301 good-prime polynomial witnesses; 35 bad denominator reductions
are refused. Rank-two gauge-trivial systems and scalar Wronskian examples
provide eight witnesses each. Dual-number examples independently verify
23,318 tangent-space matrices and characteristic-dependent finite
(\mu_r) tangent behaviour.

Finite-field curvature computations, explicit algebraic solutions and
basis covariance do **not** prove Grothendieck–Katz, generic differential
Galois minimality or characteristic-zero algebraicity for all solutions.

## Finite cover Frobenius spectra

For odd (n=3,5,7) and primes (p\equiv1\pmod n), the actual cover
(t^n+t^{-n}=x) on the complement of the two branch points is finite
étale of degree (2n); its deck transformations are the dihedral rotations
and reflections. For split (y=t^n) (roots of (y^2-xy+1)), Frobenius
rotates by (y^{(p-1)/n}) up to inversion. Otherwise Frobenius belongs
to the reflection class, unique for odd (n). Independently compute
(gcd(t^{2n}-xt^n+1,t^{p^j}-t)) to count all fixed geometric roots
and confirm the predicted cycle length.

401 étale fibres and 3,494 Frobenius fixed-root gcd checks, 26 branch
fibres refused, 401 deliberately wrong Frobenius cycle controls refused.
Explicit monomial rank-two dihedral representations are absolutely
irreducible when their two rotation eigenvalues differ and reflection
swaps the eigenspaces. 2,228 group multiplication checks, 21 irreducibility
witnesses, 673 local characteristic polynomials, and 2,019 finite
direct-sum/tensor/dual spectral checks passed.

This implements finite geometric cover monodromy and exact local
representation spectra, not the global automorphic cusp-eigenform
correspondence or all sums theorem.

## Replay

From repository root, with the supplied source file and pinned stage checkout:

```sh
python research/constantterm_bridge/covers.py /path/Challenge.lean /path/stage /path/output
lean research/constantterm_bridge/CoversScoped.lean
```

All finite partition domains are declared and disjoint. Execution counts
are actual bounded labels or verified arithmetic cases; no analytical
count is represented as actual agents or unrestricted theorem coverage.
