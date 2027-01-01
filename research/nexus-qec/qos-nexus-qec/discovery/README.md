# SCIENTIA-X certified posterior override: actual R2 d3 graph control
Campaign `6fa10691fe752b40795db1d7ead602083f68a7482a00b4fe6475e68b9015d116`.
Uses actual pinned non-neural-program-search stage
e7ea2c7980ba1a5fe3870c3f57b2158ebc36cab7 `qec_x_temporal.exact_ml_decoder_table`
and R2 weighted decoder. No source repository changes.

## Model and proof
Frozen R2 distance-3 rotated-memory X/Z circuits, 3 rounds, independent
X/Z data and readout p=1/1000, ideal gate/reset. Each graph has 24 detectors,
58 merged independent fault signatures (78 underlying mechanisms).
The original graph extraction recovers exact parity probabilities
p_k=(1-(998/1000)^k)/2. SCIENTIA-X makes seven local posterior proposals
per basis using one-/two-time-layer windows induced from actual circuit
detector coordinates. Its floating-point local table is a **proposal**
only, not proof: omitted edges and local degeneracy can give wrong labels.
For each proposed syndrome, independently enumerate all 456,838 subsets of
up to four full-graph merged faults, computing class masses as integer
numerators over 1000^78. All omitted subsets receive the exact global
residual mass T = 1.830841377053246e-8. A posterior class is admitted only
when its low-weight mass exceeds opposite class by more than T;
otherwise the same randomized cardinality-first baseline is used.
Consequently the selected posterior decision minimizes the full-model
conditional expected error on each admitted class even in the worst
omitted-tail allocation. Fallback preserves every unadmitted syndrome.
Expected error cannot increase relative to any same-graph baseline seed;
individual samples can regress. The baseline uses independently seeded
secondary weights in range64 as in R2.

The 2^58 possible merged fault subsets per basis are covered by the exact
finite sum and rigorous residual probability bound, not individually
enumerated. Actual enumeration count 456,838 per basis; 865 accepted
syndrome labels per basis. Independently reconstructed Stim DEM and
recomputed complete tail with rational generating polynomial and
selected-class masses by independent odds enumeration. 1,730 inverted
certificates refused. No extrapolation to d11/d13 or arbitrary noise.

## Measured result
Separate frozen pilot 500,000 shots 89→76 errors; fresh final 10,000,000
actual Stim shots, completely different seeds and same exact candidate:
| Basis | Shots | Baseline errors | Candidate errors |
|---|---:|---:|---:|
| X | 5,000,000 | 878 | 792 |
| Z | 5,000,000 | 811 | 727 |
| Both | 10,000,000 | 1,689 | 1,519 |

10.07% fewer observed logical errors, .01689%→.01519%; 331 corrected
and 161 newly wrong. Every selected seed's full exact risk interval
computed by summing all low-weight full-graph syndrome masses and
charging T once. Across the 20 matched seeds the rigorous mean
baseline risk interval is [0.00017132346928714986,0.00017134177770092038]
and candidate [0.00015519855893247797,0.0001552168673462485]
(decimal displays rounded; receipt exact rational). Guaranteed absolute
mean improvement ≥1.61066019409e-5, relative improvement ≥9.400277%;
this is a bound for these specified seeds, not the full random weight
distribution. The conditional posterior theorem itself guarantees
non-regression for all seeds in the modeled graph. Neither experimental
d3 error nor proof replaces the 10M d13 system-wide union bound.

## How to run
Environment: original pinned Stim/PyMatching/numpy, original qOS source
files, pinned SCIENTIA-X checkout. Reproduce (new receipt defaults to
rerun-receipt.json and never silently replaces the frozen admitted one):
```
python qos-nexus-qec/discovery/discover_decoder.py
python qos-nexus-qec/discovery/verify_decoder.py
python -m unittest discover -s qos-nexus-qec/discovery -p test_decoder.py -v
```
Proof-bound callable `AdmittedDecoder(frozen_receipt,basis,seed).decode(ds)`
constructs precisely the known d3 circuit and same baseline, validates
source pin/frozen receipt and independent proof, requires 24 binary detector
columns, then dispatches certified override or fallback. New proof requires
new external artifact pin; do not silently trust a re-generated receipt.
Four tests passed (independent replay, tampered proof, exact synthetic
control, actual callable dispatch/noise-shape refusal).
