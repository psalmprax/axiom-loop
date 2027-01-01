# NEXUS-QOS OMEGA-HW R11 — autonomous physical-hardware co-design

Research increment 2027-01-01. R11 is a bounded *model* improvement. No live
quantum processor, fabrication process, temperature measurement or material
sample was accessed. The historical R9 snapshot remains the only device
calibration source; R8 mathematical direct-model certificates remain intact.

## 1. Disjoint 10-trillion virtual research assignments

The labeled systematic CSS space Hx=[I|A], Hz=[BA^T|B], B=[I|b] for
n=7,9,11,13 contains 281,509,353,259,008 uniquely ranked parameterized pairs
of check subspaces. This is not a classification up to qubit permutation.
Ten trillion nonempty exact contiguous intervals (28 or 29 ranks each)
partition the space. APEDP independently verifies coverage and 5,004 sampled
boundary cases, including all endpoint types. The SQLite job ledger enforces
unique global rank, source identity, saved result hash, and anchored resume.

Actual unique screening evaluations: 42,906, in 35,844 distinct owning
virtual shards. These numbers do not represent ten trillion agents run or
the full domain searched. Repeated proof replay and the deliberately
comparative benchmark are not counted as new unique ledger assignments.

Both fixed and adaptive panels use 32,768 canonical screening evaluations
including pilot. They found 2,369 and 4,203 valid distance>=3 labeled CSS
candidates, respectively. Their minimum-weight bases and selected exact
distances are independently rechecked; no isomorphism novelty or general
optimality is claimed. The equal-process-time benchmark on six other seed
streams includes pilot/search overhead; fixed 6.00187 CPU seconds produced
12,934 valid and 8,508 sparse candidates, adaptive 6.00036 CPU seconds
produced 15,698 valid and 9,793 sparse (21.37%, 15.10% increases).
Adaptive wins valid count on 5/6 replicates, with fewer total evaluations
because larger codes cost more. This is bounded allocator improvement, not
general RSI, nor does higher valid count imply a superior physical code.

## 2. First admitted historical-noise architecture

The compiler uses same exact nonbarrier gate stream as R10 calibrated
native ECR route, relaxing needless global synchronization. All ideal
detector/observable checks hold and gate count, resource census and source
gate stream are rechecked. This model permits ASAP execution; real device
concurrency/crosstalk constraints require a live target and calibration.

The 12-arm training panel evaluated 294,912 shots (see raw evidence:
24 axis/arm rows × 3 × 4,096 = 294,912) and froze three candidate routes
plus the R9 baseline. Full categorical nominal posteriors were evaluated
on 393,216 common panel draws (8 axis/arm rows × 3 ×16,384).
The first strict two-seed 4,096-shot R6 panel refused admission due to
one finite stratum regression. It remains immutable. A new predeclared
confirmation uses fresh seed offsets and 32,768 per stratum, two dev
seeds and one fresh admission seed. Six completed evaluations with
independent deterministic replay, totaling 1,179,648 sampled evaluations
before verification replay. The controller admitted the 237-ECR no-barrier
architecture. An independent one-sided Clopper-Pearson Bonferroni
comparison at simultaneous 95% confidence separates all six fresh
strata (minimum interval separation 0.006035 in probability units).

| Metric | R9 incumbent (same posterior decoder) | R11 |
|---|---:|---:|
| Physical sites | 17 | 17 |
| ECR count | 306 | 237 |
| Worst ASAP ns | 83,043.556 | 68,174.222 |
| Maximum categorical fault locations | 1,506 | 1,076 |
| Maximum alternatives | 8,124 | 6,006 |
| Full posterior states | 33,554,432 | 33,554,432 |
| Fresh six-stratum failures | 84,677/196,608 | 69,076/196,608 |

18.42% relative sampled failure reduction, 22.55% ECR reduction, 17.91%
duration reduction, same number of sites. Both arms use the same
decoder method, so the primary result is an architecture comparison,
not reference-versus-posterior substitution. The resource vector includes
detector-state count and actual fault-alternative census as deterministic
decoder work proxies; it does not claim equal measured end-to-end hardware
cost. Both R6 ledgers recover with unchanged anchor and zero new work.
Synthetic ZZ correlated stress and common-mode latent burst stress are
separate deliberately artificial channels; no device crosstalk or
leakage process has been fitted.

## 3. Exact non-vacuous projected risk bounds

The previous realistic modeled pair union bound was 1 (100%). R11 selects
12 detector coordinates on nominal training samples, marginalizes the rest,
and quantizes exact Fraction categorical alternatives downward to 2^31.
Nonnegative integer XOR convolution with floor after every location gives a
subdistribution of the actual modeled marginal. Every omitted or rounded
probability is conservatively counted as failure. Each accumulator <= 2^62;
integer arithmetic has no overflow. A frozen nominal decision table is
used for all profiles. Independent APEDP reverse-gather recomputation checks
the quantization of every original location, exact mass and success bound.
All 12 certificates are regenerated by test_r11.

| Profile | R9 X | R11 X | R9 Z | R11 Z |
|---|---:|---:|---:|---:|
| Nominal | 45.6569% | 30.7067% | 39.9210% | 36.5838% |
| 25% drift | 47.7646% | 35.3279% | 43.5661% | 40.9285% |
| drift + ZZ | 47.9325% | 35.7014% | 43.9469% | 41.4445% |

These are certified *upper bounds* for the specified model and marginal
decoder, not measured QPU error rates. They do not inherit R8's very small
direct independent-p=.001 terminal-memory proof; R8 d251 10M union bound
5.253125167595377e-72% remains a different noise contract. The realistic
modeled calibrated bound is far from 1e-21% (probability 1e-23).

## 4. Generalized code architecture and connectivity search

Five CSS geometry witnesses were compiled to native ECR routes jointly
with exact CNOT extraction schedules and measured on the historical
target and an independent direct-connectivity synthetic profile.
A second schedule search replaces an overly conservative serialized
pilot fallback with precedence-preserving ASAP packing. Independent
verification checks every input basis vector of the reversible CNOT map.
The systematic n9 witness uses 228 ECR and 17 sites, ASAP 61.40 us; it
has mixed X/Z and cross-platform performance, so it remains a research
candidate, not a promoted superior code. Counterfactual square mesh
routing generates actual neighbor CX programs and verifies dirty bridge
maps; rotated route uses 120 CX and 17 sites versus systematic-9 132 CX
and 18 sites. Direct graph/mesh/historical profiles are different models,
not an actual hardware ranking.

The four-lane nearest-neighbor multi-output logical circuit maps
(a,b,c,d) to (a,b,c XOR a,d XOR a). Exact lexicographic search and
independent breadth-by-depth replay give five extraction cycles and six
logical CX, also minimum CX count, versus the previous exact bridge
composition with 12 cycles and 12 CX. All 16 raw input basis labels on
both axes checked for each word. Modeled X duration 97,303 -> 60,427ns,
physical CX 1,740 -> 1,014, modeled failures 3,481/4,096 -> 2,965/4,096
across two bases/two profiles, zero invalid BP-OSD syndrome parity.
High error rates remain; this is not below-threshold universal FT.

## 5. Physical control, calibration, energy and model falsification

Three-level two-transmon coupled coherent exchange Hamiltonian, with
24ns flat pulse baseline. First smooth pulse reduces mean modeled leakage
from 5.02108e-4 to 1.82309e-7 but slightly worsens mean infidelity; rejected
by strict rule. Independent 108-candidate confirmation with 16 training,
48 holdout scenarios admits small 24ns amplitude adjustment, all four
holdout infidelity/leakage metrics improve (mean infidelity 0.815% relative,
worst infidelity 3.91%). The alternative exchange gate is not an ECR
implementation; no fabrication, cryogenic or material claims.

Synthetic Ramsey D-optimal design at equal 16x1024 training shots per arm
improved heldout probability MAE 0.006106 -> 0.005604 and relative
relaxation-time error 0.05456 -> 0.04438; 19/32 prediction wins. Stationary
empirical controls accepted 31/32, all 32 synthetic chirped controls rejected.
The falsification statistic does not fully price fitted parameter
uncertainty; real longitudinal observations are required. R10 heat proxy
remains illustrative. No actual thermal-control or material fitting claim.

## 6. All workstreams addressed at their available validation level

| ID | R11 research status |
|---|---|
| HW01 | Systematic CSS discovery and exact distances; no new family proven superior globally |
| HW02 | Joint extraction, placement and native/mesh/direct routing |
| HW03 | Exact parallel extraction and asynchronous barrier relaxation |
| HW04 | Joint code/decoder panel and equal-method architecture admission |
| HW05 | Coherent coupled-transmon control; independent heldout admission in model |
| HW06 | Correlated ZZ and latent persistent bursts; coherent leakage simulation, not physical leakage correction |
| HW07 | Exact non-vacuous marginal risk certificates on historical routed model |
| HW08 | Independently verified four-lane logical synthesis and noisy computation |
| HW09 | Fixed-budget and equal measured CPU allocation duel; bounded result only |
| HW10 | Synthetic anharmonicity/coupling/detuning variation; no material validation |
| HW11 | Native gate, site, duration and heat proxy; no cryogenic measurement |
| HW12 | Two-transmon exchange pulse discovery, no physical waveform execution |
| HW13 | Four-circuit 16,384-shot QPU plan; no connected live processor or submitted jobs |
| HW14 | D-optimal experimental design and synthetic heldout falsification |
| HW15 | Historical ECR, direct CX and square-mesh transfer, no live cross-platform measurement |

## 7. Reproduction and safeguards

Use pinned companions in scripts/research-project-pins.txt and R9
requirements plus pytest and ldpc==3.0.0. Set PYTHONPATH to r11 and the
four companion import roots. All 18 native QPY programs (8 raw + 10 XZ)
and 8 ideal Stim programs are in binaries/. Their hashes and raw/native
replay are checked independently. The 10T space is virtual, and exact
global-rank ownership is not a promise of 10T completed computations.

    python -m unittest -v test_r11
    python geometry_search.py --db /tmp/geometry.sqlite --out /tmp/geometry.json
    python async_trial.py --out /tmp/async.json
    python projected_bound.py --out /tmp/projected.json
    python code_design.py --geometry evidence/geometry.json --out /tmp/codes.json
    python mesh_transfer.py --codes /tmp/codes.json --out /tmp/mesh.json
    python latent_stress.py --out /tmp/latent.json
    python logical_synthesis.py --out /tmp/logical.json
    python budget_duel.py --out /tmp/budget.json
    python qpu_plan.py --out /tmp/qpu-plan.json

Re-run generators in a scratch checkout so the manifested binaries remain
immutable. Loop adapters invoke the existing R6 optimizer engine with new
checkpoint directories; physical incumbent promotion requires a live
experiment. No external processor was accessed or paid workload launched.
