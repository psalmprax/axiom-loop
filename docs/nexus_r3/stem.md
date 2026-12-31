# R3 STEM transfer: broader rational recovery, independent range certification

R3 uses the same four immutable source pins as R2. MAG independently bounds
synthetic reference-transfer effects in declared units; SCIENTIA provides the
proposal regression; GTC provides exact rational normal forms and exclusion
ledgers; APEDP supplies directed rounding and evidence classification. The
new vectorized QR filter is only a numerical proposal; every retained
coefficient vector is independently replayed using the actual SCIENTIA
Householder QR and checked using exact arithmetic. The bounded prior is
numerator degree <=5, coefficient magnitude <=32, denominator degree <=3,
coefficient magnitude <=3, joint primitive integer numerator/denominator.
High-order ambiguous rounding explores a finite floor/ceil neighborhood.

## Range verification
With a declared input interval x+[-e,e], rewrite polynomial coefficients
exactly using the binomial theorem in the centered variable t. For rational
n/d, first certify both d and inherited exclusion polynomial do not vanish.
The sign of n'd-nd' on the box proves monotonicity when sign-definite; exact
rational endpoint values provide an outward-rounded range. Otherwise centered
Horner is used. Intersect with the conventional directed enclosure when it
can be computed. Both enclosures are independently sound; point samples are
controls only, never the proof. A bounded recursive split certifies the full
declared domain, with unresolved cells refused.

## Executed evidence
- Development panel: 24 exact/noisy synthetic trials, R2 verified exact 10,
  R3 verified exact 24, uncalibrated R3 zero, zero wrong admissions. The
  algorithm was refined after this panel's initial results, so it is not the
  independent confirmation.
- Independently seeded, post-development structural holdout: eight new
  randomly generated coefficient/degree families, exact/noisy regimes;
  R2 4/16 versus R3 16/16 exact and admitted, zero wrong admissions. No
  retuning after this confirmation.
- Known-law range stress panel: same 24 synthetic measurement documents and
  same provided rational functions for both variants; conventional Horner
  0/24 admitted, centered/monotone R3 24/24 admitted. Not a discovery claim.
- Unchanged R2 noisy cubic panel: both old and new range certificates refuse
  five replication rows. A 20-step exact bisection identifies sufficient
  tighter input-error radii under unchanged measurement bounds; worst row
  needs roughly 9.82% lower declared half-width. This is a measurement design
  requirement, not an actual new observation or retroactive admission.
- Eight adverse controls reject absent/contradictory reference, wrong unit,
  negative error, removable/interior poles, changed held-out output and
  overly broad input uncertainty.

No experimental physical law, uniqueness beyond the bounded candidate prior,
or universal superiority is claimed. Independent structural results concern
this disclosed synthetic panel only. Evidence files retain frozen fixtures,
panel hashes and exact linked contracts. All decisions use only training
observations before testing frozen panels.

Run:
```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
python -m axiom_loop.nexus.stem_r3 /path/to/companions /path/to/output
NEXUS_REPO_ROOT=/path/to/companions NEXUS_R3_STEM_RECEIPT=/path/to/output/stem_r3/study.json \
python -m unittest discover -s tests -p test_nexus_r3_stem.py -v
```
