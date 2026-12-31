# NEXUS-QOS-QEC: geodesic fault-sequence proof

Campaign 6fa10691fe752b40795db1d7ead602083f68a7482a00b4fe6475e68b9015d116, frozen R3 exact joint-bound baselines. Same independent phenomenological rotated-surface memory model (p=0.1% each X/Z data fault mechanism and readout; ideal gates and reset, d rounds). The same cardinality-first randomized integer-weight matching decoder from R2/R3 is used; bound averages over independent secondary tie weights. No new physical hardware, arbitrary gate, correlated-noise or full circuit-level fault-tolerance claim.

| Logical width | d | R3 bound (%) | New bound (%) | Model physical data+syndrome positions |
|---:|---:|---:|---:|---:|
|100,000|11|0.0127555059672|0.00677845198725031|24,100,000|
|10,000,000|13|0.0363794511733|0.0167931923689352|3,370,000,000|

Conservative joint-basis upper falls ~46.86% and ~53.84%, respectively. This is a tighter mathematical certificate, not a smaller observed physical error rate or changed code footprint. d9 at 100k fails admission (0.2629808673%); d11 at 10M fails (0.6778451987%). No smaller code distance is admitted by this proof.

## Geometry theorem and new count

The frozen graph has detector nodes plus distinct boundary leaves with logical label0/1 and internal edges label0. A faulty edge set E and minimum-cardinality correction C have identical detector boundary. If their logical parity differs, even-degree internal symmetric-difference components contain a path P joining opposite-label boundary leaves. Choose a vertex-simple such path. Toggling P in C produces another valid correction, so |C intersect P| ≤ |E intersect P|. Write the ordered edges in E intersect P as the fault sequence F, length k, and call gaps between them correction-only connectors.

Every non-empty contiguous C-only segment of P is geodesic. Otherwise remove the C-segment and add a strictly shorter path between its endpoints; symmetric difference has the same detector boundary and strictly smaller cardinality, contradicting minimum correction. An internal connector may also be replaced by two boundary paths, so its graph distance is ≤sum of endpoint nearest-boundary distances. The prefix/suffix must be shortest to their own boundary type AND to any boundary (the decoder minimizes detector syndrome correction independent of logical parity). Single-edge boundary faults are handled separately. Every genuine path is represented by its distinct oriented fault edges and shortest connector distances; total connector cost ≤k. There is no need to count all the possible geodesic connector realizations, because probability of containing a given fault sequence is bounded by the product of its distinct physical graph-edge probabilities. Edge parity probability is exactly reconstructed from the frozen DEM; use conservative m/1000 for m independent constituent mechanisms.

A dynamic program over detector endpoints, number of faults, total connector distance and uniqueness category counts all ordered sequences of fault edges with these geodesic constraints. Repeated edges and infeasible globally intersecting connectors are allowed only as artificial nonnegative overcount terms; the true distinct-edge sequences are a subset and each genuine term has correct upper weight. Each possible prefix/suffix is counted once per source/target and distance class. Internal connector distances are found by bounded BFS over detectors only, and geodesic multiplicity is capped at two. No multiplicity factor is needed for non-unique connectors; their probability is already bounded by presence of all fault edges, without requiring any particular correction or randomness.

If and only if all connector segments have unique shortest realizations, and total connector cost equals k, the correction subset for a genuine witness is uniquely determined by the oriented fault sequence. Both fault and correction sets have k distinct, disjoint edges. Since each secondary integer jitter is independent and uniform over64 choices, exchange symmetry and conditional equality probability ≤1/64 bound the failure tie event by 65/128. For nonunique connectors, the existence of multiple possible corrections invalidates that tie discount, so their upper remains full. Strict-majority fault witnesses remain full. This discount is conditional on the fixed fault sequence and independent of physical error draws.

DP arithmetic uses exact outward fixed-point integer division by 1000, state scale 10^18 and checked int64 matrices. No overlapping-event independence beyond the physical independent edge model is assumed. The independent frozen R3 nonbacktracking walk bound is split into counts k (zero-change numerical equivalence tested); every per-count upper is valid. For counts k≤9 use the minimum of the two bounds. For k>9 include the original counted walk bound. All path lengths >31 remain covered by the original exact rational nonbacktracking geometric tail. Per-count and tail minimum over the fixed t-grid is valid as each bound independently upper-bounds the same event. Finally sum across separate X/Z circuits and multiply by N logical blocks (union bound).

## Independent review and exact code tests
- NetworkX independently enumerates every allowed oriented fault sequence up to3 on both distance3 graphs with exact fractions, and verifies both collapsed and unique-category DP equal that exact total.
- Actual randomized-integer weighted PyMatching decoder, all 3,306 d3 two-fault patterns, 188 failing witnesses: independent NetworkX extraction verified fault majority, nearest-compatible boundary distances and internal geodesic connector equalities. These are adverse controls; not a new whole-width native shot result.
- By-fault-count path DP partitions exactly the frozen R3 total including infinite tail on both d3 bases.
- Actual MAG-GRAV generic exact sparse ledger (pinned stage 5db5b2c) independently checks the new outward-rounded probability sum, unchanged model footprint, frozen baseline, budget and unit conversion. A deliberately mistaken percent-as-probability conversion receives exact inconsistency certificate. MAG validates arithmetic and scope, not the geodesic theorem.
- All three independent tests pass. R3/R2 historical d13 native replay is reused, no new 10M hardware or raw whole-width noise shots.

## Reproduction
Use pinned R2/R3 proof source and dependencies (Stim1.16, PyMatching2.4, NumPy2.3.5, SciPy, NetworkX), and pinned MAG checkout for the generic ledger.

    python combined.py --campaign campaign.json --out unique-combined-receipt.json
    python -m unittest -v test_sequence.py
    python metrology.py --campaign campaign.json --receipt unique-combined-receipt.json --mag PATH_TO_PINNED_MAG --out mag-receipt.json

Set PYTHONPATH to the frozen-r2 source directory plus dependency installation and this directory. The frozen source hashes are checked by combined.py. No code change to decoder or unmodeled deployment promise.
