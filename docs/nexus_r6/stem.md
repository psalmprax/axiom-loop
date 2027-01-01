# R6 coupled-output geometry and guarded semantic handoff

R6 is bounded synthetic cross-project research. It neither claims a physical
measurement nor solves arbitrary system identification.

## Correlated multichannel calibration

The declared affine observation model has eight unknowns:
two anchor contrasts a,b; target contrast c; pedestal p;
three channel-group biases u,v,w; and transfer nuisance t.
The readings are

```text
s0 = p+u        s1 = p+a+u
s2 = p+v        s3 = p+b+v
s4 = p+c+w      bridge = w-v+t
|t| <= bound
```

All readouts have hard error bounds and explicit units. The original pinned
MAG joint identified-set solver produces rational primal/dual certificates;
its exact independent verifier replays them. A separate direct interval
oracle verifies the sharp contrast intervals. The missing-bridge control
proves an exact nullspace direction for the target while the anchor remains
bounded and feasible in the same model. Contradictory bridge readings
receive an exact Farkas incompatibility proof.

## Coupled rational-function span

Each anchor function is discovered independently by the actual R5 trivariate
proposer from its complete training grid and admitted only after separate
frozen interpolation, forward and replication intervals pass. Given these
two admitted anchor forms f,g, the target proposal searches all 81 integer
coefficient pairs (alpha,beta) in [-4,4]^2 for

```text
target = alpha*f + beta*g.
```

Only four target training points are available. An exact APEDP interval
minor of the 2-column anchor evaluation matrix must exclude zero; otherwise
the method refuses. This provides conditional exact coefficient
identifiability within the already declared two-dimensional span. Unique
training-feasible coefficient selection over the disclosed finite prior
is not unrestricted uniqueness from noisy data. The anchor dimension and
membership assumption are explicit, not discovered from arbitrary
unstructured output spaces.

GTC exact coefficient-slice polynomial arithmetic combines the rational
functions and verifies the canonical cross product. Inherited exclusion
factors remain even after rational cancellation; APEDP exact interval
domain/range proof independently validates the selected candidate on all
frozen target measurements.

The actual R5 standalone proposal cannot satisfy its rank-20 requirement
on four target training points and abstains. R6 recovers the coupled
target instead. This is target-label transfer using two already-trained
anchors, not a claim of fewer total measurements or that all other
standalone methods must fail. Several anchor pairs have distinct affine
denominators; their combined target can have a quadratic denominator
outside the original R5 affine-denominator family.

## Semantic handoff and evidence

Anchor and target linked measurement contracts retain source pins,
calibration witness hashes, range/domain checks and independent verifier
identity. A target candidate explicitly binds the two admitted anchor
receipt IDs and its inferred coefficients. The exact semantic R5 engine
compares the composed anchor expression with the canonical target form,
and its certificates independently replay using actual SCIENTIA rational
checks. Wrong units, extra removable holes and a detached anchor ancestry
are rejected. A semantic equivalence result cannot upgrade a failed
measurement: an actual synthetic off-span plane-alias target fits the
training plane, but is refused on held-out points even while the inferred
formula's compositional semantic identity is proved.

## Matched evaluation

The holdout fixtures are generated and committed before development fitting.
The six development and six independently seeded structural holdout cases
each include exact/noisy synthetic regimes. Actual R5 standalone sparse
proposal is compared using the same four target training points. Anchors use
64 training points per function, with separate held-out panels. The target
also has 45 held-out measurements.

- Development: R5 sparse 0/6; R6 6/6 exact law and weights recovered/admitted.
- Locked holdout: R5 sparse 0/6; R6 6/6 exact and admitted.
- 0 incorrect R6 admissions; 12 exact semantic handoffs.
- All five adverse controls passed.
- Holdout fixture commitment:
  a9447e68db49aeccb5d7a61774c4cfc0cc696d82a1c708673b4b96bac79c4580.

Run in an authorized workspace with pinned companion checkouts:
```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
python -m axiom_loop.nexus.stem_r6 /path/to/companions /path/to/output
NEXUS_REPO_ROOT=/path/to/companions NEXUS_R6_STEM_OUTPUT=/path/to/output \
python -m unittest discover -s tests -p test_nexus_r6_stem.py -v
```

The optional verify_study_result entrypoint replays exact calibration
certificates, rank/span certificates, range receipts, linked ancestry,
and semantic certificates without numerical fitting or LP.
