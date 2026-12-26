# AXIOM-OMEGA R5 — verified tower arithmetic and actual decoder transfer

Checkpoint: 2026-12-25. Research branch, not a Kaggle submission. Parent: AXIOM-OMEGA R4 and the thirteen-workstream continuation charter. All following numbers describe the stated test scope only.

## Main discovery

Represent GF(4096) as a quadratic extension of GF(64), and GF(64) as a quadratic extension of GF(8). For w²+w+δ=0, compute N(u+vw)=u²+uv+δv² and (u+vw)⁻¹=((u+v)+vw)/N. Zero maps to zero throughout; the basis maps and bilinear products are exact. Use measured uncomputation with linear classical functions of independent HMR outcomes and diagonal CZ/Z corrections. No measurement information about input is discarded without phase correction. A second recursive iteration replaces the GF(8) inverse by a shortest observed in-place permutation circuit (three CCX, five total gates, independently proved optimal in the declared three-wire graph), and interval-colors classical measurement lifetimes.

| GF(4096) primitive, complete compute/cleanup | Installed official Kickmix | Tower R5 | Tower R5 compact/in-place |
|---|---:|---:|---:|
| Inverse width | 72 | 42 | 39 |
| Inverse Toffoli-like | 315 | 66 | 69 |
| Inverse auxiliary classical bits | 13 | 93 | 7 |
| Division width | 96 | 66 | 63 |
| Division Toffoli-like | 378 | 108 | 111 |
| Division auxiliary classical bits | 13 | 147 | 13 |

Compiler-independent polynomial basis checking covers 4,096 inverse inputs and 16,777,216 quotient pairs per GF(4096) variant, including denominator zero, with exact symbolic cancellation of every HMR outcome and restoration of all scratch. GF(4)/GF(8)/GF(64)/GF(4096) multiplier ranks 3/6/15/42; Griesmer lower bounds 3/6/14/31. Rank 42 is **not** known optimal. Four 300,000-move tensor searches did not improve it. These are implementation results, not a claim of first mathematical invention.

## Complete official reference decoder experiments

The installed, unmodified reference DQI verifier was used on parameterized GF(4096) circuits, not a mock evaluator. Both reference and each candidate were run under matched seeds 4813 and 91241. All values and phases passed, zero errors.

| Scope | Shots per seed | Reference Q | Tower Q | Approx. reference mean Toffoli | Approx. tower mean Toffoli | raw score reduction |
|---|---:|---:|---:|---:|---:|---:|
| m=31,n=4, standard tower | 4096 | 286 | 256 | 96,106 | 62,469 | 47.92% |
| m=63,n=6, standard tower | 102400 | 339 | 309 | 144,764 | 96,680 | 44.51% |
| m=63,n=6, compact/in-place | 102400 | 339 | 306 | 144,764 | 97,229 | 45.28% |

For m=63,n=6, seed 4813: raw score 19,818,255,429.02 -> 10,996,696,279.87 -> 10,845,437,698.56. The second candidate costs 549 more average Toffolis than the standard tower but saves three additional qubits and 134 classical bits at complete circuit level; raw score improves another 1.3755%. The portfolio checks circuit identity, exact score formula, parameter / shot / seed matching, reproducible reference and zero value/phase errors, then admits the compact variant only for this research scope. A receipt comparison is not itself authentication.

**Full competition acceptance NOT achieved.** The actual DQI instance is m=4095,n=70,degree=12. Its incumbent optimized file has 900 qubits, 317,271 static Toffoli-like gates, 170,659,752 source operations; SHA-256 a09c7289acd119a4d3832e0ae4a79a65904a2b798942966f1cbf2a56bd21f6b3. The generic Proos–Zalka reference architecture has at least 2*(70+3)*12 = 1,752 quantum coefficient bits before metadata (including pre-existing syndrome registers), so replacing its primitives does not establish a sub-900Q full decoder. The incumbent has specialized in-place projective operations; an inspected 296-block panel had quadratic deltas, no recognizable inverse-with-scaffold. Its root-scan baseline is already highly optimized. R5 attempted 274 local chart compiles: 220 candidates across 74 frames, minimum local width 892, no strict net saving after exit reconstruction, no successful two-coordinate pivots on the actual frames. Packet extension verified 72 actual frames including 4 guards; no increased window or net saving. A separate complete-source guard-fusion scan found zero eligible groups. Do not equate 892 local with a complete circuit width or the reduced raw resource score with the Kaggle aggregate score. Previous reported aggregate 33.94667 is not freshly reverified or superseded.

## Workstream results

| ID | Delivered | Boundary |
|---|---|---|
| R5-01 | simultaneous conditional two-coordinate basis pivot; bounded exact group (6,36,648 states) | real frames no block pivot win |
| R5-02 | persistent compressed chart across balanced guard packets; independent join proof | not global decoder allocator |
| R5-03 | exact bounded-space measured XOR/AND DAG scheduler; independent outcome-phase and fixed-DAG optimum checker | 24 heldout DAGs: 22 strict Toffoli wins; bounded nodes/scratch |
| R5-04 | fraction-free homogeneous Reed–Solomon locator; zero locator inversions; exact GF8 1,079 cases, 128 full-parameter official sampled syndromes, 108 weight 0–35 stress cases | classical locator/root/phase evidence, no complete replacement quantum decoder |
| R5-05 | nested tower inverse/division, independently verified bilinear tensors and exact scaffold cleanup | no rank improvement below 42; real reduced circuit transfer |
| R5-06 | multi-output Shannon XOR/AND synthesis and measured phase DAG lowering | chemistry exact value-table synthesis not arbitrary payload or phase equivalent; rejected cost |
| R5-07 | independent exact certificates for gates, basis maps, guard joins, phase/outcomes, scratch restoration and actual official reference circuits | full incumbent spliced candidate absent |
| R5-08 | matched unmodified official verifier parameterized comparisons, 2 seeds at 102,400 shots | no full competition score or promotion |
| R5-09 | Griesmer rank bounds, exact three-wire permutation graph (40,320 states, 604,800 edge inequalities), independent fixed-DAG 0–1 BFS, mutation rejection | these are restricted-model lower bounds |
| R5-10 | exact value tables for 15 chemistry loaders (2,048 selections each), six inverse-sqrt approximation designs exhaustively evaluated on 3,133,452 positive integers | best chemistry total 33,168 AND vs 3,217 existing Toffoli-like (different models; no improvement); no phase certification or compiled inverse-sqrt replacement |
| R5-11 | evidence-gated recursive portfolio comparing actual standard and compact decoder receipts | research admission only |
| R5-12 | 195 concrete Lean declarations including all 193 tensor basis entries, pivot involution, actual GF8 circuit; fail-closed kernel script and pinned CI | Lean unavailable locally; hosted workflow 51802539303 failed, job log unavailable (404); generated proofs must not be called kernel-checked until CI passes |
| R5-13 | MAG-GRAV minimum-cost experiment design for prediction-interval discrimination, APEDP independent exhaustive checker | exact finite synthetic panels and real arithmetic mutation hypotheses; not a new physical force or measured physical discovery |

Inverse-sqrt 8-bin degree-5 Q30 approximation: maximum relative error 1.04285e-8, zero violations of 2^-24 across the positive integer panel. More precise 32-bin degree-4 variant: 2.31926e-9. Analytic unrounded Taylor tails separated from fixed-point error. Full reversible arithmetic and competition tolerance contract still required. The chemistry extraction explicitly uses zero-initialized payload; arbitrary-payload affine checker rejects nonlinear payload dependence on these inputs. Never silently claim a stronger input domain.

## Reproduction and evidence

Use matching R5 checkouts of axiom-loop, axiom-gtc, non-neural-program-search, science and mag-grav; set PYTHONPATH to their package locations. Python 3.13 for the installed official Kickmix/verifier; authorized competition input must be supplied separately. No protected competition inputs or large circuit binary included.

- `python -m unittest discover -s tests -p test_omega_r5.py -v` from AXIOM-LOOP, with all five repos on PYTHONPATH.
- `python scripts/research/omega_tower_dqi.py --m 63 --n 6 --out standard --seeds 4813 91241` followed by the same command with `--compact --inplace --out compact`. Default 102,400 shots. Receipts in `docs/evidence/omega-r5-dqi-*.json`.
- `python scripts/research/omega_projective_study.py projective.json`; `python scripts/research/omega_cross_benchmark.py /path/to/quantum-lower-qubit cross-benchmark.json` (R2 chemistry fixtures, public verifier and authorized data).
- Native tensor flip search and guard scanner under `scripts/native`; R4 source-window/entry tooling used by R5 block and packet screens. Local chart evidence references R4 fixture provenance rather than assuming independent arbitrary inputs.
- `python proofs/check_omega_r5_lean.py` from science with Lean v4.24.0 installed. Kernel check explicitly fails without Lean. Hosted R5 run 51802539303 failed; job 160148843130 supplied no steps and log retrieval returned 404 BlobNotFound. Root cause unverified.
- `docs/evidence/omega-r5-provenance.json` pins official DQI verifier and source; receipts retain circuit hashes, seeds, exact verifier-reported shot counts, errors and scores.

## Regression and delivery

Nine new R5 tests and 34 previous R2–R4 regression tests passed locally. Code and evidence were committed on the five existing research branches; no stage merge or Kaggle upload was made.

## Continue from here

1. Recognize actual incumbent **projective** bilinear maps from gate dependencies, not naive inverse signatures. Recover exact algebraic contract from complete live subspaces, then synthesize equivalent lower-workspace maps in situ using tower bases. Compare source vs candidate including all basis-change, measurement-correction and exit costs. This is the leading path to a genuinely smaller complete decoder.
2. Fraction-free locator is a classical algorithmic reference, not a proposed 1,752Q implementation. Search in-place homogeneous recurrences with one coefficient bank, borrowed storage, reversible branch predicates and time-space provable bounds; carry basis consistently across adjacent regions.
3. Build whole-source independently verified liveness and phase composition; only accept global peak <=899 (target <=889) with strictly improved matched official full-parameter raw score. Two official full-budget salts at minimum, then official competition aggregate acceptance. Keep incumbent until that succeeds.
4. Replace generic Shannon networks with spectral multi-output shared-product synthesis seeded by actual gate structure, and lower inverse-sqrt polynomial approximations with measured complete circuit cost. Rejection is evidence, not a reason to report a speculative win.
5. Seek stronger multiplicative-complexity bounds for GF(4096); test tensor decompositions beyond local rank-preserving flips. Use calibrated resource allocation, held-out data, counterexample feedback, and independent proof checks.
