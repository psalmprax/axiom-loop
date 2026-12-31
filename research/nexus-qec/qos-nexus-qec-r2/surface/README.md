# NEXUS-QOS-QEC R2: live repeated surface-memory alternative

Campaign 8c9546f7308bdc546fab8f64d4ff56db38243609dcc6e88772b368eb54f54756. The target is joint probability <=1e-8 for ten million logical blocks. This track retains the earlier separate repeated surface-memory noise/decoder contract: independent X and Z data-error mechanisms at 0.1% each round and readout flips 0.1%; ideal gates/reset; d rounds; cardinality-first randomized secondary integer MWPM. Its result is a separate alternative to endpoint-only coding (different temporal/readout semantics), not a direct replacement or Pareto claim for the endpoint campaign. No physical hardware or full gate-level fault-tolerance claim.

| Distance/rounds | Model qubits/logical | Modeled data+syndrome qubits for 10M | Both-basis joint probability upper | Target |
|---:|---:|---:|---:|---|
|17|577|5.77B|2.44912812357890e-7|Fail|
|19|721|7.21B|6.13908231399234e-9|Pass|
|21|881|8.81B|1.5108902902856e-10|Pass|
|23|1057|10.57B|4.00732167268e-12|Pass|

d19 is the smallest admitted among these tested distances, not a proof of minimum possible code. It reaches the stricter target with increased footprint compared with the earlier d13 model (3.37B; original R3 joint upper 0.0003637945117333623, tighter previous NEXUS bound 0.0001679319236893517). The target is a probability, not a percent; d19 corresponds to <6.14e-7 percent.

## Proof
Retain the previously verified graphlike independent edge DEM and randomized-cardinality decoder argument. Any logical failure yields opposite-boundary distinct-edge trail, >=half its edges faulty. For exactly half, independent exchangeable secondary integer costs give conservative tie factor65/128. For a fixed walk length and fault count use rational tilted weights p*t and (1-p)/t, exact terminal untilting and sum over all nonbacktracking walks (overcounts genuine trails). Remaining lengths after K=45 are covered by exact geometric bound from aggregate state mass and maximal continuation weight r<1.

The earlier state scale 10^16 produced a conservative rounding floor too large for 1e-8 aggregate target. This increment uses two radix-10^12 integer limbs representing scale 10^24, exact long division and upward rounding. Scatter sums are bounded by graph degree <=6, each weighted update has at most two incoming fault-count branches per edge state, all operations explicitly checked before int64 overflow, and terminal totals accumulated in arbitrary precision Python integers. The source recomputes opposite-boundary shortest path by independent BFS for every large graph. Same t=30, rounded edge weights at scale10^4, K=45; no statistical optimization, no changes to noise or decoder. Both bases independently executed for d17,19,21,23.

Independent pure Python arbitrary-precision integer recurrence reproduces exactly both finite and infinite-tail sums on d3 and d5, both bases. 1000 independent scalar long divisions test exact two-limb rounding. Two tests pass. Twenty thousand fresh actual d19 memory shots (10k each basis), zero logical failures, nonzero uncorrected 2680/2580; this is separately scoped empirical evidence, not proof of joint 10M target. Actual MAG generic scalable-ledger checker independently verifies model probability sums and qubit footprint only; it does not prove the graph theorem or calibrate hardware.

## Reproduction
Use pinned R2/R3 graph source and Stim1.16/PyMatching2.4/NumPy2.3.5/SciPy dependencies.
    python high_precision_walk.py --distances 17 19 --out final-low.json
    python high_precision_walk.py --distances 21 23 --out final-high.json
    python -m unittest -v test_precision.py
    python finalize.py --root WORKSPACE --out receipt.json

The finalizer binds actual current and prior campaign/receipt hashes, pin-checks original graph implementation, reconstructs exact probability/footprint with independently pinned MAG source. Raw source and receipt hashes are in receipt.json and SHA256SUMS. The producer's source is unchanged during final low/high replay.
