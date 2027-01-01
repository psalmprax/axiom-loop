# R6 conditional composition exact mixed packing

Same R5 conditional terminal basis-readout experiment: independent disjoint optimized native d13 inner blocks and ideal outer quantum codeword preparation, destructive separate X/Z readouts, classical outer decoding, no physical outer check circuit or arbitrary quantum live-state guarantee. No hardware claim.

R5 refined benchmark 11,414,072 inner blocks, 3,846,542,264 modeled inner slots, joint bound 3.916620446446571e-24. Relaxed R5 numerical benchmark 11,409,978 blocks and 3,845,162,586 slots, bound 9.594580921313133e-24.

Extend R5's exact count refinement from four fixed multi-level tiles to all six actual frozen certified tile profiles. Each code matrix/decoder is hash checked. Enumerate every multilevel coefficient vector possible under incumbent bound on cost and risk. At fixed multilevel vector and total count n of single-level tiles, enumerate count of t18, derive the minimum t19 count meeting capacity with t22 remainder: larger t19 count only increases risk at identical cost because t19 per-tile risk is greater than t22. Thus one representative dominates the rest. Integer capacity/risk constraints and incumbent cost prune safely; no numerical decision for exact search. 36 multivectors under strict individual bounds, 24 accepted, 12 refused, 15 canonical single representatives, only one feasible nondominated representative: prior refined counts. This proves plateau in this finite catalogue, not global quantum-code or schedule optimality.

At original user target q≤1e-23 (rather than stricter incumbent q), exact same catalogue admits counts [149,53,0,1,2,1] with 11,409,978 blocks, 3,845,162,586 slots, capacity10,000,008 and joint upper9.445783685099098e-24. Same footprint as prior relaxed numerical profile and 1.55% tighter certificate, but higher risk than R5 refined. Preserve strict incumbent; relaxed candidate is a legitimate lower-footprint separate Pareto choice. Additional numerical recombination of existing code matrices into up to three layers screens 59 profiles /39 frontier; found no candidate within both stricter incumbent risk and footprint. That screen is not proof beyond exact six-profile catalogue.

Adapter exposes deterministic exact risk, integer resources and artifacts. Verification independently replays all source per-layer binomial probability bounds using exact integer term recurrence, checks source matrices and inner circuit/graph receipts, and verifies all selected counts. Both baseline and relaxed candidate independently verified. Strict Pareto optimizer should reject relaxed candidate and record successful plateau. Seeds irrelevant to deterministic exact math; no additional native shots claimed.

Reproduce from workspace root:
    python qos-nexus-qec-r6/composition/search.py
    python qos-nexus-qec-r6/composition/expand.py
    PYTHONPATH=qos-nexus-qec-r6/composition python qos-nexus-qec-r6/composition/test_adapter.py
