# R5 logical Bell preparation / transversal CNOT

This is a finite two-patch circuit-level experiment, not a 10M-logical gate certificate. The native transversal CNOT assumes physical corresponding-data-qubit couplings between the two patches; the layout is not a nearest-neighbor planar lattice-surgery implementation. Native X reset/readout arm additionally assumes RX/MRX native primitives at the same reset/readout rates as R/MR. Noise is R4's categorical p=.001 per physical gate (one-/two-qubit depolarization), reset/readout flips and idle depolarization per TICK. No hardware evidence.

Construct exactly two rotated surface patches at d3 or d5. Prepare logical + control, 0 target, d repeated extraction rounds before and after the transversal data CNOT. Correct the temporal stabilizer relations across that gate: control X check after equals XOR of prior checks on both patches; target Z likewise; target X and control Z unchanged. Both patches then measure X or Z independently in separate experiments and compute joint XX or ZZ logical correlation. Explicit detector record indices include transformed pre-gate syndromes; no hidden syndrome or label input.

The actual transversal layer's signed logical Pauli conjugation is verified independently as Xc→XcXt, Xt→Xt, Zc→Zc, Zt→ZcZt at both distances. 16,384 raw noiseless measurements across eight arms showed zero parity failures, with each individual logical marginal balanced. Stim exact detector semantics reject omitted CNOT and unchanged old temporal syndrome rule in both bases (four negative controls).

## Full physical single-fault census

Independent backward integer-mask Pauli propagation includes every physical alternative at every categorical location, including zero signatures. The nonzero signature multiplicity histogram exactly agrees with Stim fault explanations across 153,704 alternatives in eight arms. No opposite-logical-label collision occurs for an identical syndrome, so every single-location Pauli alternative is corrected by deterministic exact syndrome lookup. This is finite single-fault protection, not arbitrary fault tolerance. Plain correlated matching has single-fault failures at d3 (10/6 X, 22/19 Z baseline/direct respectively).

Multi-patch faults may produce up to 8 detectors. Strict graphlike DEM decomposition succeeds at d3 but fails at d5. At d5 the approximate matched fallback explicitly excludes 156 unsupported hyperedge instructions in each arm (their probability sum ~.069 baseline or ~.053 direct, not event probability). All physical faults remain in actual circuit simulation and exact lookup. Fallback is correlated graphlike PyMatching, not exact ML hypergraph decoding. Graphlike distance (ignoring unsupported hyperedges) equals d; this is not full hypergraph distance. No claim of multi-fault exhaustiveness.

## Results

 Fresh 100,000-shot panel per distance/basis/arm, exact single-signature lookup overriding correlated matching when applicable:

|Distance|X baseline→native failures|Z baseline→native failures|
|---:|---:|---:|
|3|676→350|776→407|
|5|117→52|121→43|

Prior hybrid panel (different seed): d3 X665→329, Z733→403; d5 X115→53, Z109→43. Initial plain-matching d3 panel shares seeds with prior hybrid (for direct decoder comparison); not additional unique shots. Total fresh plus prior panels = 1.6M unique modeled noisy shots. Neither small measured failure rates nor zero single faults proves extreme 10M target.

At d5 the two-patch footprint is 98 data+syndrome qubits, 71→51 ticks, 480→0 H, 2698→1218 idle locations and 1625 CX unchanged (including 25 transversal CNOTs), reset/readout 578/530 unchanged. No planar routing or interpatch long-range communication costs charged.

## Replay

Set PYTHONPATH to qos-nexus-qec-r5/extraction:qos-nexus-qec-r4/circuit:qos-nexus-qec-r2/circuit:qos-nexus-qec-r3/surface/deps and MPLCONFIGDIR=/tmp/mpl-r5. Run from workspace root:

    python qos-nexus-qec-r5/gate/bell.py --out qos-nexus-qec-r5/gate/run2.json --shots 100000 --seed-base 20270104110000
    python qos-nexus-qec-r5/gate/bell.py --out qos-nexus-qec-r5/gate/fresh.json --shots 100000 --seed-base 20270104250000
    python qos-nexus-qec-r5/gate/semantic.py > qos-nexus-qec-r5/gate/semantic.json
    python qos-nexus-qec-r5/gate/independent.py > qos-nexus-qec-r5/gate/independent.json

The earlier plain matcher refused d5 decomposition, retained in run.log. No external TQEC or experimental comparator was executed; its official synthetic CNOT example is a future same-contract comparator (https://tqec.github.io/tqec/auto_examples/cnot.html).
