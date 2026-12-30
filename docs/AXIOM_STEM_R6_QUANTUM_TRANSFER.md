# R6 absolute geometry — mandatory quantum decoder and hybrid-model transfer gate

User asked on Dec 30 to test every subsequent research release against both actual systems without prompting. This is the first execution of that requirement. No automatic schedules, stage merge, competition submission or physical hardware claim. The R6 release prototype remains a mathematical research tool rather than a replacement decoder/model.

## Complete native decoder benchmark — independently reproduced

Actual R39+ raw KMB rebuilt from original R39 and pinned deltas, all columns read back, exact hash 521dec6766c39784bacb02aec59be4422d690435cc522aafb9a6683ba24f2707. R13 raw KMB verified b6ca3f634ee4778a2f9326064b5b1cf6ab92c74f2054e74f732473bf421249b6. Original user-supplied Google competition archive SHA908ed2e587ca4ed500ddac7b6da4b473af3c8779c983d5022de620b357791a30; original kickmix hash c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e and verifier f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65 match frozen records. Python 3.13 original score-components adapter. Same salt r39plus-matched-panel / seed39004537 / batch2048 / 4096 shots.

| Existing complete decoder | R39+ frozen score comparator | R13 arithmetic comparator |
|---|---:|---:|
| Allocated qubits | 900 | 889 |
| Native instructions | 163,877,475 | 57,372,776 |
| Static Toffoli-like | 317,207 | 334,768 |
| Static CCX | 310,734 | 325,382 |
| Static CCZ | 6,473 | 7,994 |
| Active mean Toffoli-like | 315,394.687256 | 334,240.022461 |
| Official-core score | 762,519,716,997.3185 | 788,449,095,741.254 |
| Official-core value/phase failures | 0/0 (4096) | 0/0 (4096) |
| Legal fixed 192-shot stratified value/exclusive phase | 90/1 | 0/0 |

Score reproduces exactly for both full circuits. R39+ remains better by competition objective (R13 cost +3.40%). R13 has stronger coverage on this low-weight panel but known rare phase/restoration failures remain. Official native Circuit.operation_statistics reproduced static counts; older C++ static reader does not support R13 INFO_TAG and was not used for R13. Not an unmodified official CLI or leaderboard run. All receipts, logs, reconstruction and matched seed details retained; neither file is changed.

## R6 transfer to actual decoder operation (restricted domain)

The mathematical insight transfers as a characteristic-2 Frobenius orbit condition, not the characteristic-zero lambda-ring theorem itself. On legal weight≤35 error words, binary syndromes imply Frobenius-invariant support and field values, and vice versa by uniqueness of the 70 moments. Only then can BM locator coefficients be binary and representative Forney evaluations reconstruct the orbit.

* GF4096 sites: **4,095 -> 351** orbit representative evaluations (11.67× fewer root evaluations / 91.43% reduction on eligible input only).
* 96 invariant legal words reconstructed exactly; all 96 matched noninvariant perturbations rejected by binary-syndrome guard. Blind unguarded orbit reduction misses support on 86/96 perturbations, 38 phase errors. Actual raw R13 on these 192 cases 192/192 pass; R39+ 54/192.
* Local native signed phase kernel d=12: direct 585 instructions, ordinary CSE 561, weighted R6 chart **540** (7.69% fewer than direct, 3.74% fewer than CSE). Conditional Z 585→12; classical bits 144→166 (22 additional vs direct; 8 fewer than CSE). All 12 qubits and 0 T/CCX in each arm. Other subfield-length charts can lose and must retain fallback.
* 24 native KMX kernels passed 33,520 signed lanes; 10,080 exact symbolic coefficient checks and 66 tamper rejections. Fresh independent all-coordinate d12 holdout executed the four emitted KMX variants, 8192 each = **32,768 additional signed shots**, with no phase/value/mask/scratch errors.

Restricted host root algorithm and native phase kernel not integrated into a coherent complete locator/recovery; no complete decoder CCX, score, or universal fault-tolerance improvement yet.

## Unrestricted orbit reuse is unsafe — actual full-circuit counterexamples

Full legal Frobenius conjugate orbit tests, 576 shots ×2 simulator seeds for each original decoder, exact syndrome transport and dual mask transport (49,152 dual-basis checks). All expected phases invariant. Lexicographically smallest error-word orbit representative would falsely pass 26/96 R13 orbit-instance groups across two seeds, although another legal member fails; R39+ 1 false pass. This disproves using a representative alone to certify real decoder behavior.

## R6 known-syndrome routing prototype — new phase regressions block promotion

Use deterministic lexicographically minimal syndrome, not secret error support, as host routing rule. Each actual selected lane undergoes Frobenius syndrome + inverse-dual mask transport, then executes its same entire R13 KMB and independently inversely transports the actual restored syndrome. No reuse of stochastic simulator results and no readout of unknown coherent syndrome proposed. This is classical known-input routing; coherent transformation, routing resources, selection and uncomputation are not implemented.

| Panel | Lanes/seed | Seeds | Direct phase errors / seed | Host canonical phase errors / seed |
|---|---:|---:|---:|---:|
| Development, archived high-zero and fresh general |576|2|13|0|
| Distinct archived chart holdout + new masks |576|2|13|0|
| Fresh constructed 64 zero-chart words, two masks, all 12 conjugates |1536|2|95|60|

Fresh chart panel net 36.84% fewer phase failures, **but 55 newly failing lanes per seed** (90 repaired,55 newly failing,5 both fail). All value outputs restore. This rejects the candidate; no complete circuit improvement or claim that canonicalization is safe under arbitrary legal inputs. The stronger heldout panel intentionally refutes the tempting initial zero-error narrative.

## Hybrid model transfer (actual archived checkpoint execution)

Source GTC commit c56849ff77020a9350b5e6d956039279a6d35971. Exact 34 checkpoint identities and prior test panel identities in llm/checkpoint-manifest.json. Frozen R39, R40, R46 and R33 character corpus metrics reproduced, no parameter or checkpoint change. R33 natural-character quantum error 53.3114%,53.2868% across seeds (baseline only, no R6 natural text benefit).

Fresh heldout arithmetic panel: 48 rank3–6 GL/SU tasks, 480 words per arm, 605 candidate coefficient tuples (99 modular aliases). R6 proof-verified arithmetic grouping reduces unique projected nodes **495→430 (13.13%)**. Results for latest R46 1200-step coherent arms:

| Arm | Exact word hits/480 | NLL |
|---|---|---|
| ZZ seed0 | 445→450 (92.71→93.75%) | .411080→.331364 |
| ZZ seed1 | 192→225 (40.00→46.88%) | .958841→.776331 |
| Interleaved seed0 | 211→284 (43.96→59.17%) | 1.089775→.779687 |
| Interleaved seed1 | 204→261 (42.50→54.38%) | .877707→.721427 |

Across 22 fixed-model arm records (two duplicate control records), 20 exact hit wins, one tie, one loss, all NLL decrease. Strong trig/product/dephased controls beat coherent arms on multiple panels. Exact symbolic baseline 480/480. 21,120 raw+selected word predictions replayed, 605 candidate proof outcomes, 2,567 actual ranked proof calls, 0 false proof admissions (all 48 cases admitted per arm within 10 checks). 68/604 factor calls per arm fallback; disclosure in raw data. This is external proof/inference-geometry transfer to simulated 17,355-parameter analytic model with 64-wire feature plan, **not learned model superiority or changed weights**. Not physical qubits or general language training.

## Permanent R(n+1) release procedure

The release-gate directory contains exact CLI, evidence policy and 34/34 unit/adversarial tests. Test both actual targets after each mathematical revision, before asserting impact; keep locked artifacts/panels (frozen complete decoder manifest and llm/checkpoint-manifest.json identifiers), compare errors and cost, preserve negative controls, require matched exact run receipts, record missing candidates honestly. This is an explicit release task, not interval scheduling. R6 actual deployment gate: python release-gate/release_gate.py R6-release.json; real evidence structurally valid but overall benchmark promotion false. Strong native kernel verified; no new complete coherent decoder or trained checkpoint. Deliberately falsified promotion manifest returns exit3 for both target claims and overall. Test gate itself with python -B release-gate/test_release_gate.py.

The immutable large decoder KMBs, model sources/checkpoints and original competition archive are not duplicated in this evidence ZIP. Retrieve existing authorized files by exact published hashes/repo commit and use run instructions and manifest. Source/receipts only. Reproduce full KMB metrics using original official score component adapter and fixed low-weight oracle in AXIOM-LOOP, with original user-provided competition archive's kickmix/verifiers paths and Python3.13.
