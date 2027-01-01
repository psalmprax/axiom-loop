# R5: native basis-aware syndrome extraction compiler

Campaign f98df877d33d4c09769c70c07ba445105d7e71d52ca947d010db630be5d1b588. Actual Stim native rotated X/Z memory, d rounds. Baseline exactly reproduces R4 physical location census and circuit. All noisy operations use the R4 categorical Pauli model with p=.001 per native one/two-qubit gate, idle per TICK, reset and readout. **Conditional candidate** assumes a device offers native RX/MRX (X-basis reset/readout with flip noise rate and timing equal to R/MR). If implementation requires an H wrapper, the deleted locations return; no hardware claim.

## Exact semantics

Initial X-check ancilla reset/H is replaced by RX; terminal H/MR and next-round H are replaced by MRX. For an arbitrary data/ancilla state, X readout is Z readout conjugated by H, and X reset is Z reset followed by H. Therefore this local instrument substitution retains the entire noiseless quantum measurement channel, including classical record ordering and post-reset state. Final unused ancilla states differ by the known basis convention only. The compiler preserves every CNOT, every detector and observable record reference. Removing the two H stages removes the neighboring idle tick opportunities. It does not reduce two-qubit gate count or change code distance.

All 24 global CNOT layer orders are screened; baseline (0,1,2,3) and reverse (3,2,1,0) alone pass both d3 bases' determinism, graphlike distance and exact single-fault conditions. Forward, reverse, and alternating schedules are independently tested d3,5,7,9, and the forward/reverse CNOT round's full signed tableau agrees at d3,5,7,9,13 in both bases. Reversal/alternation did not show consistent advantage. Wrong basis omission can pass noiseless determinism on a specially prepared memory; independent signed Heisenberg measurement maps detect all four incorrect X ancilla observables in both bases at d3. Twenty-two invalid orders are recorded as refused.

The original R4 sparse categorical fault propagation is used with the same integer-weight projected MWPM. Every projected single error signature is decoded, including all nonzero categorical alternatives through their multiplicities; zero projected signature has zero logical effect by exact propagation. Independently cross-checked against Stim fault explanation at d3. All admitted candidates preserve graphlike distance ≥d and have zero single-location failures. Exact d3 sum over two nonzero projected fault signatures at distinct physical locations, respecting categorical alternatives, gives the coefficient for the event exactly two locations fail (all other locations fault-free). These are not a full fault probability bound.

|Basis|Baseline double-fault coefficient (/225)|Direct|Reduction|
|---|---:|---:|---:|
|X|555526|289490|47.9%|
|Z|532488|271880|48.9%|

## Actual modeled circuit counts (d9)

|Metric|R4|Native basis candidate|
|---|---:|---:|
|TICKs|63|45|
|H locations|720|0|
|CX locations|2592|2592|
|Idle locations|3438|1260|
|Reset/readout counts|881 / 801|881 / 801|

Initial exploration 400,000 shots across 40 admitted arms. Separate fresh forward baseline/direct seeds, 200,000 shots per arm/basis/distance, 3.2M total:

|Distance|X baseline→direct failures|Z baseline→direct failures|
|---:|---:|---:|
|3|447→235|453→236|
|5|109→30|89→40|
|7|22→7|5→1|
|11 (unseen depth)|2→0|0→0|

Total actual modeled sampling 3.6M. Observed results support benefit for native basis primitives under this model. Zero observed failures at d11 are not proof of extremely small failure, much less joint target 1e-23 for 10M. Existing circuit-level certificate must be rerun on candidate; no endpoint or phenomenological contract substitution. Larger hook-aware proof remains a separate track.

## Reproduce

From workspace root, set PYTHONPATH to qos-nexus-qec-r4/circuit:qos-nexus-qec-r2/circuit:qos-nexus-qec-r3/surface/deps and MPLCONFIGDIR=/tmp/mpl-r5. Run:

    python qos-nexus-qec-r5/extraction/schedule.py --out qos-nexus-qec-r5/extraction/run.json --shots 10000
    python qos-nexus-qec-r5/extraction/verify.py --out qos-nexus-qec-r5/extraction/fresh.json

Import API: add qos-nexus-qec-r5/extraction to PYTHONPATH and call
    from schedule import optimized_circuit
    c,counts = optimized_circuit('x', 9, alternate=False)

Source-bound receipt pins campaign, R4 projection and R2 decoder, local code and outputs.
