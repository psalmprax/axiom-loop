# R12b — guarded lower-weight native repair and optional early-exit model
Follow-up to R12. This is a separate actual coherent decoder build, not a relabel of the rejected R12 binary.

| Metric | R12 | R12b | R39+ benchmark |
|---|---:|---:|---:|
| Qubits |890|892|900|
| Static T-like |334497|338105|317207|
| Standard matched shots |4096|4096|4096|
| Value/restoration errors |3584|0|0|
| Exclusive phase errors |0|0|0|
| Local official-core score |not admitted|801091380173.1544|762519716997.3185|
| Fresh 510-case stress failures (per seed) |366|108|254/253|

Raw candidate SHA79c50c7a6d7d231815bbd864824e2edca0b9b246da3a3370c92378f301b2018d, 495,750,459 bytes. Gzip SHA a2dfb6a7f7b653b615f371bb76c554e4bb1466f19b9c917a4cac46e4bcdb7370. Actual source build 156.5s, 58,513,057 instructions; used experimental 894 cap, actual 892. All 4,096 official-core shots passed, with zero restoration and phase errors. In matched fresh stress, 258 of original R12 failures repaired per seed and zero newly introduced; R13 has53/510 failures, R12b108. Remaining 60 deliberate earlier-pivot high-weight traps,24 weight1 and24 weight2; ancilla leakage63, raw phase mismatch51/58, no mask errors. Guard3 collision remains exceptional and unproved; retained-guard patch provided but not native integrated. This is a restricted official-core success, not all-domain correctness or physical fault tolerance.

At equal standard error bound, score 5.058% worse than R39+. At actual892 qubits, mean active T must drop from337318.891 to below321077.360 (a reduction of16,242) to beat R39+; at889 qubits threshold323248.018, saving14,071 active T required. Static and sampled active T are distinct. Do not promote.

## Optional model early exit
Train/calibration-only R9 confidence gate with 5 accepted thresholds, all 22 actual-model threshold choices, 2,992 heldout cases and 54 actual checkpoint execution checks independently verified. 44 early-exit cases executed zero extra geometry calls,10 uncertain cases executed108 additional calls. Five pooled panels preserve/improve R9 hits and NLL, but lose most full-R12 accuracy gains. New blind R9 3579/5280, early-exit3581, full R12 3692; route call count 1.123x R9 versus full1.878x. Frozen test R9 8025, early8041, full8095; call count1.053x R9 versus full1.869x. Cost here is actual counted route calls, not elapsed time. Individual model arms regress. R9 remains speed default; full R12 remains optional accuracy challenger; early-exit experimental low-cost option only.

Reproduce with prior R12 validation archive and original pinned public generator/verifier. See integration/r12b-addendum/PROOF.md and llm/early-exit/README.md. Actual large binary provided separately. The attached evidence is hash-bound; stage and competition submission remain untouched.
