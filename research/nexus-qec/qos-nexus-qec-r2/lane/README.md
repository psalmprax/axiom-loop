# R2 first-level logical-lane bound, unchanged endpoint BCH decoder
This is a proof refinement of the R1 mixed BCH[31,11,5]→[63,27,7]→[127,71,9]→[127,85,7] chain. No decoder change, no extra resources, no new shots. Model stays fixed: 13 independent data-noise rounds plus final readout flip at 1/1000; ideal preparation, control and reset; destructive separate X/Z readouts. Intermediate unused syndrome observations marginalized. Not a physical fault-tolerant circuit proof.

The earlier bound replaced every error of weight>2 at the first 31-bit block by logical failure in **every** lane. The real pinned native decoder instead computes syndrome, applies the unique ≤2-bit correction when found (otherwise no correction), then reads the residual against the specific frozen logical X or Z observable. Many >2 faults leave a particular lane unchanged.

For each of 22 logical observable lanes, the actual C++ decoder lookup and residual parity were executed for every mask of weight 0..6:
942,649 masks, 20,738,278 logical parity checks. Independent Python rebuilt syndrome columns and logical column bit signatures directly from H and logical rows, regenerated the exact native table byte for byte, and independently enumerated all masks using XOR accumulation. All counts including syndrome misses matched. All ≤2 masks yield zero residual in all lanes.

Let N_l(w) be actual lane failure count at weight w, p=(1−(998/1000)^14)/2, T=sum_{w≥7} choose(31,w)p^w(1−p)^(31−w).
Then exact lane upper is sum_{w=0..6} N_l(w)p^w(1−p)^(31−w)+T. T=1.8914975616713724e−7 (rounded display). All2^31 error masks covered by exact enumeration plus conservative tail, not individually executed. Max lane input bound falls from0.008886538015798917 to0.004607350499606687.

Subsequent corresponding logical coordinates across disjoint physical subblocks are independent. Correlations of different coordinates within a block do not affect a single-lane binomial bound. For each first-level lane, propagate its individually rounded upper through the original 63/t3,127/t4,127/t3 monotone binomial tail; no decoder behavior above first level needs new assumption. Exact integer arithmetic, ceil at scale10^80 after every stage. Sum separately over target bases and all target lanes, no output independence assumption. A more conservative basis-wise worst-lane bound also passes. Native lane order j*k_out+l is unchanged; 27*71*85 consecutive final coordinates share a first-level lane, and six tiles supply10,754,370 capacity, first10M selected.

| Same fixed R1 BCH endpoint memory | Joint failure probability upper |
|---|---:|
| R1 whole-block tail | 1.902788732091224e−5 |
| R2 worst logical lane per basis | 2.231713607291021e−26 |
| R2 exact selected-lane union | 6.794148693780855e−27 |
| R2 padded-capacity conservative bound | 2.4000673866842337e−26 |
| Target | 1e−8 |

Same 367,244,874 modeled data/check qubits. Values are conservative bounds for the stated ideal model, **not observed physical failure rates**, and the active high-weight-check scheduling/resource limitations are unchanged. Existing R1 zero-error samples are unchanged evidence, not fresh statistical verification.

Reproduce in shared qOS checkout with pinned R1 artifact and native table:
```
g++ -O3 -std=c++17 qos-nexus-qec-r2/lane/lane_hist.cpp -o qos-nexus-qec-r2/lane/lane_hist
qos-nexus-qec-r2/lane/lane_hist qos-nexus-qec/rate-bound/output > qos-nexus-qec-r2/lane/native-hist.json
python qos-nexus-qec-r2/lane/lane_bound.py
python -m unittest discover -s qos-nexus-qec-r2/lane -v
```
Four tests passed: independent proof regeneration, tampered proof rejection, corrupt correctable histogram rejection, exact tail identity. Pinned R1 native source, receipt, first-level matrix, text decoder and binary table hashes checked before reconstructing proof.
