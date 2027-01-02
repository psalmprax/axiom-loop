# R13 exact native Clifford rewrite — isolated R9/R13 research challenger

Baseline GitHub stage efcfeff7499297a069e071aaeedcd93a436ebea2. Complete 889Q decoder score is a separate workload, and not affected by these QEC memory extraction experiments. The 889Q native complete replay requires the authorized original simulator kit and external donor archives, not substituted with a synthetic score.

## R9 V5 (historical comparison only)
96 routes (24 new seeds x two layout modes x two bases). Mode warm-start optimizes frozen V4 selected 17-site initial layout by 500 swaps over calibration-weighted within-site graph distances; mode free uses Qiskit automatic placement. Static calibrated fault exposure chooses finalists, never the holdout. Fresh holdout seed 3657323. No candidate meets the predeclared <=244 ECR / 17 sites / nonincreasing latency criterion; minimum 252 ECR both. Selected 261 X and 267 Z ECR. Nominal failure counts improve 29,796→21,167 X and 25,258→22,898 Z, but actual newer R13 width-matched incumbent is 237 X / 228 Z; therefore V5 is not a new overall benchmark.

## R13 exact block compiler
Actual R13 native QPY + Stim source pairs: incumbent-pair X/Z (17 sites), rot-13-0-0 X/Z (18 sites, prior strongest common R13). Use native DAG contiguous 2+ECR two-wire blocks, synthesize Clifford, lower to exact directed ECR target, require complete Clifford tableau equality, retain declining alternatives. The 24 two-ECR blocks on the 18-site contender were each local Clifford operations and can be eliminated, with equal physical footprint. 2q iteration to fixed point found no additional ECR savings. The third-wire extension uses exact dirty-bridge expansion for nonlocal CNOT and rechecks the full Clifford tableau. Same measurement census/target; independent 4096 ideal Aer + deterministic ideal Stim DEM and 4096 noiseless shots per analyzed circuit.

Strict 20% ECR target from earlier work is NOT met; 144 is 14.29% below 168. No general optimality or universal fault tolerance claimed. Both 18-site final candidates have +0.78% idle-active-wire nanoseconds compared with original R13, so not a strict all-resource Pareto improvement. Final candidate remains experimental. The 17-site third-wire X extension regressed timing/noise, and is retained as a negative. The 17-site two-wire Z correlated comparison did not meet simultaneous confidence. All raw failures and unsupported outcomes retained.

| arm/basis | original→2q ECR | original→final ECR | original→final SX+X | original→final ASAP µs |
|---|---:|---:|---:|---:|
| 17-site X |237→231|231|574→526|68.174→63.908|
| 17-site Z |228→210|210|454→424|58.148→53.653|
| 18-site X |168→144|144|355→297|44.971→43.755|
| 18-site Z |168→144|144|360→303|44.971→43.755|

Final direct comparison: original 18-site R13 versus final 3-wire optimized version. Frozen unused seed 7582391 plus basis/model offsets, identical 65,536 shot budgets, distinct physical event draws. Same R9 reference decoder for both arms (not the R13 full posterior 8-stratum evaluation), actual historical calibration profile. Nominal model includes symmetrized readout approximation and idle relaxation. Stress adds deliberately synthetic per-ECR ZZ=0.0005, not fitted live crosstalk. No asymmetric-Aer noisy samples or live hardware access.

| basis/profile | original failures /65,536 | final | relative decline |
|---|---:|---:|---:|
| X nominal |19,214|17,949|6.58%|
| Z nominal |17,407|16,261|6.58%|
| X synthetic ZZ |19,262|18,169|5.67%|
| Z synthetic ZZ |17,685|16,424|7.13%|

Each direct final comparison separates one-sided Clopper-Pearson intervals with 0.05/16 Bonferroni allocation. These are bounded classical simulations with high residual logical error, not a physical quantum computer or measured quantum advantage.

## Reproduce
Use exact stage checkout, R9 dependency requirements, Python 3.12 and PYTHONPATH including stage/research/nexus-qec/r9. Pre-create fresh output folder. Run r13_exact_blocks.py OUTPUT then r13_exact_3q.py OUTPUT then r13_final_holdout.py OUTPUT (the latter reads common script functions/receipts). All scripts write only OUTPUT, require actual stage inputs in r13/binaries. Frozen original binary+source inputs are in this archive for independent comparison. V5 exact historical script requires prior V4 selected QPYs; the reproduction copy allows `NEXUS_V4_INPUT` pointing to frozen warmstart folder (same content as the path used during experiment). This is an additive independent research path, not an incumbent replacement. Source/dependency manifests accompany evidence.
