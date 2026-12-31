# Exact bounded analytic and spectral diagnostics for constantterm/gln

Source: the supplied Challenge.lean SHA-256
7192667d9446d5714487fb3907e57df3184e74b949f0810ab0477fc7f0b54e1d.
Seven specific Results declarations are identified by their exact declaration
SHA and line spans. Each contains a `sorry`. **None of the seven full
general statements is proved.** The executable work checks scoped local,
finite-field, and known-form cases independently; a finite test is not a
proof of a universal automorphic or analytic statement.

## Exact Hermite/Sturm Ramanujan certificate

For a monic trace polynomial P(t) of degree d, take its monic square-free
part and companion C. The Hermite trace form

    H_ij = Tr(C^(i+j)),
    W_ij = Tr((B I - C^2) C^(i+j))

has exact rational entries. In characteristic zero, the square-free
coordinate algebra is a product of its root fields. Its real trace form is
positive definite iff every root is real (a conjugate non-real pair gives
an indefinite real summand). For real roots t_j the evaluation Vandermonde
is invertible, and W is congruent to diag(B-t_j^2). Thus H positive definite
(all leading principal minors positive) and W positive semidefinite (all
principal minors nonnegative) give an exact closed-interval root bound,
including repeated-root and boundary cases after square-free reduction.
Independently count real roots of P and roots of the square companion
characteristic polynomial in [0,B] using exact Sturm methods.

For actual level-one holomorphic cusp-form Hecke trace polynomials, choose
B=4 p^(k-1). The companion Frobenius eigenvalues paired by determinant
p^(k-1) then have modulus p^((k-1)/2). Check the full Frobenius polynomial
t^d P(t + p^(k-1)/t) against the pinned realization matrix. This is a new
bounded higher-rank certificate over the existing arithmetic implementation;
it does not establish general Ramanujan for cuspidal unitary automorphic
representations of every rank over every number field.

## Local factors, zeta and formal orders

Two independent Delta q-expansions use the eta product and its exact
logarithmic-differential recurrence. For elliptic curves count points by a
square histogram and independently via Euler's criterion, including small
extension fields, and check the Frobenius trace recurrence. The finite-field
genus-one zeta numerator 1-aT+pT² has a certified critical radius when
a²<=4p; reciprocal functional equation alone is insufficient (the
counterexample 1-(p+1)T+pT² has off-radius roots). This is not number-field RH.

For two rank-two polynomials (trace a,b; determinant d,e), the local tensor
inverse factor is

    1-ab T+(e a²+d b²-2de)T²-de ab T³+d²e²T⁴.

Verify by actual Kronecker companion matrix and independent Newton power
sums. Also verify inverse/dual, source central-exponent translations
L(s+x) (Euler roots multiplied by p^-x), direct-sum distributivity and
symmetric/exterior powers using the pinned local transfer. Formal rational
function zero/pole orders add under products and cancel exactly. No claim
about arbitrary ramified epsilon factors or global analytic continuation.

At real integer sigma>=2, the omitted normalized local Euler logs (rank
bound r, local root magnitudes <=1) are majorized exactly by

    r P^(1-sigma) / [(sigma-1)(1-(P+1)^(-sigma))].

This follows by bounding the omitted prime-power logarithm series by the
all-integer integral tail. For zeta rank one it is unconditional on the
indicated half-plane; arbitrary automorphic factors require the missing
local bound hypothesis. Real-point zeta bounds independently formed using
a truncated Euler product and Dirichlet series rational integral bounds
must intersect. These are exact checks in absolute convergence, not
critical-strip zero certificates.

## Sato–Tate and quarter/eigenvalue diagnostics

Finite trace even moments of two elliptic curves compared with exact SU(2)
moments via Weyl constant term and Catalan identities. The j=1728 CM
control's inert-prime trace vanishes. The other test curve is labelled a
non-CM candidate. A constant identity-class trace has unitary local roots
but is not SU(2) equidistributed; finite observations cannot certify a
general Sato–Tate law.

The source's spherical GL(n,R) Laplace constant (n³−n)/24 is checked as half
the squared norm of rho, and the GL(2) local spectral identity
lambda=1/4−nu² is tested exactly for Gaussian rational nu. This does not
prove the spectrum of actual cusp forms. In particular y^(1/2) satisfies
the differential eigenvalue equation at 1/4 but has nonzero period
integral N sqrt(y), and is not cuspidal. The eigenvalue equation alone does
not imply the Artin correspondence.

Eight known dihedral weight-one Artin examples from the pinned AXIOM-LANGLANDS
bridge have exact local factor, independent theta coefficient and tame
conductor checks; the finite standard S3 representation is closed,
irreducible by commutant dimension and preserves an exact positive form.
A holomorphic weight-one example is not an assertion of a weight-zero
Maass cusp form with eigenvalue 1/4. The full Maass/adelic dictionary,
all-place correspondence and converse, arbitrary algebraicity and
Artin-type finite-image general implication remain unresolved.

## Result and reproduction

108 exact Hecke trace certificates, 512 independently computed Delta
coefficients (97 prime bounds, 20 prime-power identities, 1,430 coprime
identities), 339 elliptic prime counts and 14 extension counts,
72 local tensor factors each triple-checked, 216 exponent translations,
72 symmetric/exterior factors, 8 isobaric product checks, 441 known
Artin local/theta matches and 144 prime-square checks. Also 16 zeta
real-integer interval intersections and 64 exact Euler logarithm tail
majorants. Negative controls expose nonreal/overbound trace polynomials,
altered tensor factors, the functional-equation and local-unitarity
nonimplications, and the noncuspidal quarter example.

```
python research/constantterm_bridge/analytic.py --challenge /path/to/Challenge.lean \
  --loop . --out /external/analytic-results
```

Ten focused tests pass. `verify_study_result` independently checks all 14
artifact content commitments, seven exact declaration identities, and
replays every 108 trace certificate, 72 pair factors and 16 rational
zeta intervals. Aliases `Results.ramanujan`, `Results.grandRiemann`,
and `Results.eigenvalueOneQuarter` have their own source-bound records;
the last contains the additional Artin-type conjecture and cannot be
marked complete from these finite known examples.
