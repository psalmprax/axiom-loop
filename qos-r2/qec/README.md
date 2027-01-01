# QEC R2: randomized cardinality-first geometry and signed logical parity

Scope is exactly the previous phenomenological model: independent X and Z data-error mechanisms at p=0.1% each round and p=0.1% readout errors, ideal gates/reset, rotated surface memories in separate bases. No full circuit-level noise guarantee. Both model widths below are logical aggregate resource envelopes, not physically simulated billions of qubits.

## New proof
For a logical failure, the fault/correction symmetric difference has an odd logical-parity boundary-to-boundary trail P. Minimum-cardinality correction forces at least half the edges of P faulty. R1 counted all equal-cardinality cases as failures. R2 uses exact integer edge cost B+J_e, with independent discrete J_e uniform in {0,...,63} and B=63 times graph edge count +1. Thus cardinality is strictly first objective; J_e only breaks equal-cardinality ties. The practical matching graph keeps all integer costs below 2^24, and exact weighted shortest-path pairing controls independently check the decoder.

When a distinct-edge witness trail has exactly half of its edges faulty, compare J(E∩P) and J(C∩P). Two independent sums of equally many iid variables are exchangeable, so Pr[J(E)>J(C)]=(1−Pr[equality])/2. Conditional on every jitter but one, at most one value gives equality, hence Pr[equality]≤1/64. A failure witness therefore has conditional probability ≤65/128 over jitter when exactly half of trail edges are faulty. The noise and all decoder jitter choices must be independent. No equality is silently ignored; all residual ties conservatively count as failures. For strict majority the multiplier remains one. This argument relies on distinct edge variables, which is exactly true of E symmetric-difference C trails; repeated-edge nonbacktracking walks are only extra positive overcount terms, not claims about independent repeated physical faults.

As in R1, use tilted error-count dynamic programming over all nonbacktracking walks from odd logical boundary leaves; outward integer ceiling for every transition, restore each terminal weight by dividing by exact t^(2k-l), use new tie multiplier only if 2k=l. A separate aggregate walk DP bounds the infinite length tail without carrying unnecessary independent rounding error across all counts. All arithmetic has explicit overflow guards and fixed rational rounding. Search across fixed t grid, safe because each individual upper has already been proved.

| d | Physical modeled qubits/logical | Both-basis 100k bound (%) | Both-basis 10M bound (%) |
|---:|---:|---:|---:|
|9|161|0.424679113|42.467911257|
|11|241|0.012803198|1.280319768|
|13|337|0.000365415|0.036541502|
|15|449|0.0000197315|0.001973150|

10M modeled threshold 0.05% now admitted at d13: 3.37B modeled data+syndrome qubits versus 4.49B R1 d15, reduction 1.12B (24.94%). At 100k, d11 remains smallest admitted tested footprint but model error bound improves from 0.024461979% to 0.012803198%; d9 is not admitted. No extrapolation to arbitrary gates, correlated noise, or faults outside the model. The randomized theorem's probability includes the tie-weight randomness, not a guarantee for every particular fixed deterministic tie seed. 

## Actual replay and external-style checks
100,000 fresh actual circuit phenomenological samples each in X and Z at d13 using independent integer jitter seeds in ten batches per basis: zero observed logical failures, uncorrected 15,430/15,454. Independent weighted min-cost oracle all 3,424 d3 <=2-edge cases: zero cost mismatch, zero zero/one-edge failures; adverse weight-two yields 100/95 failures. Twenty additional independent weighted large-graph shortest-path matching comparisons, all pass. Exact walk enumeration checked on both d3 bases, exact jitter exchangeability exhaustively checked in bounded finite controls. Four separate tests pass. Zero simulated errors do not themselves prove the joint bound.

## Reproduction
Use original QEC source directory on PYTHONPATH, containing graph_bound.py and graph_tight.py, and original dependency environment (Stim/PyMatching).
```sh
python tiebound.py --out tiebound_receipt.json
python tie_replay.py
python -m unittest -v test_tiebound.py
```
