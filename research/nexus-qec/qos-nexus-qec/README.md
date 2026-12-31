# NEXUS-QOS QEC R1 — scope-aware discovery campaign

Campaign ID `6fa10691fe752b40795db1d7ead602083f68a7482a00b4fe6475e68b9015d116`. Frozen parent AXIOM-LOOP `f5d3ef57b34aee0eddc62b1383a4d70b3d7f1360`. Five companion stage revisions in `campaign.json`; this campaign is on the consolidated research PR, not competition submission or hardware.

Six actual specialists had mutually exclusive responsibility for geodesic bounds, physical circuit fault models, geometry, higher-rate BCH codes, finite decoder discovery, and independent verification; the coordinator held the seventh fenced ledger unit. `results/admission.json` is the admission result, with artifact hashes and hash-chain tip (ledger database and full artifacts in the evidence archive). One trillion is not an agent count. A rigorous residual tail plus enumeration covers all 2^58 merged fault subsets per basis at d3, of which 456,838 are explicitly enumerated per basis. The coverage is mathematical, not 2^58 actual evaluations or workers.

## Results and scope

| Study | Baseline | New result | Admission |
|---|---:|---:|---|
| 100K logical, d11, unchanged independent phenomenological noise | 0.01275550597% | 0.00677845199% upper | tighter exact bound; unchanged 24.1M modeled qubits |
| 10M logical, d13, unchanged independent phenomenological noise | 0.03637945117% | 0.01679319237% upper | tighter exact bound; unchanged 3.37B modeled qubits |
| 10M logical fixed-duration endpoint mixed BCH | 3.37B modeled qubits / 0.03637945% old bound | 367,244,874 modeled qubits / 0.00190278873% upper | separate endpoint Pareto design, ideal encoded preparation/control |
| 10M single-round data-only Hamming hierarchy | no matched live correction baseline | 51,345,756 modeled qubits / 0.00213776254% upper | separate ideal perfect-syndrome model |
| d3 matched phenomenological posterior override (SCIENTIA-X) | 1,689/10M | 1,519/10M | exact finite local posterior risk and matched sample benefit; not d13 |
| d3 circuit-level GTC categorical order-2 | 4,597/2M | 3,668/2M | finite matched circuit study, exact categorical order-2 table, all single faults corrected |
| d5 circuit-level correlation matching | 1,021/2M | 673/2M | finite matched circuit study |
| d7 circuit-level correlation matching | 93/1M | 32/1M | finite matched circuit study |

The first two are upper-bound improvements, **not measured error rate reductions**. Gates/reset are ideal for these proofs. Both d9 at 100K and d11 at 10M remain above the target. The mixed BCH hierarchy [31,11,5]→[63,27,7]→[127,71,9]→[127,85,7] incorporates 13 independent data-noise rounds plus final readout-noise flip (effective error (1−0.998^14)/2), separate destructive X/Z readouts. It accounts for 188,999,622 data + 178,245,252 one-per-independent-check ancillas, not a practical full syndrome schedule. Six blocks supply 10,754,370 logical capacity. Native replay samples 188,999,622 effective physical data bits per basis, all 10M target results read, zero observed errors in each of two endpoint samples; this is NOT 20M independent trials of the entire memory. Exact arithmetic and independent code checks establish the model bound. The high-weight checks (maximum 1,632,960) and direct extraction cost (~2.0 trillion CX/round) are serious active-circuit obstacles, not solved by footprint reduction. Simpler Steane/BCH hierarchy costs more modeled qubits and weaker bound but far lower extraction cost. Do not rank as a hardware architecture without fault-tolerant check measurement, routing, state preparation, recovery and full circuit-level noise verification.

The initial d3 correlated matcher failed some single faults. The native GTC categorical 0/1/2 table matched the independent exact integer posterior on every supported syndrome (13,820 X, 13,051 Z), keeps full single-fault recovery and improves the held-out d3 circuit sample. At d5 the GTC order-2 gain vs correlated was not significant; ordinary/correlated d5/7/9/13 correct all audited single alternatives. d13 0/200K per basis is insufficient to establish a 10M joint circuit-level guarantee. No universal superiority, physical quantum speedup, or hardware claim.

## Reproduction

Use the parent repository and exact companion revisions from `campaign.json` in the same sibling layout (`qos-repo`, `qos-nexus/repos/<slug>`, older QOS source workspaces) used by the source adapters. GTC native extension, pinned Stim/PyMatching and APEDP independent finite-field routines are required for full replay. See the individual modules, pinned SHA receipts and the evidence archive. Public lightweight CI checks exact rational admission, negative controls and frozen admission decisions without redownloading the large sample tables. The archive retains source, source-bound output receipts, ledger, verifier and reproducible table generator; generated large table binaries are not stored in Git. Running `rate-bound/bch_native.cpp` via C++ recompilation and associated source regenerates them. Local source paths in older replay scripts are recorded as original experiment layout, not a claim of portable one-command full replay.

Next research target: structured low-weight/check scheduling or gauge decomposition for the fixed-duration high-rate candidate and a rigorous physical circuit-level fault-distance/tail proof; run independently on fresh matched cases with no promotion on error/resource regression.
