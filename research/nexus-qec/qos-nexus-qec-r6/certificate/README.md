# R6 direct repeated-extraction QEC certificate

No change is made to the sealed R5 actual native RX/MRX optimized surface-memory circuits, projected integer weighted matching decoder or noise contract (independent categorical faults p=.001 per physical gate/idle/reset/readout, locally correlated Pauli alternatives retained). The current direct target is joint 1e-23 over 10M logical memories and the two destructive readout bases. Logical-gate execution, active concatenation, real hardware, leakage, coherent errors and interlocation fault correlations are not certified.

## Reused-graph strict improvement: terminal-specific tail

A finite R5 paired occupancy/block-simple walk sum ends at an even step K with complete pair factors. Let (f_ige0) be its upper frontier mass on directed arc i, let (F=sum_i f_i), and let (T) be the nonnegative nonbacktracking matrix with entry equal to the R2 dominating single-edge Markov factor of the subsequent edge. These factors dominate every R5 paired factor product across the complete-pair boundary. Let (t_i=1) if arc i ends at the target boundary. Then the remaining simple opposite-boundary witness weight is bounded above by (sum_i f_isum_{jge1}(T^jt)_i); ignoring local exclusions in this suffix only adds nonnegative walks.

Compute the first L=128 terminal-specific backward vectors with upward exact fixed-point arithmetic and accumulate componentwise. Let (a) be the max accumulated vector and (b) the max last vector. The previously certified exact norm tail factor (C=sum_{j=1}^{16}|T^j|_infty/(1-|T^{16}|_infty)) yields rigorous residual bound (F(a+bC)). Independently recompute the 16-step norm and every rational single-edge factor from actual R5 graph q and weights. Recover F exactly from the sealed R5 original tail divided by C; verify integer scaling. Minimize with the old tail (FC). This strictly improves the same physical circuit with no assumptions about frontier distribution, no new model, and no new noise sample.

The full new native transfer also computes the actual frontier-specific dot product for the finite continuation (rather than max times F) and retains the same conservative residual. It uses exact GMP arbitrary precision and caches each repeated quadrangle product `floor(start[i]*F(i,j)/S²)` by (i,pair factor), aggregating same-target weights; this preserves every subtractive term exactly. Streaming category statistics compute per-location profiles while enumerating the actual physical circuit, rather than storing all location rows. Both native and graph-only methods remain positive upper bounds, not estimates of actual logical failure probabilities.

## Reproduction
```
python terminal_tail.py ../../qos-nexus-qec-r5/certificate/optimized-x41.json ../../qos-nexus-qec-r5/certificate/optimized-graph-x41.json --out matched-x41.json
python terminal_tail.py ../../qos-nexus-qec-r5/certificate/optimized-z41.json ../../qos-nexus-qec-r5/certificate/optimized-graph-z41.json --out matched-z41.json
```
Full new proof, with Python/PyMatching/Stim/numpy and GMP C++ development dependencies:
```
PYTHONPATH=../../qos-nexus-qec-r5/extraction:../../qos-nexus-qec-r2/circuit python native_bound.py --basis x --distance 51 --steps 128 --optimized --graph-out optimized-graph-x51.json --out optimized-x51.json
```
The candidate adapter uses exact Fraction strings and recomputes 10M two-axis union bound from source-bound sealed actual receipts. It does not duplicate deterministic proof runs per pseudo-random seed.

The graph-only distance-41 result strictly tightens R5 at the same modeled 33.61 billion physical wires and 41 extraction rounds, from 0.003534789766645214% to approximately 0.0012129944627494154%. This is a certificate reduction, not a physical-code or device performance change. Higher-distance variants have additional physical and time cost; they are not automatic Pareto promotions. No finite distance result extrapolates to the 1e-23 target.

## Frozen distance-51 direct result
Both actual optimized axes were generated and verified, not extrapolated. X probability bound 3.1507477462856414e-16, Z 3.1498001086006605e-16. The exact two-axis union bound for 10M logical memories is 6.300547854886302e-9 = 0.0000006300547854886302%. Resources are 5,201 physical wires per logical memory, 52.01 billion modeled physical wires for 10M, 51 extraction rounds. This is a risk/resource frontier candidate, not an unconditional improvement over d41.

The d51 X finite walk upper is 3.138529081209711e-16; the exact terminal-specific frontier continuation tightens the old unfocused tail from 2.4226931120056386e-12 to 1.2218665075930171e-18. Z has analogous tail. Each actual graph is regenerated from the native RX/MRX circuit; the matching weights and graph hashes are pinned. The 5 independent test groups passed including the deterministic exact three-edge toy residual. The d51 proof uses the unchanged R5 categorical-projection method previously audited at d13 and d31, with streaming callback and cached exact transfer; no claim of an independently enumerated full d51 fault census. d61/d81 were not attempted due bounded current resources and time. The 1e-23 target remains open.

Two optimizer adapters are provided: `optimizer_d41.py` freezes just R5 baseline and R6 strict graph-only improvement; `optimizer_adapter.py` additionally includes the actual R6 d51 risk/resource frontier candidate. They revalidate deterministic proof receipts on both optimizer seeds, not duplicate proof computation.
