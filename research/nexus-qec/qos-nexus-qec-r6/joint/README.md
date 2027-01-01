# R6 cross-track small twisted geometry + joint logical posterior

This combines the actual R6 Geometry(10,1,3) lattice with a new two-observable extension of the R6 exact sparse decoder. It compares two encoded terminal memory lanes for 8 repeated native-X reset/readout extraction rounds, separate X and Z terminal bases and equally weighted physical categorical p=.001/.005. Same scope for two planar distance-3 memories vs twisted distance-3 geometry. Both have graphlike distance3 under the explicit modeled circuits. The previously evaluated twisted distance5 has 208 detectors and 2 logical observables: it is **not admitted** by this 127-bit combined-signature kernel. No transfer claim to it, hardware or extremely small logical-error rates.

Physical fault signature = (detector parity, two-bit logical parity). Four logical states are evaluated over all distinct-location combinations of order0..3, including physical alternatives with zero signature. This extends the exact group-algebra identity rather than separately optimizing two marginal lanes. The joint MAP selects the most probable pair under the truncated distribution, lexicographic on ties, correlated PyMatching fallback when all four masses vanish. Since full physical noise samples include higher fault orders, this is a finite empirical comparison, not full-order posterior certification. The same coefficient equations and sparse exact fused integer calculation are used for each logical state. For p=.001 the integer denominator is14985, for p=.005 it is2985; physical alternatives have weights15/m, where m is categorical domain size. Coordinates and all logical bits are checked independently by at least64 direct deterministic fault injections per actual circuit.

400,000 distinct two-lane block-shots across the two geometries, two independently seeded panels each. Each seed has 100,000 block-shots (25k per basis/noise stratum); two planar physical blocks sampled independently for each block-shot. The correlated, order2 and order3 decoders use the identical syndrome and observed parity arrays within each circuit/seed. The rerun binds final source; duplicate replay not counted as new samples.

|Geometry / decoder|Failures / 200k|Physical qubits / 2 lanes|
|---|---:|---:|
|Planar/correlated|12,975|34|
|Planar/order3|11,809|34|
|Twisted/correlated|8,639|20|
|Twisted/joint order3|7,943|20|

Twisted joint-order3 improves measured error count by 8.06% over same-geometry correlated matching, 32.74% over planar order3, 38.78% over planar correlated. Physical qubits decline41.18%, two-qubit locations384→320, modeled idle locations446→70 at equal40 ticks. All eight twisted seed/basis/noise strata improve measured errors versus same-shot correlated matching. Classical query overhead increases, not a universal Pareto gain; benchmark records full per-stage nanoseconds, posterior sparse probes and distinct syndrome work. These are bounded research candidates, not a production decoder or physical machine.

Reproduce:

    python qos-nexus-qec-r6/joint/adapter.py
    python -m unittest discover -s qos-nexus-qec-r6/joint -p test_joint.py

The optimizer adapter exposes baseline_config, generate, evaluate, verify, source_paths. Resources include physical counters and explicit additional posterior sparse probe and query counters, both zero for pure correlated deployment; timings are separate, and this proxy does not claim measurement of all classical work. The comparative study computes all three predictions regardless of selected adapter objective to preserve paired evidence. Independent tests use a distinct-location dynamic polynomial with four logical states at 4,7,70,124 detector widths (and 1-observable control), joint MAP versus marginal control, actual 80-detector noisy geometry, and 208-detector d5 rejection. No observed logical labels enter the decoder input or dispatch.
