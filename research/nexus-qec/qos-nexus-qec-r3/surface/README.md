# NEXUS-QOS-QEC R3 repeated phenomenological surface-memory alternative

Campaign c4fcff248e1556737a49b9c2fec4b21dc46d56c57b142f15199d270af68b3339. Target joint probability <=1e-13 for ten million logical blocks, using unchanged separate live repeated surface-memory noise/decoder contract: independent X and Z data-error mechanisms at 0.1% each round and readout flips 0.1%; ideal gates/reset; d rounds; cardinality-first randomized secondary integer MWPM. This is a separate alternative to endpoint-only coding (different temporal/readout semantics), not a direct replacement or Pareto claim for the endpoint campaign. No physical hardware or full gate-level fault-tolerance claim.

| Distance/rounds | Model qubits/logical | Modeled data+syndrome qubits for 10M | Both-basis joint probability upper |
|---:|---:|---:|---:|
|25|1249|12.49B|8.7031458014313633e-14|
|27|1457|14.57B|2.0551128639895216e-15|
|29|1681|16.81B|4.8121860847452980e-17|

All three pass; d25 is the smallest among these tested distances, not a proof of minimum possible code. d25 corresponds to 8.703e-12 percent. It reaches the stricter target with increased footprint compared with prior same-contract R2 d19, 7.21B and joint upper 6.139e-9. No cross-contract substitution.

## Proof
Retain the previously verified graphlike independent edge DEM and randomized-cardinality decoder argument. Any logical failure yields opposite-boundary distinct-edge trail, >=half its edges faulty. For exactly half, independent exchangeable secondary integer costs give conservative tie factor65/128. For a fixed walk length and fault count use rational tilted weights p*t and (1-p)/t with t=30, exact terminal untilting and sum over all nonbacktracking walks (overcounts genuine trails). Remaining lengths after K=55 are covered by exact geometric bound from aggregate state mass and maximal continuation weight r<1.

R2 used state scale 10^24. R3 uses three radix-10^12 integer limbs representing scale10^36. Exact long division and upward rounding across all limbs, scatter sums bounded by graph degree <=6, each weighted update at most two incoming fault-count branches per edge, integer overflow explicitly checked, terminal totals accumulated in arbitrary precision Python integers. The source recomputes opposite-boundary shortest path by independent BFS for every large graph. The finalizer also checks actual generated physical qubit counts in both bases. Both bases independently executed for d25,27,29. No statistical optimization or decoder/noise changes.

Independent pure Python arbitrary-precision integer recurrence reproduces exactly both finite and infinite-tail sums on d3 and d5, both bases. 1000 independent scalar long divisions test exact three-limb rounding. Two tests pass. No fresh native shots in this increment. Historical d19 shots remain separate; no claim that sparse modeled error bound proves actual physical execution, or that zero observed failures establishes the target.

## Reproduction
Use pinned R2/R3 graph source and Stim1.16/PyMatching2.4/NumPy2.3.5/SciPy dependencies.
    python triple_precision_walk.py --distances 25 --out d25.json
    python triple_precision_walk.py --distances 27 --out d27.json
    python triple_precision_walk.py --distances 29 --out d29.json
    python -m unittest -v test_precision.py
    python finalize.py --root WORKSPACE --campaign WORKSPACE/qos-nexus-qec-r3/campaign.json --out receipt.json

Set PYTHONPATH to the frozen-r2 source and installed dependencies. The finalizer binds actual current and prior campaign/receipt hashes, pin-checks original graph implementation, reconstructs exact probability/footprint independently from rows and actual graph generators. Raw source and receipt hashes are in receipt.json and SHA256SUMS. No endpoint, full physical QEC or real hardware claim.
