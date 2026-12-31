# AXIOM-NEXUS-QOS-QEC R5 — circuit-level fault-tolerance research

**Status: original 0.05% joint modeled repeated-memory target reached; stringent 1e−23 (probability) complete active fault-tolerant computing target not reached.** R4 remains the ideal endpoint-memory benchmark. R5 is not a hardware experiment or a universal quantum computer.

## 1. Exact circuit certificate

Model: independent categorical Pauli faults with p=0.001 per native physical operation, including gate depolarization, idle depolarization per TICK and reset/readout flips. X-basis reset/readout (RX/MRX) are assumed physically native with the same flip probability as R/MR; their removal of Hadamards and their ticks is a *conditional physical instruction-set change*, not a claim about a particular hardware device. All memory experiments prepare a fixed basis state, perform repeated syndrome extraction and measure destructively. X and Z are separately evaluated. The decoder proven here is integer-weight projected MWPM, not the empirical full correlated matching or order-three posterior decoder.

| Patch distance | Modeled physical wires per patch | X probability bound | Z probability bound | Joint ≤ for 10M basis memories, both bases | Modeled physical slots for one basis |
|---|---:|---:|---:|---:|---:|
| 13 | 337 | 1.756513534e−4 | 1.751267293e−4 | 100% (capped) | 3.37B |
| 31 | 1,921 | 7.882940650e−10 | 7.877487003e−10 | 1.576042765% | 19.21B |
| 41 | 3,361 | 1.767683860e−12 | 1.767105907e−12 | **0.003534789767%** | **33.61B** |

D41 X/Z exact transfer receipts use 128 steps and conservative positive tails. The R4 d31 X bound was 2.114672193e−5; R5 d31 X 7.882940650e−10 is a 99.99627% tighter bound. R5 exact four-edge block transfer also completes the *unchanged* R4 circuit at d31 X at 1.664216965e−5 (21.30% tighter than R4). R5 optimized native circuit changes physical faults and matching weights; this differs from certificate-only tightening. D41 meets the original 0.05% target by 14.14x, but is about 3.535e18 times above 1e−23 probability. Both-basis union uses 10M times (X+Z); it does not require independence between memories. No claim that these are measured failure frequencies.

Evidence: `certificate/summary.json`, exact fraction receipts, native GMP block transfer, categorical model. Independent audit of every d13 categorical location's projected profile; d31 spot injections; independent d3 short exactly enumerated path sums reproduce the rounding inequality. Full long d31/d41 transfer is producer proof, not a fully separate independent long transfer rerun. Global simple-path and nonbacktracking proof improvements are separately documented. Hardware-specific correlated leakage/bursts and logical operations remain outside the certificate.

## 2. Geometry and integrated extraction

Periodic rotated toric CSS [[d²,2,d]] code (even d; one ancilla/check) yields two logical lanes and requires periodic couplings. Independent rank and 4-fold homology-cover distance checks. In a separate equal-round model, 48 runs / 5,376,000 block shots and 8,064,000 lane outcomes; both lanes strictly improved 10/12 fixed-13-round comparisons, 2 zero-error ties. Aggregate single detector signatures and sampled two-signature controls pass; these do not constitute exhaustive multi-fault circuit tests.

Cross-track comparison using common explicit R4 per-idle-TICK model and correlated matching, 32 arms ×100k fresh software circuit shots, 8 rounds, separately seeded different circuits. In each row the periodic candidate encodes *two* logical lanes and block failure means either failed. Both candidate and baseline use the same decoder type; native X primitive is conditional. All 32 circuit fingerprints independently reconstituted and eight same-seed 100k rows exactly replayed (not extra independent trials):

| Model pair | Physical slots per lane | p | Planar baseline X / Z block failures per 100k | Periodic native-X X / Z block failures per 100k |
|---|---|---|---|---|
| planar d5 → periodic d6 | 49 → 36 (−26.53%) | .001 | 46 / 56 | 2 / 7 |
| planar d5 → periodic d6 | 49 → 36 | .005 | 6055 / 5956 | 1559 / 1671 |
| planar d7 → periodic d8 | 97 → 64 (−34.02%) | .001 | 10 / 6 | 0 / 0 |
| planar d7 → periodic d8 | 97 → 64 | .005 | 3251 / 3346 | 574 / 490 |

A separate periodic native-X projected integer-weight MWPM proof bounds either logical lane failing at d6 by 0.01602796728 per basis block, using exact categorical occupancy moments and homology cycles. At d4, exact two-distinct-location failure mass plus an all-≥3-fault tail yields ≤0.01386187917 per basis under the evaluated decode_batch tie convention. The generic cycle bound applies to any minimum-weight tie. Both are modest-size rigorous proof extensions, not universal advantage. No tiny-probability guarantee from zeros, and not a matched-distance universal claim. `core/joint.json` contains exact shot counts, block/lane confidence intervals, both decoders and paired within-circuit comparisons. `joint-audit` and `audit/joint-independent.json` reproduce source fingerprints and selected same-seed results.

## 3. Syndrome extraction/compiler

Native X-basis preparation/readout optimization eliminates all H pulse ticks with equivalent signed measurement maps and identical record indexing. d9: 63 → 45 ticks (−28.57%); H 720 → 0; idle locations 3438 → 1260 (−63.35%); CX 2592 unchanged. All 24 global CNOT layer permutations tested at d3; only baseline/reverse preserved required graphlike distance and all single projected faults in both bases. Fresh 200k each baseline/candidate per axis and d3,5,7,11, 3.6M total modeled samples. d3 X 447→235, Z453→236; d5 X109→30,Z89→40; d7 X22→7,Z5→1; d11 X2→0, Z0→0. Exact d3 distinct-location double-fault weighted coefficient decreases 47.89% X /48.94% Z. Signed measurement-map negative controls reject naive Hadamard omission.

## 4. Noise-aware decoder and exact speed

Order-three posterior computes exact mass of ≤3 distinct categorical locations from group-algebra Newton identities. This is a truncated posterior, not full maximum likelihood; unseen mass falls back to correlated matching. Eight nominal/heterogeneous stress panels ×250k software shots; against strongest scoped baseline significant accuracy gains in d3 stress X/Z and d5 stress Z only, no default promotion. Runtime overhead of unoptimized posterior is real. Root combined full physical circuit direct native extraction + posterior in 16 arms ×200k samples; not every arm beats exact order2, and no global promotion. New exact sparse kernel preserves all integer mass rows on 102,547 unique holdout syndromes. 125k fresh d5 stress Z: cold inclusive 34.804→3.703s (~9.40×); including common correlated fallback 35.558→4.458s (7.98×), still slower than correlated matching alone. Persistent cache 3.696 MB, prepared from 100k *unlabeled* warmup; 25,084 holdout shot hits. Amortized 3.601s versus 3.703s fast cold; including warmup 8.280s; cache not promoted. Holdout errors correlated647/order2 646/order3 645, not statistically significant. Tamper/model mismatch refused; source exact checks pass.

## 5. Logical gate pilot

Two planar patches with full physical noise, repeated syndrome extraction before and after transversal CNOT, prepare and measure Bell XX/ZZ parities separately. Signed Pauli CNOT identities checked; omitted gate/incorrect temporal detector mapping refused. All 153,704 physical single-fault alternatives independently checked over 8 arms, zero hybrid decoder single-fault failures. Fresh 100k per arm: d3 X676→350,Z776→407; d5 X117→52,Z121→43. d5 98 qubits, 71→51 ticks, H480→0, idle2698→1218, CX1625 retained. Full d5 hypergraph remains unresolved; 156 unsupported DEM hyperedges excluded only from matching fallback, never from physical sampling. Joint use of actual d3 optimized gate with exact posterior: 200k fresh matched shots, correlated matching 864 failures → single-fault lookup 788 → order2 667 → order3 591 (−31.6% vs correlated and −11.4% vs order2). This is only Bell-state preparation/readout, not arbitrary logical gate process tomography. Transversal corresponding-patch coupling assumed. External independent lattice-surgery CNOT benchmark and hardware replay remain future tasks.

## 6. Conditional stronger concatenated certificate

R5 retains the separation between ideal endpoint and noisy repeated basis-memory. By adding classical/ideal outer codeword preparation and terminal BCH decoding to disjoint noisy inner d13 circuits, the previous 6,132,690,615 inner-slot conditional bound 5.861191436e−24 is reduced to 3,846,542,264 slots and bound **3.916620446e−24**, covering 10,000,010 logical capacity. This is 37.28% fewer inner slots and more reliable, within its specific contract. Minimum slot option 3,845,162,586 and 9.594580921e−24. Actual first selected tile: 521,985 independent inner executions per axis and zero observed 431,395 decoded logical output errors per axis; whole 10M bound derives from exact disjoint-block tails, not whole 10M shots or tiny empirical frequency. Full padding and matrices independently audited. No full noisy outer encoding or recovery certificate; outer resources unpriced. Thus this meets 1e−23 *conditionally*, not the full active quantum hardware target.

## 7. Scope guard and mutual exclusion

Six actual specialist agents + coordinator, mutually exclusive producer namespaces and source-bound custody. For actual old d31 circuit, 333,218 physical locations with 2,258,690 single categorical alternatives; disjoint fault-cardinality partitions count exactly 2,550,826,553,617 two-location patterns and 1,920,488,173,550,367,328 three-location patterns. The model proof covers fault orders analytically (not per-pattern simulations; not 100 trillion literal agents). `core/coverage.py` computes via elementary symmetric coefficients. `core/budget.py` refuses incompatible basis, time, operation type, noise assumptions, and sample-only claims; registry must be trusted, not supplied by an untrusted caller. Exact inspection of the R4 pins and nine invalid-job controls pass independently. `core/common_mode.py` provides a necessary error floor if a detector-silent undetected logical toggle exists: for independent toggle probability ε≤1/2, error after toggle is ε+(1−2ε)r≥ε. Audit stress includes spatial/temporal Pauli proxies and adverse hidden global logical chain, not physical leakage validation.

## 8. Required next validation

- Implement independent full-length transfer replay and pressure-test higher actual distances under the same gate/idle/reset/readout model; no extrapolated claim for d≥61.
- Obtain complete noisy outer encoding, error correction/recovery and logical operation proofs, including all resources, rather than relying on ideal outer preparation. Preserve correlations between lanes and rounds.
- Verify full two-patch hypergraph decoder across fault order and general logical gate process; compare external lattice-surgery CNOT on matched model; coherent noise, leakage, crosstalk and correlated bursts need explicit physical model and evidence.
- Confirm target platform can execute native RX/MRX and the periodic/transversal links with the assumed rates and timing; do not assume hardware has those resources.
- Retain R4 endpoint benchmark, and scope-gate R5 candidates in resumable NEXUS ledger. No GitHub publication in this private research increment.

## Reproduction

Use Python 3.12, Stim 1.16.0, PyMatching 2.4.0, NumPy/SciPy, C++ compiler and GMP. Package contains R5 source/receipts and previous source dependencies as sibling directories (not third-party installed binaries). Install dependencies in the interpreter used for execution. The per-track READMEs give source commands. For new integrated tests: `python qos-nexus-qec-r5/core/joint.py`, `python qos-nexus-qec-r5/core/joint_posterior.py`, `python qos-nexus-qec-r5/core/test_budget.py`, `python qos-nexus-qec-r5/core/coverage.py`. Native C++ binaries are platform-specific; regenerate using cited commands. Do not overwrite sealed receipts for independent reruns; copy to new workspace first. Exact probability fractions are stored in the JSONs. Wall-clock values are descriptive, not deterministic hashes of runs; original sealed hashes cover the recorded files.

For external future benchmark, the TQEC lattice-surgery CNOT control and physical experimental data have not been replayed in R5. No claims of mathematical or hardware worldwide novelty.
