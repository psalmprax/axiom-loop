# NEXUS-QOS R8 — scalable, proof-gated error suppression

R7's distance-101 direct circuit certificate remains immutable and is the tighter
certificate at that distance. R8 adds an exact native projection, a verified
nonbacktracking quotient, and an independently priced **conditional** outer
BCH ladder. Zero error and a hardware reliability guarantee are not claimed.

## Direct model

Actual rotated surface-code native RX/MRX circuits, distance = rounds,
independent categorical Pauli noise at p=.001 per native physical operation
and idle ticks. Same projected MWPM failure-witness/negative-association
argument as R2/R6/R7. Both bases are checked and 10 million terminal
memory experiments upper bounded by a union. The percentage is 100 times
the probability; no active arbitrary quantum algorithm is inferred.

* Compact generation uses the actual Stim repeat block, transforms its first,
  repeated, and final instruction sequences, and checks invariant tick
  occupancy at repeat boundaries; the native circuit is fully flattened
  before projection. The original R5 schedule and categorical fault weights
  match exactly at small distances. At d51 exact native and Python weighted
  projection and all location counts match on X and Z.
* At d101, native reconstruction matches **both R7 actual circuit hashes and
  both exact canonical edge-weighted graph hashes**. R8 uses this same graph
  but a slightly looser, faster super-solution bound.
* Every actual directed edge is partitioned by its two distances from the
  logical boundaries, terminal labels, and oriented spatial/temporal step.
  Every distinct nonbacktracking row profile in each class is retained.
  If integer vector V satisfies, for every actual row,
  `S*(V[class(e)] - terminal(e)*scale) >= sum(w*V[class(f)])`,
  then induction on path length proves an upper on the sum of all finite
  nonbacktracking paths. The initial weights of all arcs out of the label-1
  boundary are multiplied by V. This is a true positive super-solution
  certificate, not a truncation, fitted scaling law, or a simulated error.
  Candidate iteration uses tiny inflated weights; **acceptance checks the
  original exact integer inequalities**, and no unverified estimate is admitted.
* Distance-51: 780,302 directed arcs -> 596 classes. Distance-101: 6,120,602
  directed arcs -> 1,196 classes. Distance-151: 20,520,902 directed arcs ->
  1,796 classes. Conservative abstraction is allowed to be weaker than R7
  at equal distance; larger verified circuits can now be evaluated much faster.

| Direct certificate | Physical slots per memory | 10M union bound (percentage) |
|---|---:|---:|
| R7 d101 incumbent | 20,401 | 1.2123983551630048e-22% |
| R8 d101 replay, less tight | 20,401 | 1.9178132711966551e-22% |
| R8 d151 actual graphs | 45,601 | 7.027626457236249e-39% |
| R8 d201 actual graphs | 80,801 | 2.047458437395785e-55% |
| R8 d251 actual graphs | 126,001 | 5.253125167595377e-72% |

At d251 each basis contains 7,938,000 projected detectors, 47,250,751
weighted undirected edges and 94,501,502 directed arcs. The quotient retains
2,996 classes and all 15,474 distinct row profiles per basis. The strongest
direct result is approximately 2.31e49 times lower than the R7 d101
incumbent, at 6.18 times more physical qubit slots per memory. Ten million
concurrent memories would occupy 1,260,010,000,000 physical slots, excluding
other hardware. The comparison is a mathematical bound under the same noise
contract, not an observed device error rate.

Hosted [run 53060195655](https://github.com/psalmprax/axiom-loop/actions/runs/53060195655)
passed eight axis jobs, four unions and the conditional guard. Seven local
axis receipts match the hosted results exactly; z251 is hosted-only. All 13
downloaded archives match their hosted SHA-256 digests. APEDP independently
checked every supplied profile and exact bound across all eight axes
(86,592 profile inequalities). It does not independently reconstruct the
large physical graph. Artifact IDs, digests and pinned source are in
`evidence/hosted-provenance.json`.

All result fractions and outward decimal representations are retained in
`evidence/`. The GitHub Actions matrix separately regenerates actual graphs
and verifies the vector for each physical axis; the R7 graph replay checks
its frozen hashes. Large raw circuit/projection files are not checked into Git.

## Arbitrary finite conditional targets

This is **not the direct circuit certificate**. It assumes ideal outer
CSS codeword preparation, disjoint independently noisy inner circuits, and
noiseless classical BCH terminal decoding. Every tile is bad only if more than
t disjoint child tiles are bad: even corruption of every logical lane in a bad
child is corrected when at most t bad child indices occur. The exact
Vandermonde argument for distinct nonzero support and covered roots 1..2t
certifies classical distance >= 2t+1 and the CSS self-orthogonality and paired
logical bases are verified. No physical outer encoding circuit or quantum
live-gate error rate is priced or certified.

For n child tiles, a=t+1, C=binomial(n,a), a union over all a-subsets gives
q_next <= C q^a. Disjoint child location sets supply independence. With
C*q0^(a-1)<1 a fixed verified code provides q_l -> 0 as l grows. The
implementation rounds strictly outward with a fixed 24-digit mantissa and
an unbounded integer decimal exponent (so no floating underflow).

The exact cost-pruned 41-code portfolio evaluates 746,610 inner/outer
combinations, tests all canonical multisets through four layers and
single-code repeats through depth 12. It is not a global architecture
optimum. Nine selected matrix/decoder identities and 7,800 actual correctable
native BCH cases were verified, with 1,800 over-capacity controls. The
million-exponent conditional target is met; the arbitrary CLI also proves
a trillion-exponent target with ten outer levels, using a fixed verified code.
The expanded portfolio admits d151, d201 and d251 only after matching the
independent APEDP arithmetic receipts and exact unions. With 1,194,576
combinations evaluated, ten selected code/decoder identities, 8,200
correctable decoder cases and 2,000 over-capacity controls, the million-
exponent objective now costs 334,226,691,506,561 modeled inner slots
(d201, four outer levels), 75.97% less than the earlier R8 portfolio's
1,391,025,387,653,041. The complete bounded optimum set is recorded in
`evidence/ladder-r8-sources.json`.

| Conditional target (%) | Achieved outward bound (%) | Inner slots for 10M logical memories |
|---|---:|---:|
| 1e-50 | 2.562038e-66 | 4,584,843,549 |
| 1e-100 | 1.682563e-103 | 4,937,523,822 |
| 1e-250 | 2.364224e-273 | 6,348,244,914 |
| 1e-500 | 9.129174e-736 | 10,933,088,463 |
| 1e-1000 | 9.086668e-1356 | 21,866,176,926 |
| 1e-10000 | 1.260683e-10918 | 127,911,427,455 |
| 1e-1000000 | 4.368348e-1021818 | 334,226,691,506,561 |
| 1e-1000000000000 (fixed-code witness) | 3.431984e-7816691707019 | 2,332,041,991,526,694,906,770,375,963,521 |

The last row's resource count is impractical and none of these numbers
prices the outer encoding circuit. For any finite target, the analytic
fixed-family contraction permits a sufficiently deep ladder; this proves
a limit of zero, not zero error at finite resources.

Those extreme values are upper bounds for the stated ideal-outer model,
not observed or experimentally measured error percentages. Physical resources
grow and ideal outer encoding remains unpriced.

## Reproduction

Run in the existing pinned NEXUS-QOS Python 3.12 environment:

    python -m pip install -r ../requirements.txt
    python -m unittest -v test_r8
    python certificate.py --basis x --distance 151 --work /absolute/path/x151 > x151.json
    python certificate.py --basis z --distance 151 --work /absolute/path/z151 > z151.json
    python aggregate.py x151.json z151.json
    python ladder.py
    python ladder.py --r8-sources
    python ladder.py --target-percent-exponent 1000000000000

For a frozen d101 graph replay, use `replay.py --folder ... --receipt ...`.
The actual native location projection is checkpointed with source, circuit,
and projection hashes before the quotient is solved. `--resume` verifies
these hashes and reuses the already computed projection; it never waives
the exact profile/vector verification. Always preserve stronger incumbent
bounds when comparing the same noise contract and resources.
