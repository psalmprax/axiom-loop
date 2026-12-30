# AXIOM-GEO R11 — contextual phase synthesis and early-pivot correction

**Decision:** R39+ remains the overall score benchmark. R11 has two distinct verified complete experimental candidates: a faster 889Q raw decoder and an early-pivot correctness candidate. Neither establishes universal superiority or a fully correct arbitrary syndrome decoder.

## 1. Complete native performance and correctness

Pinned public generator archive SHA-256 `9fe082e0d22e3b95b802b0c0ba548c6798ebd869cff503446af2fb82ea11148e`, publicly attributed to the Matt Liston milestone kit and its credited upstream authors, including Syed Asad Ali. Original competition simulator SHA `c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e`, verifier SHA `f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65`. Original archives and stage/submission untouched. All three native builds passed original reciprocal payment/census assertions.

| Complete candidate | Raw static T-like | Active mean (4096) | Qubits | Matched local score | Stress restoration errors per192 |
|---|---:|---:|---:|---:|---:|
| R10 |333,558|333,112.023682|889|785,788,224,637.352|80|
| R11 performance |**333,474**|**333,027.811279**|889|**785,589,573,404.656**|80|
| Early-tail-only diagnostic |334,837|334,299.256592|889|788,588,824,959.106|10|
| R11 early-context |334,801|334,263.359375|889|788,504,145,907.462|**10**|

All matched simulator-core runs use seed39004537, salt r39plus-matched-panel, 4096 shots, batch2048 and observed 0 restoration/phase errors in that distribution. Unmodified complete CLI/reaction depth and hosted/leaderboard verification are not asserted. R11 performance reduces static T by84, active mean by84.2124, score by0.02528%, raw operations58,434,519→58,424,339, active CNOT by6,401.398 per shot. It retains identical stress restoration, syndrome-difference and scratch-junk vectors. R39+ score 762,519,716,997.319 remains ~3.03% better than R11 performance. Lower score is better.

R11 performance raw SHA `1a8a1f4ecdab394c44fdc22dc6bf3f38466560404ea15a64227d3d728b744497`.
Early-tail-only raw SHA `8b706a6860b962d7ee0085d22cc86198669bbdece49d9120ea9016b0aee75a6c`.
R11 early-context raw SHA `08c03d923d85dfd297df002c30b5d71ab8d268303048e67d2002de7c3fbb77f7`.

## 2. Contextual phase transport now actual reversible synthesis

The R10 imported public20 value plan (original arithmetic credited in R10) is unchanged. Three difficult phase debts are moved into a jointly factored future-output basis, not paid at their original retirement sites. Total conditional CZ remains12; immediate nonlinear corrections reduce to3.

| Actual GF64 child | R10 refit/virtual chart | R11 |
|---|---:|---:|
| Qubits |12|12|
| T-like |20|20|
| Reaction depth |8|**7**|
| CX |250|**210**|
| SWAP|4|5|
| Classical bits|12|**10**|
| Literal operations |346|**297**|

The R10 full-import affine postpass was219 CX/12 SWAP; R11 remains210 CX/5 SWAP. Original 21T child remains depth6. GF4096 parent unchanged65T/24Q, reaction depth10→9. All64+4096 values over four simulator seeds per arm and exact signed coefficient proof for all formal HMR branches pass. Four negative controls (dropped CZ, value flip, mask swap, missing debt update) refused. Exact fixed-boundary scan excludes one-T reduction in16 short windows (100 quotient states,583388 factor directions); not a global19T exclusion.

R11 literal return ABI b0..5 original tower masks, b6..9 local, q0..5 source/result, q6..11 clean scratch. Full wrapper retains hook identity guard, 182 calls admitted, nine original child calls retained. R11 early-context retains16 due to new zero tests,175 admitted. No assertion bypass.

## 3. Global arithmetic changes

Hoist retains a computed product across its actual live interval: existing 888Q peak preserved, avoids repeated 42T computation each direction. Native actual-source local comparison with 126T extension backend2436→2394 per invocation, 1536 forward/reverse lanes signed exact (576 field-product basis checks); full native rank99 production reduction exactly84. Rolling xform chart carries u0+p_prev*u1 and changes via p_i XOR p_prev, restoring once. Full wrappers assert disjointness. Agent verified4096 field-word calls and34816 product controls on both directions. Stronger term-outer chart (not integrated) independently replayed69632 literal elementary-gate results; estimated 96-call portfolio1,303,608→1,135,088 CX,7218→4256 SWAP, same33600 CCX, zero additional scratch. Actual full performance build has measured CNOT improvement above, which supersedes unintegrated estimates. The 16 xform sizes have rank m over GF4096, so per-row scalar product count already minimal within this F-linear scalar-product family. Deeper derivative-only geometric hoist:21504 exact comparisons and21504 corrupt controls; degree2k+1 and2k maps need more host width, no full reduction claimed.

## 4. Correctness is a separate objective

The public generator's first-tail threshold17 rejects earlier zero pivots. Changing it to1 with the generator's existing flag/ripple construction fixed70 of80 prior stress restoration failures, no formerly passing case regressed; 87.5% fewer. Remaining failures exactly five weight1 and five weight2 samples, and all have one scratch bit q840 nonzero. On the fixed stress panel all remaining value failures also have no exclusive phase failures. Raw phase mismatches4 among value failures. Scoring distribution rarely samples those low weights. All 70 fixed cases preserve syndrome/scratch and phase in the actual native simulator; not a claim of complete domain correctness.

Word-model diagnostic verified changed first-test chart restores ratio and root set on previously singular odd-weight cases; padded denominator may contain irreducible factors, so compare root set rather than naive degree. Independent first-node carry proof: normal relation R1=k+P0*PA1 assumes no zero pivot; if f1 set, R1=P0. Conditional adjustment passed560 actual word-model samples (16 old relation failures corrected), implemented in third full build with new phase+hoist+rolling charts. **No additional native stress failure was fixed** by this adjustment; per-case restoration vectors exactly equal to early-tail-only. This negative result is retained; root cause of remaining two weights still unresolved. The third arm slightly beats early-tail-only on full score from other integrated optimizations, not from resolving the residual defect. q840 is original carry-related scratch; further localized stage replay needed. Do not silently erase that wire or claim correction based solely on a flag.

## 5. Specialized scalar relational readout

Independent swarm discovered seven scalar inverse-norm directions, each exactly four ANDs on GF64 quadratic-tower input. Three-AND lower bound within XOR/AND circuits: degree-four component necessarily shares first product's homogeneous quadratic exterior factor. The seven target degree-four forms have no linear exterior divisor (dual rank6), so three AND cannot suffice. No full8-AND vector circuit found under tested pure or mixed prefixes: 50,000 mixed charts screened,696 relaxed admits,2850120 exact probes all stall. Full three-output nine-AND incumbent unchanged.

We emitted all seven actual KMX/KMB scalar circuits: 6 source wires,1 arbitrary dirty output,3 scratch, 4T-like, reaction depth3. Four seeds,128 input/dirty-output states each per candidate,3584/3584 correct value/scratch/phase. Omitting all scratch phase corrections causes147 native phase errors in512 shots. The separate analytic branch proof covered7168 input/measurement combinations. This is a legitimate specialized primitive, not a 9→4 replacement for the full inverse or an integrated complete-decoder improvement.

## 6. Other synthesis swarm tracks

- Seven-equation full reversible graph verifier: dense original103 CCX/25Q, optimized dynamic geometry73 CCX/25Q, 8192 basis+flag states exact; conventional GF64 product verifier66 CCX/23Q remains superior. Structured solver-native forward elimination768→384 rows,1514→358 XORs plus103 nonlinear checks. No latency win established. Exact quotient search found only2 structured seven-equation systems among10795 quotient kernels. Source/gates/receipts archived.
- Exact quantum observable dynamic factorization, over Q(sqrt2): 33/39 admissions vs21 global sparse and24 static decomposition. Guarded cut selection removes80.72% of rank-one entry checks. Fixed-signature CX/CZ shortcut expands extended panel admission34/47→39/47. A connected12Q nonidentity circuit avoided a 4,173,849-term prospective Cartesian product, peak retained4086 terms; independent dense nonzero expectation matched. 64Q and128Q structured tests exact, not arbitrary states; hostile noncommuting circuits remain refused and some cases slower than static. Source and local Node replay included.
- Further arithmetic and phase mathematical work is limited to declared models, not new foundational axioms. No universal quantum advantage, physical device, or newly invented public20 claim.

## 7. Reproduction and publication

Complete build scripts at evidence/root/{combined_trial.py,early_tail_trial.py,early_context_trial.py} with pinned archive and original simulator. Call with archive, official directory, phase literal, new output directory and CPU. Use the R10 refit-affine literal for early-tail-only; R11 future-phase-factor.kmx for both combined arms. Scripts unpack a copy and assert exact source anchors. The matched-core adapter uses original callbacks and stops before unverified reaction depth. Stress script is the existing axiom_r39plus_weight_oracle.py. R11 binary manifests and selected local KMBs are included. Full compressed KMBs distributed privately separately. Other source and receipts archived with manifest. Repo research PR only; no stage merge.
