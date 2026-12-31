# R4 multivariate synthetic STEM transfer

R4 extends the actual R3 univariate rational-law proposer into a bounded
bivariate polynomial/rational candidate family of total numerator degree <=3
and bilinear denominator a + bx + cy + dxy, 1 <= a <= 3, other integer
coefficients in [-2,2], jointly primitive numerator coefficients in [-12,12].
A numerical QR filter proposes only. Every surviving candidate is exactly
normalized with SymPy and cross multiplication replays through pinned GTC's
univariate exact coefficient-slice arithmetic. MAG's exact reference-transfer
calibration, the actual SCIENTIA modular rank routine, SCIENTIA's independently
implemented modular verifier, and APEDP's outward-rounded interval arithmetic
and evidence classification are invoked through immutable source pins.

## Robust geometry and conditional identifiability
The training matrix for all total-degree <=3 monomials has 10 columns. R4
selects a square minor without truth labels, certifies its center rank through
SCIENTIA and an independent exact determinant, and uses directed interval
Gaussian elimination to certify *all* allowed uncertain input matrices have
full rank. A near-diagonal case has full exact center rank but fails proper
interval rank verification, after two pivots. It is refused rather than
mistaken for independent two-dimensional evidence.

An additional total-degree <=5 polynomial design test uses 21 columns.
Let A0 be the exact rational center matrix, R = inverse(A0), and A
range over all permitted measurement-input matrices. APEDP gives elementwise
bounds E[i,j] >= abs(A[i,j] - A0[i,j]). Since

```text
norm_inf(R * (A - A0)) <= max_i sum_k |R[i,k]| sum_j E[k,j]
```

a bound <1 proves nonsingularity of every permitted matrix. The exact inverse
is independently multiplied back using rational arithmetic; two modular
rank implementations also replay the chosen minor. Given the *same actual
coordinates* and exact equal values from two numerator-degree <=3,
denominator-degree <=2 laws, their cross-product difference has total degree
<=5. Unisolvence forces that difference to be identically zero. This is
**conditional exact-value uniqueness**, not a claim that noisy measurements
uniquely identify a law or that a numerical candidate search is complete.

Domain exclusion includes the raw denominator squarefree factor even when
canceled algebraically. APEDP centered bivariate range bounds use exact
binomial expansion, interval multiplication and adaptive subdivision of the
declared rectangular input domain. Canceled interior and diagonal poles
remain refused. Admission requires all frozen calibrated measurements to
contain the candidate's full uncertain-input range, not overlap alone.

## Matched evaluation
Actual R3 proposer runs separately on each axis (training only), selecting the
least complex available form. Both variants use the exact common bivariate
verification and frozen panels. This is an axis-portfolio adaptation of the
univariate R3 implementation, not a claim about a different multivariate
baseline.

- Development: R3 axis-portfolio 4/12, R4 12/12 exact and admitted.
- Independent locked holdout: R3 axis-portfolio 0/12, R4 12/12.
- Uncalibrated R4: 0/24. Wrong admissions 0 on both panels.
- All 10 adverse controls reject. Independent holdout fixture hash
  0c2cce306bceb600af1983e29d2f625e254da977aabfb7ba929627c20a85b251.
- The degree-5 conditional observability certificate is an additional
  verification result, not a prerequisite for the bounded synthetic
  admission. See the run receipt for passed counts and exact norm bounds.

The entire holdout panel is generated and hashed before development fitting.
All measures are generated synthetic observations, not experimental physics or
an unrestricted scientific discovery. Every accepted R4 form has linked
content-addressed evidence and independent verifier provenance.

Run:
```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
python -m axiom_loop.nexus.stem_r4 /path/to/companions /path/to/output
NEXUS_REPO_ROOT=/path/to/companions NEXUS_R4_STEM_RECEIPT=/path/to/output/stem_r4/study.json \
python -m unittest discover -s tests -p test_nexus_r4_stem.py -v
```
