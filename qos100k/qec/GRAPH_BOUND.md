# Independent graphlike surface memory: rigorous whole-100k logical bound

**Model boundary.** Replace Stim generated rotated surface memory's pre-round data depolarization with independent X_ERROR and Z_ERROR, each p=1/1000; retain p=1/1000 measurement bit flips including readout. Gates and reset ideal. This model has independent graphlike detector faults, unlike the full circuit-level depolarizing model in the first receipt. The source circuit's undecomposed detector-error model is parsed fail-closed. Each signature is one or two detectors, every logical label belongs to a boundary edge, and duplicate signatures are parity-combined into exact rational probabilities. A one-detector event becomes a distinct boundary leaf. Shortest path between opposite logical boundary labels is independently verified by BFS and Stim graph distance. Uniform-weight min-cardinality matching is the decoder (actual replay provided).

**Proof.** Write E for the set of faulty graph edges and C for a minimum-cardinality correction with the same detector boundary. Logical failure means E symmetric-difference C has odd logical boundary-label parity. Its even-degree internal graph decomposes into edge-disjoint cycles and boundary-to-boundary trails. Since only boundary edges are labeled, one trail P joins opposite labels, has length at least d and odd parity. Replacing C by C symmetric-difference P is another valid correction, so minimality forces |C intersection P| <= |P|/2. Every edge P is in exactly one of E,C, hence at least half the edges of P are faulty. P is a distinct-edge nonbacktracking trail and can be oriented from its label-1 terminal.

With independent edge faults and rational t>1, for each edge define tilted weights w0=(1-p)/t and w1=pt. For a path of length l and k faults, the ordinary probability equals the tilted product divided by t^(2k-l). The event k>=ceil(l/2) is therefore bounded first by the product of w=w0+w1 (Markov/Chernoff). Starting only at label-1 leaves gives simple tail W*r^(d−1)/(1−r), where W sums starting weights and r maximizes nonbacktracking continuation weight. 

A stronger bound uses a directed-edge nonbacktracking walk dynamic program: include every possible nonbacktracking walk to label-0 leaves, even those repeating an edge, because all genuine trails form a subset and each repeated-edge walk contributes only an additional artificial nonnegative term. Track length l and error count k. For all completed walks with k>=ceil(l/2), undo the tilt by exact division by t^(2k-l). Compute all values via outward integer ceiling, including edge weights and every multiplication, with explicit integer-overflow guards. The remaining lengths after K use geometric upper bound [total all partial-walk weight at length K]*r/(1−r). Any actual failing trail was included in this upper sum. Minimize across a fixed rational t grid; each individual bound remains valid. No empirical fitting or simulated zero-error claim is used for this theorem.

| d and rounds | Physical qubits/logical | 100k joint bound per memory basis (counted DP) | sum of X/Z bounds | Admitted |
|---:|---:|---:|---:|---|
|9|161|0.40162281%|0.80324562%|No|
|11|241|0.012230990%|0.024461979%|Yes|
|13|337|0.000441314%|0.000882627%|Yes|

At d11, the per-basis joint upper bound is 0.000122309892473124163492518159 as a probability, and 0.000244619784946248326985036318 for the sum of basis bounds. 24.1M modeled physical data and syndrome qubits are required to tile 100k logical blocks; no routing/logical gate resources included. Two separate X/Z memories are characterized; summed bound is a union bound if both such logical failure events satisfy these same respective memory-circuit marginals. It is not a theorem about arbitrary logical quantum operations, fully circuit-level depolarizing faults, correlated faults, real hardware, or OS-wide failure.

Independent controls: d3 all <=2-edge patterns checked via independent shortest-path pairing cost, 1712/basis, no cardinality mismatch, no zero/one-edge logical error, 108 two-edge logical errors in each basis. Two additional tests pass: independent exact walk enumeration verifies both outward-rounded DP finite bounds on d3; actual d11 graph shortest path is 11, physical footprint 241. Native actual noisy surface-memory replays included independently seeded d13 100k per basis and d23 10k per basis; zero observed failures but nonzero uncorrected outcomes/syndromes. See separate d11 replay receipt.

Reproduction with existing dependencies:
```sh
python graph_bound.py --out graph_bound_receipt_v2.json --distances 15 19 21 23 25
python graph_tight.py --out graph_tight_receipt.json
python graph_count_tight.py --out graph_count_tight_receipt.json
python -m unittest -v test_graph_bound.py
python graph_replay.py
```
