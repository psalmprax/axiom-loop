# R5 rigorous repeated-extraction circuit bound

R5 is separate from the ideal endpoint and concatenation proposals. It analyzes the actual Stim circuit and its specified projected integer-weight matching decoder under independent physical-location categorical faults of probability .001 per gate, reset, readout and idle TICK. Correlated Pauli faults *within each physical two-qubit gate* are retained as mutually exclusive alternatives; interlocation correlations, leakage and coherent noise are outside scope.

## Native bound algorithm
The prior R4 exact four-edge block recurrence excluded both triangles (intersection restored exactly) and quadrangles. R5 ports that unchanged integer recurrence to C++ with GMP arbitrary precision, using (S=10^9), (A=10^{40}), exact upward division and negative-mass checks. Python generates all actual directed graph cycles and exact edge/pair moment factors. The exact d13 X finite sum, tail and final bound match the R4 Python result bit for bit. Native full block enables previously interrupted d31 proof.

A second native variant tracks ordered adjacent arc pairs ((i,j)), storing the rounded mass of all paths ending there. When extending to ((j,k)), remove the unique predecessor (i) that would close a triangle (i,j,k), then apply the same paired factor at even transitions; odd transition is unweighted. This excludes every triangle, including those crossing original block boundaries. Every simple witness remains included. At every complete four-edge block subtract quadrangle (i,j,k,l) contributions using the actual rounded pair state ((i,j)) at the block midpoint multiplied by the final pair factor ((k,l)), before the final upward division. Quadrangles are disjoint from triangle closures within that block. Cross-block quadrangles are not excluded. Sums and tail remain conservative and exact. Two independent six-edge direct occupancy-state and walk census tests verify each native variant, and prior-graph tampering is refused. No new physical error-rate estimate follows from a tighter proof on the same circuit.

## Native-X extraction
The optimized actual repeated extraction circuit comes from the separately owned, source-bound `../extraction/schedule.py::optimized_circuit` (non-alternating schedule). The implementation removes Hadamards and their TICK layers by assuming physical RX/MRX are natively available at the same reset/readout flip rate as R/MR; it does not assume noiseless gates or idle locations. This changes categorical location populations and hence the exact graph probabilities and integer MWPM weights. Graph topology and records are regenerated from each actual circuit, never relabelled from prior results. The actual noiseless circuit must have deterministic detector/observable model; the graph's shortest opposite-boundary path is independently checked to be at least distance d. Per-memory certificates refer only to this new projected decoder and circuit model.

The independently recomputed Stim physical fault explanation audit compares entire per-location category distributions, not merely aggregate edges, wherever recorded. Source-provenance hashes and graph receipts bind the model. The same proof applies to the actual optimized graph; no extrapolation from d13 to d31 is used.

## Reproduction
Dependencies: Python, Stim 1.16.0, numpy 2.3.5, GMP C++ development libraries (g++ -O3 -std=c++17 -shared -fPIC), and extraction's pinned scipy/pymatching support.
```
python native_bound.py --basis x --distance 31 --steps 256 --prior ../../qos-nexus-qec-r2/circuit/graph-x31.json --out native-x31.json
PYTHONPATH=../extraction:../../qos-nexus-qec-r2/circuit python native_bound.py --basis z --distance 31 --steps 256 --optimized --graph-out optimized-graph-z31.json --out optimized-z31.json
python test_native_bound.py
python test_global_bound.py
PYTHONPATH=../extraction:../../qos-nexus-qec-r2/circuit python check_optimized.py
```
For a 1e-23 two-basis union target over 10M logical memories the per-basis per-memory ceiling is 5e-31. The actual d31 optimized two-axis union bound is approximately 0.01576042765 (1.57604%) at 19.21B modeled physical wires, an improved bound but not target admission. No real device, arbitrary quantum computation, active concatenation bridge, or general fault-tolerant logical-gate claim is made.

At d31, independent deterministic physical Pauli insertion checked two actual locations in each categorical domain (1, 3, 15) per basis: 38 alternatives and 76 repeated sampled lanes per basis, all exact projected profiles match. The historical JSON key `signed_independent_repeats` refers to deterministic repeated binary detector/observable samples, not a phase-state fidelity measurement. This is a spot audit, not a full d31 physical fault census.

## Frozen distance-41 result
Both actual optimized axes were completed at K=128 with the exact positive 16-step norm tail:
- X bound 1.7676838599114354e-12 per memory.
- Z bound 1.7671059067337789e-12 per memory.
- Sum over two destructive basis profiles and 10M logical memories, without an across-memory independence assumption: 3.534789766645214e-5 = **0.003534789766645214%**.
- 3,361 modeled physical wires per logical memory, 33.61 billion for 10 million. This is a contracted model footprint, not simulated hardware at that physical scale.
- This certified modeled circuit-memory union bound beats the earlier 0.05% target by about 14.14×, but remains far above the current 1e-23 target. No concatenated active logical gates are certified.
- X topology has the same 201,721 projected edges as the freshly generated baseline d41; 103,362 edge probability/weight records changed, confirming a real schedule-dependent graph-weight change. d13 X/Z and d31 X topology also match their prior graph while weights differ. Optimized Z at d31/d41 has an independently generated graph but no frozen prior baseline of the same distance for direct weight comparison.
- A formal all-distance transfer bound or d≥61 native proof sufficient for 1e-23 is not established. The finite results are not extrapolated to that target. The optimized circuit assumes genuinely native RX/MRX, and real hardware calibration must verify that assumption.
