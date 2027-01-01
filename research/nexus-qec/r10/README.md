# NEXUS-QOS R10 — physical hardware co-design and proof-gated discovery

Research increment, 2027-01-01. No physical processor was accessed. All noisy
results below are model outputs; the historic IBM Sherbrooke calibration
snapshot is inherited from R9, not a live calibration. R9 remains incumbent.
The distance-251 binary identity workflows from R9 passed; that result is
not a physical error guarantee.

## Scope and reproducibility

* SCIENTIA-X: deterministic, fixed-budget non-neural placement search;
  joint exact integer count and calibrated edge-cost objectives.
* AXIOM-GTC: exhaustive small CSS code/basis geometry and categorical
  Walsh-transform posterior. The latter computes the model distribution
  numerically (Float64), not a formal real-arithmetic proof.
* APEDP: independently verifies binary bridge mappings, CSS distance
  claims and exact rational fault-location union certificates.
* MAG-GRAV: three-level coherent-control pulse simulation, drift estimation,
  leakage persistence and illustrative heat accounting.
* AXIOM-LOOP: native compilation, pinned binaries, independent simulator
  comparison, QPU experiment plan and R6 transactional admission controller.

## Geometry and native resource results

The search allocated 2,400,000 fixed proposal iterations and evaluated
706,384 distinct pairs of stabilizer bases in two bounded code families.
These are not trillions of agents or exhaustive searches over all codes.
The rotated [[9,1,3]] family requires max degree four even after the
bounded basis search. The Steane [[7,1,3]] alternative uses fewer code
sites but requires more routing gates. All 12 admitted-to-research native
QPY files passed ideal detector/observable simulation; intermediate dirty
bridge qubits are restored exactly by GF(2) verification.

| Hardware model | ECR count | Physical sites used | Duration X ns |
| --- | ---: | ---: | ---: |
| R9 d3 incumbent | 306 | 17 | 83,043.556 |
| R10 d3 count route | 228 | 17 | 80,035.556 |
| R10 d3 calibrated route | 237 | 17 | 85,866.667 |
| R10 d5 count route | 1,725 | 52 | 266,823.111 |
| R10 d7 count route | 9,268 | 98 | 1,581,169.778 |

The 228-ECR route is 25.49% fewer ECRs, but worse in historical
noise samples. The 237-ECR route is a retained tradeoff with lower
calibrated cost, slightly longer duration, and no global admission.
Distance 5 and 7 compile on the historical connectivity, whereas R9
generic routing timed out; logical failure is around 50% in these
experiments. There is no demonstrated scaling advantage.

A counterfactual direct graph has 24 edges, 12 already present at
the selected sites, and 12 extra couplers. The direct implementation
needs 72 CX gates in the d3 experiment. This is a connectivity
proposal, not a fabricated chip or a demonstrated coupler design.

## Noisy experiments and certificates

The full campaign sampled 409,600 trials, including counterfactual and
logical-CX experiments. Raw exact Fraction certificates are in
evidence/campaign.json.xz. The group probabilities describe the stated
independent-location Pauli model; the verifier checks arithmetic, not
that the device actually follows this model. Realistic historical
profiles have vacuous (1) pair-union upper bounds. The synthetic direct
grid has zero ambiguous single-fault syndromes but still a vacuous
pair bound at the nominal profile. The lookup fallback when matching
is unavailable is the reference decoder for rotated codes and a zero
decoder for Steane and the original live logical panel. See the separate
BP-OSD experiment for a stronger logical computation baseline.

The full categorical posterior holds 2^25 joint detector/logical states
for d3. The 393,216 holdout samples use frozen nominal posterior
decisions with nominal and synthetic 25% Pauli-noise drift. Compared
with the same-circuit reference decoder:

| Architecture | Reference failures | Posterior failures | Samples |
| --- | ---: | ---: | ---: |
| R9 | 57,576 | 55,446 | 131,072 |
| R10 count route | 61,549 | 59,730 | 131,072 |
| R10 calibrated route | 56,482 | 54,501 | 131,072 |

All twelve strata improve relative to the reference decoder on the
32,768-shot panels. This is bounded numerical evidence, not a physical
risk certificate. The independent small Fraction brute-force regression
checks the categorical transform implementation.

The logical-CX panel uses three logical lanes, repeated noisy syndrome
extraction, and a synthetic direct-grid profile. Equivalent words
0102010 (7 logical CX) and 2020 (4) yield 927 vs 684 physical CX, and
68,360 vs 52,556 ns (X). Approximate-independent DEM BP-OSD predictions
are checked against the actual sampled parity; 4,096 shots, zero
invalid decoded syndromes, original 1,236/2,048 block failures and
optimized 1,061/2,048 (14.16% relative reduction). High failure rates
remain; no universal or below-threshold fault tolerance demonstrated.

## Control and physical resource model

The three-level coherent pulse search across 162 candidates uses
3 training and 24 heldout scenarios. The unconstrained 16 ns result
reduces mean modeled infidelity by 73.94% but increases leakage.
The 20 ns constrained pulse lowers mean infidelity by 69.22% and
mean leakage by 37.53%, but slightly worsens worst leakage. Neither
is promoted as a verified physical control improvement. Synthetic
incomplete T1 drift calibration improves heldout relative MAE from
24.42% to 2.57% (32/32 panels). Leakage persistence and cryogenic
heat entries are illustrative, not thermal metrology or budgets.

## Incremental controller

Nine architecture/decoder combinations, two fixed development seeds,
4,096 shots per basis/noise stratum. 18 completed evaluations, each
replayed for verification, zero refusals. Anchored resume repeats zero
completed work. No candidate dominates in every stratum and resource;
R9 is retained (no fresh admission panel triggered). The controller
does not claim general RSI or equal-total-cost superiority: decoder
construction time and memory are not included in its Pareto vector.
The receipt normalizes local source path prefixes; the original local
checkpoint anchor is preserved.

## Research priorities

| Priority | Objective | R10 status |
| --- | --- | --- |
| P0 | Native-connectivity code geometry | Bounded exact search and real native routing; no superior code admitted |
| P0 | Physical gates/routing | 25.49% d3 ECR saving; error tradeoff prevents promotion |
| P0 | Actual device-noise extraction | Historical snapshot and categorical posterior; no live calibration |
| P0 | Hardware mathematical certificates | Exact model-conditioned certificates; realistic risk bound remains 1 |
| P0 | Actual quantum processor | 12,288-shot, six-circuit experiment predeclared; not submitted |
| P1 | Cryogenic control/leakage/drift | Coherent/synthetic models and heat proxy; no physical validation |
| P1 | Physical resources | Native resource census and direct-graph proposal; fabrication constraints outstanding |
| P1 | Noisy fault-tolerant logical computation | Parity-checked modeled CX panel; no below-threshold or universal proof |

The same work covers bounded circuit design, calibration/model fitting,
digital twin, evidence admission, persistent optimization, pulse-control,
connectivity/materials/thermal modeling, certificate checking and
execution preparation. Real device measurements, calibrated correlations,
leakage-aware channels, full EM/circuit/thermal co-simulation,
manufacturing feasibility and general fault-tolerant logical operations
remain open. These cannot be replaced with larger simulated shot counts.

## Reproduce

Use the pinned companion commits in scripts/research-project-pins.txt,
and R9 requirements plus pytest and ldpc==3.0.0. Set PYTHONPATH to this
directory and the four companion import roots. Run:

    python -m unittest -v test_r10
    python topology.py --budget 60000 --out /tmp/topology.json
    python campaign.py --topology evidence/topology.json --out /tmp/campaign.json
    python posterior_panel.py --out /tmp/posterior.json
    python logical_panel.py --out /tmp/logical.json
    python qpu_prepare.py --out /tmp/qpu-plan.json

Topology regeneration writes raw QPY binaries; use separate scratch
checkout to preserve shipped binaries. Large shipped QPY files are XZ
archives, both stored and raw hashes verified by test_r10. Simulator
results are fixed-seed model panels, not exact error-rate measurements.
To start a new controller run use qos-nexus-qec-r6/optimizer/engine.py
with loop_adapter.py and a new checkpoint directory.

For actual hardware, use the predeclared QPU plan, verify current physical
target/calibration and mid-circuit reset availability, and collect raw
counts with provider job identifiers. Do not send credentials, tokens
or actual jobs through GitHub. qpu_prepare.py is a no-submission
preparation/count-analysis tool, and does not authenticate supplied
result provenance.
