# ConstantTerm R1: finite curve/motive evidence

Scope: executable, exact, bounded examples against Challenge.lean SHA `7192667d9446d5714487fb3907e57df3184e74b949f0810ab0477fc7f0b54e1d`, not proofs of the universal `Results` statements. The seven names are five substantive statements and two conjunction aliases. The existing stage is pinned to `91fe28bb09c20a22acb2413d4f656a30fd34bdf4`. Its finite Artin, level-one modular, transfer and prism models are distinct from these new explicit curve realizations. Stage source bytes are verified before using its finite-field and transfer implementations.

| Evidence | Actual completed |
|---|---:|
| Prime local elliptic factors, three curves 11a/14a/15a | 129 |
| Independent pinned-stage finite extension point counts (elliptic) | 24 |
| Known weight-two eta-product coefficients matched through index 192 | 576 |
| Remaining coefficient positions 17–192, not used in initial comparison | 528 |
| Smooth genus-two prime models / extension point counts | 16 / 48 |
| Singular genus-two reductions refused | 2 |
| Product abelian models / extension point-count matches | 3 / 9 |
| Independent stage exterior/Newton factor comparisons | 15 |
| Bad nodal places / symmetric-power monodromy models | 5 / 25 |
| Algebraic de Rham quotient models / exact differential witnesses | 4 / 160 |
| Deliberate adverse controls rejected | 7 |

The eta-product comparison is finite known-family validation, not discovery or a proof of automorphy. Prime elliptic counts include direct enumeration at characteristic 2 and a character sum at odd primes. Extension counts use a primary integer-packed finite-field square-root histogram and independently the pinned stage finite-field Euler character. The exact genus-two Frobenius polynomial is reconstructed from the first two traces; the third extension trace is a held-out check. Writing `u=T+p/T`, the palindromic quartic becomes `T²(u²+c1*u+c2−2p)`. For both real roots to lie in `[−2√p,2√p]`, exact conditions are discriminant nonnegative, `c1²≤16p`, `A=2p+c2≥0`, `A²≥4pc1²`. These imply roots of the quartic have modulus √p. No floating roots or tolerance are used for that criterion.

The standard split/non-split nodal model has `F=diag(a_p,a_p*p)` and `N e_high=e_low`, satisfying `pFN=NF`, `N²=0`; symmetric powers use `N e_j=j e_{j−1}`, with graded maps verified by exact matrix multiplication and the pinned transfer adapter. This is the known nodal model with sign from node/point counts, not arbitrary local representation attachment.

For smooth monic odd-degree `y²=f(x)` of degree `2g+1`, the algebraic differential quotient uses `d(x^k y)=(k x^(k−1)f + x^k f'/2)dx/y`. Distinct leading degrees `k+2g` and nonzero leading coefficients `k+(2g+1)/2` give the reduction basis `x^i dx/y`, `0≤i<2g`. The regular-at-infinity subspace has `i<g` since `ord∞(dx/y)=2g−2`. An independent coefficient-convolution implementation checks every exact witness. This algebraic quotient and Hodge filtration are not Fontaine's p-adic comparison or B_dR invariants.

Four additional Lean 4.19 checked identities (`MotiveIdentities.lean`) concern squared norm products, product point trace, an explicit WD relation, and nilpotence. Their assumptions and `#print axioms` output are included. None proves the Challenge propositions. Global compatible systems, Langlands reciprocity, unrestricted Chow motive realization, Hasse–Weil analytic continuation/functional equation/RH, arbitrary weight-monodromy and Fontaine–Mazur are unresolved. `Results.riemannForMotives` and `Results.automorphyOfMotives` are conjunction aliases; they do not represent extra independent proofs.

## Replay

From the shared workspace, before packaging:

```
python langlands-r1/motives/motives.py langlands-r1/input/Challenge.lean r6-root/repositories/axiom-loop langlands-r1/motives/final-output > langlands-r1/motives/final-compact.json
OPENBLAS_NUM_THREADS=1 python -m unittest discover -s langlands-r1/motives -p test_motives.py -v
langlands-r1/tools/lean-4.19.0-linux/bin/lean -DwarningAsError=true langlands-r1/motives/MotiveIdentities.lean
```

The CLI regenerates the canonical `motives-study.json`; `run_study(repos)` is the coordinator ABI and `verify_study_result(result,repos)` replays exact counts, factors and witnesses. All four Python tests passed, including 201 point-count replays and 160 differential-certificate replays. The test allows overriding `CONSTANTTERM_STAGE`, `CONSTANTTERM_CHALLENGE`, `CONSTANTTERM_MOTIVES_OUTPUT`, and `CONSTANTTERM_MOTIVES_COMPACT` when installed elsewhere.
