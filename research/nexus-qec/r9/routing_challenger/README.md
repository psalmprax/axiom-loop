# R9 historical calibration routing experiment — isolated challenger
Source baseline: psalmprax/axiom-loop stage efcfeff7499297a069e071aaeedcd93a436ebea2; the checked-out research/nexus-qec directory has zero git diff against that exact tree. Snapshot dated 2025-02-26. No live QPU, no internet or service submission, no changes to GitHub or the incumbent checkout. Installed versions Qiskit 2.6.3, Aer 0.18.4, Stim 1.16.0, PyMatching 2.4.0.

## Predeclared test and result
Original goal: >=20% ECR reduction (306 -> <=244), at most 17 active qubits, nonincreasing dependency-ASAP latency; native target and measurement census exact, independent ideal Aer detector/observable audit 4096 each and noiseless Stim detector determinism plus 4096 ideal shots. Fresh matched noise shot budgets/seeds (not eventwise paired draws across different circuits), 65,536 per basis per circuit per model. Compare a fixed reference decoder using exact source detector mapping. Nominal is R9 historical snapshot with symmetric readout approximation and idle Pauli twirl; synthetic ZZ stress adds a 0.0005 XYZ-correlated channel consisting of ZZ per ECR (not a calibrated crosstalk model). Asymmetric Aer simulation was started and interrupted; no results are claimed.

The first 12 candidate X arm (L1/2/3 x 4 seeds) produced a 273 ECR level3 candidate but failed the independent Aer stabilizer oracle due to non-Clifford rotations (e.g. 0.6154797). It is not verified. The ensuing L1-only V2 trial also failed Aer on a numerically represented Clifford phase (-pi/2 minus one ulp); V3 normalized *only* roundoff-sized deviations, at most 4.440892098500626e-16 rad observed. True non-Clifford phases are rejected. No simulation results from failed arms are treated as verified improvements.

V3: 24 candidates per basis, 12 predeclared seeds, preserve or remove barriers. Selected solely by ECR then latency subject to resource admission. No candidate meets threshold. Lowest same-width X/Z is seed19 (270 ECR).
V4: 12 disjoint seeds per basis, remove barriers, calibration-only additive expected Pauli fault exposure surrogate (active infidelity, symmetric readout and idle relaxation) then gates/time. No noise samples are used for selecting this route. Untouched held-out seed changed from 930183 to 1389573, with basis/stress offsets. Same footprint/time gate and same 20% admission. Challenger selection if no route meets goal explicitly requires <= incumbent ECR, latency, footprint.
All results and raw resources for 72 V3/V4 routes in JSON. No candidate satisfies the strict 20% ECR threshold. Do not promote.
Both successful-arm scripts include a dormant asymmetric Aer followup after an explicit early return; it was not executed.

| arm/basis | ECR | active qubits | ASAP duration µs | inc/cand nominal failures 65536 each | inc/cand ZZ failures 65536 each |
|---|---:|---:|---:|---:|---:|
| V3 X | 306→270 |17→17|83.044→64.448|29887→24016|29857→24345|
| V3 Z | 306→270 |17→17|82.987→64.277|25073→25876|25637→26080|
| V4 X | 306→252 |17→17|83.044→60.793|29800→22109|29837→22326|
| V4 Z | 306→267 |17→17|82.987→62.635|25311→22656|25780→22973|

V3 Z gets worse despite resource reduction. V4 reduces nominal failure 25.81% (X) and 10.49% (Z) relative; synthetic ZZ 25.17% & 10.89% relative. 95% independent Clopper-Pearson intervals disjoint on all four V4 comparisons. No shot-wise paired significance/same physical error realization is claimed. Both models remain approximately one-third logical failures; no suppression scaling, live reliability or arbitrary circuit advantage established.

## Reproduce
From a checkout of the exact stage, install R9 requirements in a suitable isolated environment or use already installed versions.
Set PYTHONDONTWRITEBYTECODE=1 QISKIT_PARALLEL=FALSE RAYON_NUM_THREADS=2 OMP_NUM_THREADS=1, and add checkout/research/nexus-qec/r9 to PYTHONPATH. Create a fresh output directory (it will get JSON and QPY). Execute `python route_search_v3.py NEW_OUTPUT_DIRECTORY` and `python route_search_v4.py NEW_OUTPUT_DIRECTORY`. This does not write into the original repo. The full historical incumbent source/QPY dependencies are in stage; the ZIP archives just the scripts and new evidence, not the original repository. V1/V2 scripts preserved as failed historical arms and should not be promotion candidates.

Raw V3 and V4 route records are included alongside the scripts. The full
independent evidence archive, SHA256
a7800b2600e1ddbcd3b54c54a50299c124b1835aa3f1ba95e2d7d5d4f9e2fb93,
also contains selected QPYs, exact source and dependency manifests, and
rejected candidates. The default R9 layout and reporting remain unchanged.
