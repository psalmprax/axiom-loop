# AXIOM-OMEGA R6 — actual incumbent field recovery and integrated tower compiler
Date: 25 December 2026. **Research branch, not an improved Kaggle submission.** R5 used reduced reference decoders; R6 targets the optimized 900-qubit full-size DQI source itself.

## Measured result
Pinned source SHA-256 a09c7289acd119a4d3832e0ae4a79a65904a2b798942966f1cbf2a56bd21f6b3. Actual competition parameters m=4095,n=70,degree=12. Source 170,659,752 instructions, 317,271 static Toffoli-like gates, 900 qubits.

- Recover actual three-bank bilinear maps, normalize left and right slices into a unital algebra, recover an irreducible generator, independently certify every basis pair. **283 actual field tensors**: 208 degree-24 (99 products) and 75 degree-12 (42 products), 130,608 basis pairs per verification pass. This identifies the high-cost architecture, not a naive inverse-with-scaffold; full field isotopy matches all pairs, not just sampled ranks.
- Implement tower interpolation in recovered input and output bases: GF(16) six-coefficient tower for GF(2^24) (11 × 9 = 99 products), GF(8) four-coefficient tower for GF(4096) (7 × 6 = 42). Retain original affine tail and verify full arbitrary-block-input ANF for every replacement. 230 exact nonoverlapping blocks integrated in a complete KMB; 451,094 fewer instructions, no extra quantum slots, same costed gates. Hash 963bb9ece39e96957d13418c8b4d66cd523edaf6e265bead4bf545dab5038721.
- Evidence-driven hybrid selects R7 or R6 per exact source interface. 260 replacements (238 R7, 22 R6), 495,772 fewer instructions, 655 more removed than previous R7 strongest instruction-count result (495,117). Complete candidate hash aaa809ad4b9db626f9aa90aa1584597acd6c19fc633e51e7591f339a09c9bcf8. Same 900 qubits and costed gates. Splicer independently checks arbitrary-input ANF and unchanged classical/register columns. Gate-count result, not a faster runtime or better score claim.
- Full-source product scan: 369 symbolic-hash proposals; independent deterministic bounded XOR-of-symbols checker identifies 64 zero-effect CCX (40 additional beyond hash proposals). The exact checker compares full keys, never trusts hashes; opaque products/overflow get fresh symbols, conservatively losing information. 64 source instructions removed from a separate 900Q candidate (hash 62af021d3a9cd4a7243a146809bdeed043cd3ff0e1084e2d8e80943689623ac3); paired verifier shows same executed cost. Never infer a score change from static zero-gate deletion.

## Verification
Official score-component checkpoint runner uses unmodified official input distribution, batch callbacks, simulator, confidence bound and formula; stops before memory-heavy unscored reaction depth. **Not a successful unmodified official CLI or leaderboard submission**. Actual full parameters, reduced shot budget. Tower paired seed A 4,096 shots: 315,403.5305175781 mean Toffoli, raw score 762,541,097,070.2734 on each candidate/reference. Seed B (91241) 4,096 shots: 315,396.65283203125 mean Toffoli, 762,524,469,108.3936 both. Zero value and phase errors for both pairs. Hybrid and zero-effect deletion also tie seed A, no errors. Source seed B first process exited 137; retry after freeing temporary file passed. No 102,400-shot full-size comparison; no strict score reduction, no below-900 candidate, previous reported Kaggle aggregate 33.94667 not reverified or superseded.

## 13 workstreams
| R5 ID | R6 work | Scope |
|---|---|---|
| 01 | Three-coordinate conditional matrix synthesis via transvection commutators; 168 GL(3,2) matrices, 100 random matrix quadruples exhaustively tested | 74 real frames/274 attempts, 220 local certificates, no new block pivot/net savings |
| 02 | Added pluggable three-coordinate transition to persistent guard packet compiler | 72 real frames checked, 4 guard packets, no extension or net savings; min local width 892 is not physical allocation |
| 03 | Prior measured scheduling regression and exact source-domain guard/product analysis | Verified bounded scheduling, no global width solution |
| 04 | Fraction-free locator + in-place Chien recurrence with constant-linear term updates, exact final syndrome reconstruction | 16 actual full-parameter sampled phase contracts pass; no variable products in root scan, at most 33 root divisions; classical only, incumbent already has specialized scan |
| 05 | Actual field-isotopy discovery, rank-42 and rank-99 tower transfer; 10 million extra rank search moves (8M GF64, 2M actual GF24) independently verified final tensors | ranks remain 15/99 for search; no rank optimum or Toffoli improvement claimed |
| 06 | Guard-spanning common-product screen and exact zero-effect Boolean/phase gate checker | no guarded fusion groups; 64 zero-effect gates removed but score tie |
| 07 | Two complete KMB tower/hybrid splices with exact arbitrary-input block ANF and unchanged metadata; separate zero-gate splice | no global compressed width |
| 08 | Full-parameter two matched 4,096-shot tower verifier component pairs, zero errors | raw score tie, not default budget/leaderboard |
| 09 | Independent basis-pair and irreducibility proofs, exact conditional matrices, GF24 Griesmer rank lower bound 66, certified null results | bound not optimum |
| 10 | Transfer to recovered 12/24-bit arithmetic and Chien constant-linear schedule | previous chemistry/inverse-sqrt stronger candidates unchanged; no new compiled improvement there |
| 11 | Measured recursion via exact block-variant selection, 655 instructions better than R7 | local instruction count only; no competition promotion |
| 12 | 578 new Lean declarations: 576 actual degree-24 basis products and 2 zero identities, fail-closed kernel script and pinned CI | local Lean executable unavailable; hosted run 51808262575 failed, logs unavailable (404); kernel not checked |
| 13 | Transfer MAG experiment-design optimization to 576 actual field basis probes for five distinguishable hypotheses plus alias; 6 distinct distinguish masks; one optimal probe (3,5) | independently checked finite discrimination panel, alias reported unseparable; no physical discovery |

Five new tests and all 43 previous R2–R5 regressions passed. Correctness is not a license to promote an equal-scoring candidate.

## Reproduction
Use matching research-branch repository packages on PYTHONPATH. Required separately: authorized pinned quantum-lower-qubit/r2/dqi-optimized.kmb, R7 dqi-region-anf.json, dqi_region_anf.py, affine_bilinear.py, bilinear_frame.py, splice_exact.py, dqi-affine-frame.json and R2 dqi_audit.py, prior R3/R4 frame fixtures for local chart tests, and official Kickmix/verifier for actual scores. No 1GB binaries or competition data committed.

1. Run python scripts/research/omega_actual_tower_study.py /path/to/quantum-lower-qubit actual-tower.json. Reconstructs exact replacements from source. For tower-only splicing, select rows containing replacement, set accepted=true and source_ccx=source_costed; invoke R7 splicer. For hybrid use axiom_loop.research.omega_exact_portfolio.choose(r7_document['regions'], tower_document['rows']) and write its result as splicer input; re-splicer authenticates all chosen blocks.
2. Build science/apedp_dyn/omega_exact_zero.cpp with g++ -O3 -std=c++17; invoke python scripts/research/omega_zero_splice.py source.kmb candidate.kmb zero-receipt.json --checker /path/to/compiled_checker. Replays pinned source, verifies actual operands, checks all retained bytes.
3. R4 scripts/omega_official_dqi_score.py reproduces matched verifier receipts with 4096 shots, batch 2048, seeds listed in evidence. Never compare across unmatched shot budgets.
4. Run python scripts/research/omega_r6_transfer.py /path/to/actual-tower-output-directory after the study emits isotopy.json, using official packages for the Chien test.
5. Regenerate Lean via science proofs/generate_omega_r6_lean.py on actual-tensor JSON. Run python proofs/check_omega_r6_lean.py with Lean v4.24.0; fail closed if absent. Proof source generated, not kernel-certified by Python.

## Continue
Actual 24-bit field isotopy is the important next interface: optimize bilinear algebra jointly with surrounding projective arithmetic (do not inflate register width with naive inverse scaffolds). Seek nonlinear coordinate compression through the complete conditional trajectory and exact global allocator before claiming 889 Q. Search rank below 99 in GF(2^24), rank below 42 in GF(4096), and prove in-place joint product/cleanup savings, not just Clifford count. Run official full-budget matched salts only after demonstrably lower complete resource score. Keep current Kaggle submission and stage unchanged.
