# R6 native Bell seam optimization adapter

Retain the sealed R5 two-patch transversal Bell circuit at native RX/MRX, separate X/Z readouts, repeated d syndrome rounds before and after the CNOT. Full categorical physical p=.001 per gate, idle per TICK, reset/readout. Native X reset/readout and corresponding-patch two-qubit coupling conditional. No extreme-tail joint or hardware claim.

A seam tick contains transversal CNOTs between matching data wires. Previous tick consists of MR/MRX on disjoint ancilla wires and classical detector declarations. Merge these ticks, preserving the original noiseless non-clock operation sequence. Then search four mutually exclusive modes: fused only, early (eligible transversal pairs moved one tick earlier to the last pre-extraction CX layer), late (eligible pairs moved to the first post-extraction CX layer), both. A move crosses only operations on disjoint qubits; detector instructions act on already recorded classical bits. The compiler verifies no duplicate active wire in any tick, same ordered non-CX instructions and full CNOT multiset, exact detector/observable/measurement counts and noiseless Stim detector semantics. d3 three early and three late pairs, all nine merged/scheduled exactly once.

All four candidates reduce d3 ticks31→30, idle physical locations346→312, CX297 unchanged. At d5 ticks51→50, idle1218→1120, CX1625 unchanged. Physical qubits remain34/98 respectively. Changes concern physical location count, not measured hardware time. No universal hook or error reduction claim.

The adapter exposes baseline_config, generate, evaluate, verify, source_paths, with fixed d3 for shared optimizer. Each evaluation takes 50,000 fresh samples per basis, same seed arm conventions, and the same exact single-signature plus correlated matching hybrid as R5 (unsupported d5 hyperedges omitted only from approximate matching fallback, not physical simulation). Verification checks structural replay, each output hash, independent complete Pauli fault histogram against Stim explanations, and actual deterministic seeded simulation and prediction hashes. The independent verification replays samples; these are not additional unique shots.

Independent d5 transfer holdout, predeclared modes, seed202701030799 (Z+1), 100,000 modeled shots per mode:

|Mode|Failures|
|---|---:|
|baseline|47|
|fused|43|
|early|55|
|late|33|
|both|37|

All verifier replays passed; tampered error count, resource count and artifact hash refused. Late shows the strongest point estimate at d5; early loses despite structural savings. No statistical certainty inferred from these low counts. Candidate selection on d3 is separately coordinated, not inferred from heldout d5.

From workspace root:
    PYTHONPATH=qos-nexus-qec-r6/extraction python qos-nexus-qec-r6/extraction/holdout.py

All actual circuit files, detail and result receipts, adapter source, and independent negative controls retained. R5 sealed sources unchanged.
