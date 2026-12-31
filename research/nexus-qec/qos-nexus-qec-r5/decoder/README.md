# R5 exact categorical order-three detector posterior proposal
Campaign f98df877d33d4c09769c70c07ba445105d7e71d52ca947d010db630be5d1b588.
Uses actual repeated rotated surface memory X/Z, d=3,5, d noisy rounds,
Stim circuit-level categorical Pauli depolarization at gates and idle ticks,
reset/readout flips. Nominal p=.001 as pinned prior R1; stressed total odds
k/999, k=2 gate,3 idle,1 reset,4 readout. Actual native samples from the
whole circuit, all fault orders. Not hardware calibration.

For location i and alternative a, let g_ia be the joint detector/observable
XOR signature. f_i is the integer weighted sum over all actual alternative
signatures including zero. Denominator D=14985=15*999; integer weight is
k*15/domain for odds k/999 and uniform categorical alternatives (domain
1,3 or15). Common no-fault probability factor cancels in posterior
comparison. In the XOR group ring, A=Σf_i, B=Σf_i², C=Σf_i³. Elementary
symmetric polynomials E2=(A²−B)/2, E3=(E2*A−A*B+C)/3. Consequently each
distinct-location choice contributes once, same-location exclusive
alternatives never combined in final coefficients. Nonnegative exact
integer coefficients proven algebraically and verified through brute
distinct-location product tests. The 2-/3-order masses D²*I+D*A+E2 and
D*(order2 mass)+E3 define the truncated posterior; choose logical class
with greater mass, canonical tie zero, correlated MWPM fallback if neither
has mass. Does not claim unconditional ML because higher physical orders
are not in the proposal. Phenomena in actual sampled higher orders are
still reflected in measured errors.

CPP query-selective computation evaluates E3 for sampled unique detector
syndromes and all single-alternative controls; no fake individual
trillion-agent jobs. For exact zero-support pruning version, if target
popcount exceeds three times maximum individual signature popcount, no
XOR product of ≤3 terms can reach it, hence E3=0. Prior unpruned code
retained for reproducibility. Both tested with independent exact dynamic
distinct-location expansion over toy and real 20-location subsets, and
all original R1 d3 order2 weighted mass table rows (separately both bases).
All four focused tests passed on each implementation; deterministic
location injections validate actual signatures (all d3 alternatives,
64 fixed fresh samples each d5 panel). No loss of single-fault recovery
in completed panel controls. Runtime versions mixed; no speed claim.

Read receipt for completed panels, exact seed/prediction digests, matched
discordant counts and conservative familywise Clopper-Pearson intervals.
The planned 8 panels (fixed 250,000 shots each) are separately reported;
missing panels, if any, are explicitly listed, never silently dropped.
One duplicate same-seed d5 Z nominal replay produced identical predictions
and is not counted twice. Prior d3 default exact order2, d5 correlated
matching. Candidate stress d3 improves accuracy significantly in both
bases against order2, but is slower; other scope is not automatically
promoted. All tested d3/d5 comparisons with ordinary and strongest prior
are retained. No tiny logical-error bound from finite Monte Carlo.

Runnable API `decode_circuit(c, packed_uint8_syndrome_rows, seed)`
returns correlated, order2, order3 predictions without access to observed
labels; requires flattened compatible Clifford circuit, one observable,
≤126 detectors, independent Pauli channels with k/999 odds k∈1..4 and
supported circuit ops listed in api.py. Refuses unsupported circuit scope
or non-decomposable fallback model. Exact categorical odds are nominal
rational probabilities, Stim sample inputs use their double representations.

Run in workspace root with pinned R1 sources and R3 deps:
```
g++ -O3 -std=c++17 qos-nexus-qec-r5/decoder/order3.cpp -o qos-nexus-qec-r5/decoder/order3
PYTHONPATH="$PWD/qos-nexus-qec-r3/circuit/deps" python qos-nexus-qec-r5/decoder/study.py
PYTHONPATH="$PWD/qos-nexus-qec-r3/circuit/deps" python -m unittest discover -s qos-nexus-qec-r5/decoder -p test_order3.py -v
PYTHONPATH="$PWD/qos-nexus-qec-r3/circuit/deps" python qos-nexus-qec-r5/decoder/summarize.py
```
For earlier timings build `order3_unpruned.cpp` into the order3 binary;
same exact coefficients and predictions, but no promise of same wall time.

## Frozen matched outcome
2,000,000 distinct full circuit shots (all eight planned panels completed).
| d/basis/noise | Ordinary | Correlated | Exact order2 | Exact order3 |
|---|---:|---:|---:|---:|
| 3/X/nominal | 555 | 540 | 436 | 426 |
| 3/X/stress | 3499 | 3291 | 2998 | 2890 |
| 3/Z/nominal | 587 | 658 | 470 | 457 |
| 3/Z/stress | 3736 | 3468 | 3114 | 3005 |
| 5/X/nominal | 134 | 85 | 85 | 76 |
| 5/X/stress | 1826 | 1230 | 1225 | 1219 |
| 5/Z/nominal | 127 | 103 | 102 | 94 |
| 5/Z/stress | 1878 | 1261 | 1253 | 1230 |

Against strongest prior scoped defaults, significant gains occur in both
d3 stress panels (vs exact order2) and d5 stress Z (vs correlated, p=.0001222;
vs order2 p=.00189685). Familywise paired alpha=.05/24. Other panels
directionally improve but do not meet that significance threshold.
No runtime-default replacement: order2+3 joint time for d5 stress Z
about70.85s vs1.50s correlated; d3 also materially slower.
