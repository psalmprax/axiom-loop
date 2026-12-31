# R3 circuit-level certificate tightening (separate from endpoint)

The R2 circuit-level model, projected stabilizer detectors, integer matching
weights and physical gate/idle/reset/readout noise probabilities are unchanged.
This track derives a tighter rigorous upper, NOT a certification of the
1e-13 joint target at 10M logical memories. No endpoint-to-live-circuit
equivalence, hardware or arbitrary quantum computation claim.

## Mathematical improvement

Each physical location independently selects a categorical Pauli outcome,
which projects to at most one graph edge or zero (verified against the
frozen R2 actual circuit graph). Retain per-location exact probabilities
p_ie in units 1/15000 instead of only marginal sum q_e. Indicators of a
single one-hot location are negatively associated: increasing functions
on disjoint coordinate sets have nonpositive covariance, since their
nonzero increments cannot occur simultaneously. Independent unions retain
negative association by conditioning and applying the same inequality
to the conditional expectations. Increasing functions on disjoint
coordinate groups retain it; hence edge occupancy OR indicators are NA.

For a simple minimum-weight decoding witness path, parity indicators
are bounded by occupancies J_e. R2's rational Markov base b=101/100 and
fixed positive weight w_e give the path moment. Partition the path into
consecutive disjoint edge pairs (with last singleton if odd length).
Negative association bounds the product of their increasing occupancy
functions by product of pair expectations. For pair (e,f), compute
exactly A_e=product_i(1-p_ie), A_f and A_ef=product_i(1-p_ie-p_if).
Occupancy marginal r_e=1-A_e and joint j=1-A_e-A_f+A_ef.

The exact pair Markov factor is

  b^(-w_e-w_f)*[1 + x*r_e + y*r_f + x*y*j],
  x=b^(2*w_e)-1, y=b^(2*w_f)-1.

It is at most the product of single moments. Every simple path has
disjoint edge groups. Overcount all nonbacktracking walks using alternating
pending-odd and complete-even states; repeated-edge walks add extra
positive terms only. Upward integer rounding in scales 1e-9,1e-18 and
1e-30. Non-overlap pairs factor; shared-location pair correction is exact.
Tail bounded using single-factor dominance. Tighten further with 16-step
exact nonbacktracking norms r_j; future tail factor is sum_{j=1..16}r_j
divided by (1-r_16). Using dominating R2 singles for these norms is safe.
Independent direct categorical occupancy-state DP and exhaustive short
walks verify the implementation for both d3 bases.

## Results

| Distance/basis | R2 upper | R3 upper |
|---|---:|---:|
| d13 X | 0.010979068860243238 | 0.010554354523246894 |
| d13 Z | 0.010929566182166044 | 0.010506541155783282 |
| d31 X | 0.00006309360834472372 | 0.00005334174700436494 |

d31 X is 15.46% tighter, same 1,921 physical qubits/logical and same
decoder. All still give a capped 10M union bound of 1, far from the
1e-13 target. These are conservative upper bounds, not impossibility
results or guaranteed actual failure rates.

Actual fresh d31 X decoder circuit-noise experiment: 10,000 independent
shots, zero observed errors, same graph/circuit. The finite one-sided
upper is 0.0438107% at alpha .0125, not a 10M joint guarantee.
Four test groups pass, including exact short walks, all frozen bound
comparisons and tampered prior graph refusal.

## Reproduction

Pinned prior R1/R2 source and graph files required. Stim1.16.0,
PyMatching2.4.0, NumPy/SciPy. From this directory:

    python pair_bound.py --basis x --distance 3 --prior ../../qos-nexus-qec-r2/circuit/graph-x3.json --out pair-x3.json
    python pair_bound.py --basis x --distance 13 --prior ../../qos-nexus-qec-r2/circuit/graph-x13.json --out pair-x13.json
    python pair_bound.py --basis z --distance 13 --prior ../../qos-nexus-qec-r2/circuit/graph-z13.json --out pair-z13.json
    python pair_bound.py --basis x --distance 31 --prior ../../qos-nexus-qec-r2/circuit/graph-x31.json --out pair-x31.json
    python tighten_tail.py pair-x13.json ../../qos-nexus-qec-r2/circuit/graph-x13.json --out tight-x13.json
    python tighten_tail.py pair-z13.json ../../qos-nexus-qec-r2/circuit/graph-z13.json --out tight-z13.json
    python tighten_tail.py pair-x31.json ../../qos-nexus-qec-r2/circuit/graph-x31.json --out tight-x31.json
    python ../../qos-nexus-qec-r2/circuit/projected_decoder.py ../../qos-nexus-qec-r2/circuit/graph-x31.json --shots 10000 --out decoder-x31.json
    python test_pair_bound.py
