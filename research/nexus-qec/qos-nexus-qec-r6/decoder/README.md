# R6 exact fused order-three decoder kernel

This is a lossless **runtime** candidate for the existing R5 physical categorical truncated posterior. It does not extend maximum fault order, improve a logical-error estimate, or claim physical-device fault tolerance. Native C++ code implements the same exact distinct-location XOR-convolution coefficients, with no learned ranker or label-dependent dispatch.

For group algebra A=Σf_i, B=Σf_i², C=Σf_i³, define F=3(A²−B). For q with set bit h, split A=A0+A1 and B=B0+B1 by h. Then:

    6E3(q) = Σ_{a∈A1}A(a)[F(q⊕a)−2A1²(q⊕a)]
             −3Σ_{b∈B1}B(b)A(q⊕b)+2C(q).

This follows from the R5 parity split A³(q)=3(A1 A²)(q)−2(A1³)(q) and AB(q)=(A1 B0)(q)+(A0 B1)(q). For q=0 use the full convolution of A against F/3−2B, plus 2C(q). The E2 coefficient is F/6. All masses remain exact integers (128-bit keys and signed 128-bit arithmetic).

Self-convolution uses unordered pairs: diagonal contributions at XOR key zero occur once; unequal pairs occur twice. The direct flat power-of-two table stores explicit occupancy and full keys, so collisions cannot merge distinct keys. Global and per-bit self-convolutions are constructed directly in flat storage, not built in a node-allocated map and copied. Exact support pruning remains unchanged. This computes the same coefficient rather than exploring fewer possible physical faults.

The benchmark freezes three circuit scopes: d5 stressed Z memory (same R5 gate/idle/reset/readout odds), plus actual native-basis d3 transversal Bell X and Z parity under p=.001 per physical categorical location. Each of two seeds contributes 40k shots per circuit (240k matched shots total). Logical labels are used only after prediction. All mass-row and prediction digests equal R5 fast. Per-seed empirical failures unchanged, 463/120000 and 408/120000. Sparse probes reduced ~25%; the specifically counted global and bit-conditioned square pair products reduced ~49.9%; common local f²/f³ and catalogue work excluded from pair-product count. End-to-end measured inference (catalogue, grouping, correlated baseline/fallback, exact mass query, classification; excludes sampler generation and one-time C++ compilation) accelerated 2.26× and 2.36× locally. No new accuracy gain. Timing is not a universal bound and includes OS/runtime variability.

The API limits to one observable and 1..126 detector bits, known supported Stim noise/gates and odds k/999 k=1..4. Candidate C++ refuses catalogues beyond 2000 distinct signature keys. The candidate is admitted only within this scope; unsupported circuits should remain on existing admitted baseline. Raw C++ executable is internal to the checked Python catalogue path, not an unrestricted parser for adversarial external input.

Run:

    python qos-nexus-qec-r6/decoder/adapter.py
    python -m unittest discover -s qos-nexus-qec-r6/decoder -p test_decoder.py

The adapter exposes baseline_config, generate, evaluate, verify, source_paths, and decode_circuit. Verification reruns the same pinned candidate and independently reconstructs the exact old R5 sparse posterior on every fresh held-out syndrome, comparing mass and prediction hashes. The scheduler uses deterministic operation counts, not noisy wall-clock timing, for exact Pareto admission. Wall times remain in receipts. Source hashes are stored per run; replay against changed source refuses. The 3 tests include six toy detector widths (1,3,6,9,65,125) with distinct-location dynamic polynomial independent of the power-sum identity, an actual d3 circuit API test, and artifact hash tamper refusal.
