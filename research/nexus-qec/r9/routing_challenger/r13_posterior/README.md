# R13 common X/Z full categorical posterior — isolated improvement

Pinned AXIOM-LOOP PR15 exact ref 217fd6a2f3796e23f7f8bc29bfdd346b6df5c8e7. GitHub connector read exact R13 input Stim, R9 conversion, R10 fault propagation, R11/R12 noise-model blob hashes; all match local stage bytes. Previous exact144 and lower-ECR141 circuits frozen by prior archives. No incumbent changes, Git push, physical QPU, full 889/887 decoder score or physical quantum advantage. Historical calibration with symmetrized readout, Pauli channels, modeled stress; does not establish hardware fault tolerance.

## Existing 141 vs 144: stronger decoder negative
Full existing AXIOM-GTC categorical Walsh posterior on 25 bits (33,554,432 states) per arm/basis, same nominal model decoder for both. R10 backward fault signature support independently checked against Stim detector error model (categorical probabilities propagated from native circuit rather than approximated DEM weights). Independent direct 2,048-state marginal convolution max absolute discrepancy <=9.16e-16. Four dense computations, ~5.3–5.5 seconds per arm on available CPU; not exact rational proof. Five profiles: R13 nominal, 25% drift, drift+synthetic correlated, drift+overlap stress; plus previous synthetic per-ECR ZZ .0005. 131,072 shots × four circuits × five profiles =2,621,440 fresh shots, fixed seed 18623719, matched budgets but not eventwise paired between architectures. Same-raw-sample reference decoder comparison preserved. X model optimum 22.67055→21.65390%, all 5 strata improve with simultaneous confidence. Z model optimum 21.17099→21.19605%, nominal regression persists; no universal admission. 141 stays as lower-ECR negative.

## Equal explicit scheduling negative
Same ASAP / half-LP / LP calibrated dependency policy for both architectures; select a common alpha using equal-weight exact nominal Bayes model risk over X and Z, not samples. Both select full LP. Actual dependencies verified independently; ideal operation stream unchanged; overlap stress recomputed from explicit timestamps. 12 full posterior evaluations; 2,621,440 further fresh model samples, seed 19386721. Candidate idle 275,662ns vs optimized baseline ~338,716/338,773ns, but Z optimum19.156→19.794% worsens and fresh Z strata worsen. No broad promotion.

## New joint error contender from frozen mapping neighborhood
Two remaining resource-admissible mapped 144-ECR neighbors were deterministically re-lowered through original R13 lower function and exact signed Clifford 2q replacement (full companion parity-tree verifier retained). Full nominal Bayes risk constrained to no regression in either basis, then minimum equal-weight sum, no sampled labels. Both candidates pass modeled nominal risk test; select swap-1-2, not lower-time swap-15-16. Direct model Bayes X22.67055→21.18529%, Z21.17099→20.42785%. Independent ideal Aer 4096 and ideal Stim 4096 per basis with no detector or observable mismatches; exact target and measurement census. All four full-posterior model tables independently cross-checked through direct 2048-state marginal.

| resource | incumbent144 | swap-1-2 |
|---|---:|---:|
| ECR X/Z |144/144|144/144|
| active sites |18|18|
| ASAP µs |43.755|43.143|
| idle X/Z ns |433657/433657|399851/399964|
| ECR overlap fraction sum |57.96|45.7067|
| one-qubit pulses X/Z |297/303|316/316|

ECR ties, one-qubit pulse regression means no strict all-resource Pareto admission. Fresh seed 20176127, 131,072 shots each circuit/basis/profile. All 10 strata improve with independent simultaneous one-sided Clopper-Pearson separation (alpha=.05/20); smallest gap 0.00025523. Comparison against prior 144—not older weaker R9.

| basis/profile | prior failures | candidate failures | relative reduction |
|---|---:|---:|---:|
| X nominal |29734|27717|6.78%|
| X drift |36167|33975|6.06%|
| X correlated |36650|34636|5.50%|
| X overlap |38331|36470|4.86%|
| X synthetic ZZ |30232|28130|6.95%|
| Z nominal |27697|26792|3.27%|
| Z drift |35422|33854|4.43%|
| Z correlated |36187|35201|2.72%|
| Z overlap |37897|36753|3.02%|
| Z synthetic ZZ |28481|27613|3.05%|

This is a new bounded joint-error challenger, not universal admission or actual device validation. 144 incumbent preserved due pulse tradeoff and absence of independent hardware evidence. No claim that error is below threshold.

## Reproduce
Exact stage/PR source files and pinned companion repos needed; see previous archive source/dependency manifest. From fresh OUTPUT, set PYTHONPATH to checkout research/nexus-qec/r9,r10,r11,r12,r13 plus SCIENTIA-X src, APEDP root, AXIOM-GTC src, MAG-GRAV omega (as in prior archive). PRIOR contains earlier exact144 QPY and exact2q/3q scripts. CANDIDATE contains prior mapping-search receipts and explicit schedule helper, plus frozen141 QPY. Both frozen input folders are included in ZIP.
Run python full_posterior.py OUTPUT PRIOR CANDIDATE; python schedule_posterior.py OUTPUT PRIOR CANDIDATE; python extra_mapping.py OUTPUT PRIOR CANDIDATE; python extra_ideal.py OUTPUT. The last three scripts read common functions from the same directory without executing their previous benchmarks. Two extra mapping QPY pairs, negative and positive results and confidence evidence included. Exact latest PR blob identity verified; patch adds opt-in research scripts only.
