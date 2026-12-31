# R5: generic correlated-calibration and trivariate contrast identification

R5 works on paired synthetic measurements in declared units. It is not a
physical experiment, apparatus design, causal model, or unrestricted
mathematical discovery.

## Identified contrast

For each paired record the registered affine model is

```text
s_a = a + b
s_b = c + b
r = b + t, |t| <= transfer_bound
target = a - c
```

where the common specimen bias b and shared reference transfer t are
unknown, and each reading has an independently declared hard error bound.
The MAG exact joint identified-set solver proposes LP endpoints and proves
them through rational primal/dual certificates. Its independent verifier
replays every endpoint without an LP solver. R5 additionally compares each
joint interval against direct exact subtraction of the specimen reading slabs.

The actual R4 reference transfer solver is applied separately to both
specimens and then subtracted, which loses the common transfer correlation.
Its individual endpoint witnesses are verified before using that baseline.
The joint interval retains the correlation; the narrower contrast is
conditional on the declared common-bias model, not an instrument improvement.

A missing-reference control demonstrates a certified structural null
direction for each individual effect while the same observation model has a
bounded, feasible contrast (primal certificates establish feasibility).
Contradictory reference bounds yield an exact Farkas witness. A wrong contrast
inside the separate interval is refused by the joint interval. These are
identification and absence certificates, not empirical physical conclusions.

## Trivariate law recovery

The candidate prior is a numerator of total degree <=2 with integer
coefficients of magnitude <=8 and an affine denominator with constant in
[1,3], other coefficients in [-2,2], jointly primitive. Numerical QR
proposes; exact SymPy canonicalization and GTC coefficient-slice polynomial
multiplication agree on cross multiplication. Raw denominator exclusions are
retained even after cancellation. APEDP outward-rounded centered interval
arithmetic certifies full rectangular-domain nonvanishing and candidate
range containment in all frozen measurements.

SCIENTIA modular rank and its separately implemented verifier independently
replay a 20-column total-degree-three design minor. An exact rational inverse
is independently multiplied back. Directed uncertainty bounds give

```text
norm_inf(R * (A - A0)) <= max_i sum_k |R[i,k]| sum_j E[k,j] < 1
```

which proves every admissible uncertain-input matrix is nonsingular. The
cross-product of two candidate rational laws has degree <=3; equal exact
values at the same actual coordinates therefore imply identical rational
functions. This conditional exact equality result does not imply uniqueness
from bounded noisy observations. A near-planar alias is refused.

## Matched evaluation

The actual R4 bivariate proposer is applied on each of three coordinate
pairs with separately reference-transferred contrast, selecting the simplest
training-feasible form; all methods use the common exact trivariate range
gate. R5 also runs a trivariate ablation with the separate intervals to
distinguish model-class gains from calibration improvement. The independently
seeded holdout is generated and content-hashed before development fitting.

### Executed results

| Panel | Actual R4 pair portfolio | R5 separate-calibration ablation | R5 joint |
|---|---:|---:|---:|
| Development | 4/8 | 6/8 | 8/8 |
| Independent locked holdout | 0/8 | 6/8 | 8/8 |

No incorrect R5 admissions. All 1,744 joint intervals were strictly narrower
than the separate-transfer baseline, with exact aggregate width reduction
of 90% under the declared common-bias model. All 16 rank-20 certificates
passed; worst outward perturbation norm bound 0.0057832768 < 1.
All nine adverse controls passed. Four unit tests include the complete
independent artifact replay (1,744 joint LP endpoint certificates,
16 rank proofs and 16 linked cross-repository receipts).
Holdout commitment:
d56aebd22fef05cd4ab95d3cfead64164fc8ec85bdeee4cb9ba2d07ed36e2cd8.

Artifacts retain every calibrated document, exact LP proof, frozen split
hash, complete range receipt, rank certificate and linked contract. The
optional verify_study_result entrypoint performs pure exact witness/range
replay with no fitting or fresh numerical LP.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
python -m axiom_loop.nexus.stem_r5 /path/to/companions /path/to/output
NEXUS_REPO_ROOT=/path/to/companions NEXUS_R5_STEM_OUTPUT=/path/to/output \
python -m unittest discover -s tests -p test_nexus_r5_stem.py -v
```
