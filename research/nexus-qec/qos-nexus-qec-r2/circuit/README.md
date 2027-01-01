# R2 circuit-level projected graph certificate — not target admission

Campaign 8c9546f7308bdc546fab8f64d4ff56db38243609dcc6e88772b368eb54f54756.
The target is 1e-8 joint for 10M logical memories, or 5e-16 per memory
per basis under a separate X/Z union. This rigorous bound is for a
distinct circuit-noise model and does not meet the target. It is not
the ideal endpoint certificate or full correlated matching decoder.

## Exact physical projection

Use actual R1 circuit noise: p=1/1000 independent gate-local categorical
depolarization, explicit per-TICK idle depolarization, reset/readout flips.
Retain only checks whose XY coordinates appear at the initial memory
boundary. Backward sparse Pauli propagation through actual H, CX, reset,
measurement, and record masks enumerates every location's categorical
alternatives and projected logical/syndrome signatures. Domains have
1,3,15 equiprobable alternatives. Exact edge q numerators sum their
probabilities in units 1/15000. Every physical location contributes at
most one projected edge or zero, and every logical flip has one endpoint
at a logical boundary. No floating DEM probability grouping establishes q.
Independent exhaustive Stim location explanation cross-checks match every
edge and exact numerator at d3/d13, both bases (d5 in tests).
Sparse construction scales to d31 without large explanation objects.

## Bound proof

For edge e, parity I_e is at most occupancy J_e. For a distinct edge
set S, all-occupied means each edge has a physical source location;
one location selects at most one edge, so witnessing assignments
are injective. Union-bound over injections, independence of locations,
then relax injectivity: E product(J_e) <= product(q_e), where q_e is
the sum of probabilities of locations projecting to e. This handles
mutually exclusive assignments rather than assuming independent
decomposed DEM edges.

With specified positive integer edge weights w_e, a minimum-weight
recovery differs from actual fault chain in cycles and boundary paths.
A logical failure implies a simple path P between opposite logical
boundary leaves. Flipping P preserves syndrome and cannot reduce
the recovery cost, so sum over P of w_e*(2I_e-1) >= 0. Rational Markov
with b=101/100 bounds this path event by product of
[(1-q_e)*b^(-w_e) + q_e*b^(w_e)]. Exact factors rounded upward
in units1e-9; decoder weights selected near optimum but proof verifies
actual rational factor. Count all nonbacktracking walks starting at
label1 boundary and ending label0, an overcount of simple paths.
Finite DP upward rounding units1e-30; certified row contraction r<1;
tail after K steps bounded by frontier mass*r/(1-r). Exact rational
sums retained. This mathematical guarantee is for the specified
minimum-weight decoder and projected categorical model. Implementation
uses PyMatching integer weights; no general decoder optimality claim.

## Results

| Distance/basis | Physical qubits/logical | Certified per-memory upper |
|---|---:|---:|
| d13 X | 337 | 0.010979068860243238 |
| d13 Z | 337 | 0.010929566182166044 |
| d31 X | 1,921 | 0.00006309360834472372 |

All 10M one-basis union bounds cap at 1. This bound is conservative and
loose, not a lower bound or physical impossibility result. d31 projection
is generated directly from actual circuit and rational bound checked;
independent exhaustive explanation comparison was only done at smaller
distances. Merely allocating 19.21B modeled physical qubits for d31 at
10M logical width does not certify target.

Actual projected weighted decoder: 200k fresh d3 shots in each basis,
517 X /493 Z failures; d13 20k each, zero observed errors. All1,694 exact
single alternatives corrected by projected d3 decoder, with all1,425,871
distinct-location pairs checked per basis. d3 projected decoder is not
promoted over the prior full categorical decoder. Six unit test groups
passed, including rational factor mutation rejection, exact d13 bound
replay and independent projection checks. No target admission or joint
hardware guarantee is inferred from sampling.

## Reproduce

Sibling R1 source and census receipts required, Stim1.16.0,
PyMatching2.4.0, NumPy2.3.5. Run from this directory:

    python projected_bound.py --basis x --distance 3 --check --out graph-x3.json
    python projected_bound.py --basis z --distance 3 --check --out graph-z3.json
    python projected_bound.py --basis x --distance 13 --check --out graph-x13.json
    python projected_bound.py --basis z --distance 13 --check --out graph-z13.json
    python projected_bound.py --basis x --distance 31 --out graph-x31.json
    python fixed_bound.py graph-x13.json --out bound-x13.json
    python fixed_bound.py graph-z13.json --out bound-z13.json
    python fixed_bound.py graph-x31.json --out bound-x31.json
    python projected_decoder.py graph-x3.json --shots 200000 --out decoder-x3.json
    python projected_decoder.py graph-z3.json --shots 200000 --out decoder-z3.json
    python projected_decoder.py graph-x13.json --shots 20000 --out decoder-x13.json
    python projected_decoder.py graph-z13.json --shots 20000 --out decoder-z13.json
    python -m pytest -q test_projected.py
