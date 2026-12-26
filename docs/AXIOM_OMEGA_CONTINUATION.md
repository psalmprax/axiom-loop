# AXIOM-OMEGA — R4 closeout and R5+ research charter

Checkpoint date: 2026-12-25. This document is the collective continuation index, not a declaration of a new discovery or an approved competition submission. Existing R1 research PRs target stage. Keep the incumbent submission until an entire replacement is independently shown to improve the official score.

## 1. Exact restart point

The following are the inspected **R4 checkpoint commits**, not the advancing heads of the documentation commits. Do not mix incompatible branch snapshots.

| Repository | R4 checkpoint commit | Existing PR | Responsibility |
|---|---|---|---|
| SCIENTIA-X (non-neural-program-search) | 82043d4ae25e4678ce07e0d49b2041e5725575eb | [#53](https://github.com/psalmprax/non-neural-program-search/pull/53) | Algebraic search and exact allocation planning |
| AXIOM-GTC | 0483cc77110c34772459ae882e0085b8c22029f6 | [#5](https://github.com/psalmprax/axiom-gtc/pull/5) | Reversible compiler and concrete arithmetic |
| AXIOM-LOOP | ea7a5d5b2dccd87bfa6238ed6a1906aa883a2566 | [#5](https://github.com/psalmprax/axiom-loop/pull/5) | Campaign, accounting, admission and reproduction |
| APEDP (science) | ffd46a19fce7cc1cc663a15b92099dd7f0d488dd | [#99](https://github.com/psalmprax/science/pull/99) | Independent proof and counterexamples |
| MAG-GRAV | 556873c83f2bcbf0a1f0b1bce30dc3a663fdffe3 | [#3](https://github.com/psalmprax/mag-grav/pull/3) | Separately validated hypothesis/experiment design; not required for DQI correctness |

Branch for all: `research/axiom-omega-r1-20261225`. Start with [R1](AXIOM_OMEGA_R1.md), [R2/R3](AXIOM_OMEGA_R2_R3.md), [R4](AXIOM_OMEGA_R4.md), [R4 receipts](evidence/omega-r4-receipt.json), [R4 exact whole-circuit recipe](evidence/omega-r4-whole-recipe.json), [machine-readable continuation checkpoint](evidence/omega-continuation.json). Recheck branch heads and test dependencies before edits; do not overwrite newer work.

### Verified boundary of progress

| Measure | Observed |
|---|---|
| Multi-chart screen | 74 real entry frames, 351 attempts, 259 cost-neutral variants, 214 with pivots, 54 past earlier window |
| Lowest **local** physical width | 892 (8 omitted logical coordinates); not a whole decoder |
| Joint exit reconstruction | 2,119 -> 169 local CCX across 74 frames (-92.02%); zero strict net wins after charging all costs |
| Compiled whole DQI | 900 qubits; 64 nonoverlapping patches, 57 pivots, 317 source-implied entry equations, 16,384 paired legal-entry states |
| Full file ops | 170,659,752 source -> 170,661,968 candidate |
| Candidate source SHA-256 | a09c7289acd119a4d3832e0ae4a79a65904a2b798942966f1cbf2a56bd21f6b3 |
| Candidate binary SHA-256 | d5cb5f64f0bdffd14e34f5957ac15605b3229320500095aec15d241c65fc1f88 (byte-exact regeneration) |
| Official callback verification, adapted serial runner | 4,096 shots per salt A and B, zero observed value/phase errors in both |
| Fixed-seed paired salt A cost | 315,403.5305175781 mean Toffoli and raw task score 762,541,097,070.2734 on both incumbent and candidate |
| Local tests | 36 R4 + prior regression tests passed (13 new, 23 rerun) |
| Lean | 104 R2 statements + 5 R4 Boolean identities; Python checks passed, **Lean kernel not certified** |

The unmodified official CLI was killed (exit 137). The adapted runner preserves official task generation, simulator callbacks, confidence functions and score formula, while skipping the unscored reaction-depth diagnostic. Default 102,400-shot evaluations and actual leaderboard certification not performed. The user-reported combined score **33.94667** has not been beaten by evidenced results; raw task scores are not directly comparable to that score. The lower raw DQI score on salt B is not an improvement over A, because they sample different inputs.

Earlier R27 ledgers projected 4,879,750 source steps above 889 after hypothetical local coverage; R3 refined the 900-only residual to 1,197,696 steps across 3,274 ranges (see [exact residual ranges](evidence/omega-r3-residual900.json), half-open source-operation indices). R4 selected an additional projected 2,686 peak steps at zero cost. These projections are **not** a global allocation and cannot be summed as independently realized savings. Do not restart by claiming 892 or 889 as the whole width.

### Negative results to preserve

- 8,059 unconditional affine-normalized shear source blocks (250,259 CCX): no strict net wins. Terminal HMR/dead-direction screens on 15,379 blocks (230,802 CCX): no admitted candidate.
- R4 virtual HMR is validated on synthetic charts, but none of the real cost-neutral variants used its external random reservoir; no reservoir operation was included in the whole candidate.
- Inverse-square-root R2 36-qubit file: primitive operations 33,447 -> 28,564; unchanged supported costed operations (1,460), unchanged width. Local all-legal-input one-shot verification is not the default 64-shot evaluation. Chemistry angle-loader panel (15 files): static Toffoli 3,217 -> 3,217.
- Prior full replacement R17 (7,617 qubits) and projected R27 compositions are not admissible submissions. Avoid repeating brute-force root inversions, local width claims with uncharged reconstruction, or unpaired sampling comparisons.

## 2. Research objectives and acceptance order

The next research phase should optimize a *whole computation*, not maximize the number of isolated local rewrites. The mathematically safe path is to change representations, recover only what future computation needs, and prove that the new circuit realizes the complete required phase and cleanup condition.

| ID | Priority | Workstream (all proposed / open) | First concrete experiment / admission criterion |
|---|---|---|---|
| R5-01 | P0 | Conditional simultaneous nonlinear pivoting | Enumerate 2–3-coordinate dependent-output permutations for invariant controls. Prove a bijection for every legal control assignment; compile in place; independently check symbolic inverse and arbitrary signed-phase states. Screen the 74 real R3/R4 frames, compare against single-coordinate pivoting including transition cost. |
| R5-02 | P0 | Persistent global chart allocation | Extend the chart state with logical-to-physical allocation, clean/borrowed slots, outstanding phase/guard effects and live outputs; advance through full entry/exit boundaries without free wrapper qubits. First compile the longest residual peak region, then all source ranges; certify operand bounds and physical width <=899, stretch <=889. |
| R5-03 | P0 | Measurement-aware reversible scheduling | Use a dependency graph of versioned values and legal HMR/phase corrections. Compare a bounded-space reversible pebbling baseline, adaptive recharting, and hybrid recomputation on held-out real regions under identical gate/space budgets. Any fresh random bit must be independently generated, costed, and included in a valid whole-circuit channel certificate. |
| R5-04 | P0 | Algorithm-level Reed–Solomon decoder redesign | Reconstruct the exact official function. Compare implicit Bezout/in-place incumbent, inversionless projective BM, and displacement/structured syndrome recurrence as competing candidates (prior naive projective root-scan failed). Exhaustive small-field + adversarial GF(4096) tests including singular denominators, all supported weights and restoration. Only compile a measured Pareto improvement. |
| R5-05 | P0 | Algebraic tensor discovery for shared field operations | Start from verified 42-term GF(4096) multiplication certificate, not naive 144 products. Search rank <42 or joint multi-output product/quotient/phase fusion at lower realized cost. Include linear basis changes, inverse cleanup, scratch and conditional execution. Check all 144 tensor basis pairs and independent random/all-zero boundary cases. Rank alone is not final gate cost. |
| R5-06 | P0 | Exact phase-function / XAG synthesis | Analyze complete required syndrome-to-phase map on legal subspaces; synthesize shared XOR-AND graphs with phase-aware uncomputation; compare SAT/SMT-certified minimum small-cut complexity against existing ANF/polar decomposition. Never substitute phase-only equivalence when the official task requires nontrivial output values or restoration. |
| R5-07 | P0 | Whole-circuit compositional certification | Add an independent streaming proof consumer for chart transitions, register/operand accounting, guarded classical effects, HMR outcome distributions/conditional phase, and final restoration. Reject corrupted proofs, missing inverse, output mutation, altered guards and correlated fake randomness. Full serialized KMB checks and differential tests must pass before official runs. |
| R5-08 | P0 | Score-gated benchmark campaign | Generate complete physically allocated candidates. Fix source, verifier, RNG seeds, batch and shots. Paired score-component screening, then default-budget official verification across >=2 independently predeclared salts against the incumbent. Require actual strict raw score superiority, no unacceptable error, and unchanged or better other tasks. Confirm combined leaderboard score only from actual Kaggle result. |
| R5-09 | P1 | Synthesis lower bounds and counterexample-guided search | Exact bounded SAT/SMT enumeration over small subcircuits; produce checkable UNSAT/proof receipts when declaring an optimum. Use bounds to stop futile search and CEGIS to repair singular cases. No extrapolation of small-cut optimality to the full decoder. |
| R5-10 | P1 | Cross-benchmark arithmetic discovery | Inverse-square-root: fixed-point approximant and reversible rounding/carry redesign, full legal-domain grid and default shots. DFTHCSOS: structured shared angle table/phase-function representation with exact supported output and phase semantics, all required instances. Compare official cost, not raw gate reductions. |
| R5-11 | P1 | Self-improving scientific compiler with evidence memory | Collect typed obligations, negative results, exact rules, counterexamples and resource receipts. Learn/rank proposals from prior experiments; never let a proposer certify its own output. Compare held-out families, equal wall-time/search-node budgets, deterministic strongest baseline and leave-one-repository-out ablation. Quarantine regressions. |
| R5-12 | P1 | Kernel-checked generalized mathematics and reproduction | Run pinned Lean 4.24.0 verification of existing proofs plus general pivot/permutation lemmas, channel assumptions, finite-field tensor equality and composition lemmas. Require actual kernel return code 0, no sorry/admit or new unexplained axioms, checked theorem statements and artifact hashes. Keep independent executable verifier active. |
| R5-13 | P2 | Scientific discovery transfer beyond VQCC | Explore proof-carrying algebra, symbolic tensor contraction and resource-constrained experiment design on separate public benchmark families (not AI accelerator performance claims or speculative gravity). MAG-GRAV may provide experimentally testable distinguishability/identifiability criteria, not quantum-circuit correctness. Require blind holdouts and measurable improvement over baselines. |

## 3. Mathematical starting points

**Multi-coordinate pivot (hypothesis, not a new experimental result).** For fixed retained variables y, replacing a materialized bit x with an omitted bit f(x,y) is one-to-one on the full retained chart iff f(0,y) XOR f(1,y) = 1 for every y. Thus a nonunit derivative cannot be repaired by an arbitrary single-coordinate swap. Instead seek a vector map of k retained physical coordinates to k virtual outputs that is bijective for every legal y. Example: with invariant control a, u=x XOR a(x XOR z), v=z XOR a(x XOR z). For a=0 this is identity; for a=1 it swaps x,z. The pair is invertible even though neither output has an unconditional unit derivative along either input. Lower via a controlled swap or another independently defined decomposition. Charge its actual competition gates. This is a minimal test of the architecture, not evidence that these exact relationships occur at a useful DQI boundary.

**Global allocation.** A state consists of the source position, logical values in materialized/virtual coordinates, physical slot map, phase function, classical branch state, and proof obligations. A transition is admitted only if it preserves channel semantics on the certified entry domain and emits legal operations within the selected width. For the existing source, 840 registered qubits and 60 scratch positions means a target of 889 leaves 49 scratch slots if the registered layout is preserved. Borrowing a registered wire requires a proof of restoration, not counting it twice. Interval selection remains a heuristic; adjacency must be checked with chart-compatible boundaries. Never allocate 900 even briefly and report a smaller maximum afterward.

**Cost budget.** The inspected verifier computes raw DQI score as repetition_overhead(error_bound) * Q^2 * mean executed Toffoli. Smaller is better. At the observed paired R4 source mean of 315,403.5305, and *only assuming equal overhead/error confidence*, the following break-even budgets apply.

| Q | Strict-improvement threshold for mean Toffoli (rounded) | Allowed increase vs reference | Budget for 1% raw improvement |
|---:|---:|---:|---:|
| 899 | 316,105.6 | 0.223% | 312,944.5 |
| 895 | 318,937.4 | 1.120% | 315,748.1 |
| 892 | 321,086.4 | 1.802% | 317,875.5 |
| 889 | 323,257.1 | 2.490% | 320,024.5 |
| 888 | 323,985.5 | 2.721% | 320,745.7 |

These are arithmetic planning bounds, not measured candidate scores or a guarantee of higher combined leaderboard score. For promotion, compare actual error-dependent paired raw scores with adequate sample sizes. A drop in raw unweighted primitives is not necessarily a score improvement.

## 4. Execution order and stop conditions

1. **Foundation:** R5-01/02/03/07 in one verified allocation pipeline, driven by residual peak regions rather than randomly selected easy windows. Establish a physically compiled <900 target before optimizing for 889. Test encoders, joins, scratch restoration and reverse schedule. R5-12 can proceed independently on a working Lean system.
2. **Competing architecture:** R5-04/05/06/09 work as separate search hypotheses. Use fixed search budgets; rank proposals by measured net width and expected executed Toffoli, then by time/primitive counts. Freeze hold-outs and record null outcomes. No repeated search of exhausted shear/HMR hypotheses without changed assumptions.
3. **Integration:** combine only independently certified compatible transformations; do not add overlapping savings. Rebuild the entire file and reproduce its digest. R5-08 uses paired default-budget verification only after cheaper screening establishes real score headroom.
4. **Transfer:** run R5-10/11/13 with controlled baselines. Test whether knowledge persists across field widths, decoder stages and problem families; avoid attributing the result to all repositories without ablation.

Hard failure conditions: changed benchmark semantics, source/fixture hash mismatch, unproved domain restriction, virtual phase loss, random measurement dependency, scratch/register leakage, overwidth physical operation, compiler/checker disagreement, cost tie/regression, incomplete official evaluation. Record rejection cause and minimized counterexample. Limited environment availability is a separate blocker, not proof or implementation success.

## 5. Reproduction and handoff

The reference reader and bit-sliced simulator sources needed by the R4 whole-file recipe are now preserved under `research/omega/reference-tools/r2` and `r25`. They are exact historical source copies. Their unrelated historical CLI modes require earlier R25 assets; the R4 splice uses only reader/sim functions and needs no R25 compile artifacts. Copy these files into a writable benchmark workspace, place the authorized pinned `r2/dqi-optimized.kmb` there and verify SHA-256 before use. Do not commit the ~1 GB benchmark input or output. Keep at least several GB of temporary space. See [R4 instructions](AXIOM_OMEGA_R4.md) for the actual splicer command, native entry-audit build and official Python 3.13 verifier configuration. Pin verifier and Kickmix SHA-256 in checkpoints; resume only exact identity matches. The prior source installation is an external input, not distributed here.

Run Python regression tests with sibling repos on PYTHONPATH. Lean proof artifacts and the pinned checker live in science at `proofs/`; hosted R4 kernel job [run 51788493060](https://github.com/psalmprax/science/actions/runs/51788493060) concluded failure with no accessible job trace in the prior session. Do not claim proof checking until observed success. No stage merge or submission in the documentation checkpoint.

Next report must list each workstream status separately: proposed / implemented / independently verified / complete physical compilation / default-budget verified / official leaderboard confirmed. Include source and output hashes, commands, seed/budget, elapsed time, cost components, proofs and rejected hypotheses. Every new candidate must trace to its parent.

## 6. Literature map (research inspiration, not demonstrated AXIOM results)

- Jordan et al., [Optimization by decoded quantum interferometry](https://doi.org/10.1038/s41586-025-09527-5) (Nature 2025). Required decoding semantics; algorithm-level refactoring must preserve them.
- [Verifiable Quantum Advantage via Optimized DQI Circuits](https://arxiv.org/abs/2510.10967) (2025 preprint). Relevant prior implicit Bezout access and in-place decoder architecture; compare against it rather than claiming an already-known idea as our discovery.
- Paradis, Bichsel, Vechev, [Reqomp: Space-constrained Uncomputation for Quantum Circuits](https://doi.org/10.22331/q-2024-02-19-1258) (Quantum 2024). Strong external reversible scheduling baseline to adapt with legal KMB guards/HMR.
- Meuli, Soeken, De Micheli, [Xor-And-Inverter Graphs for Quantum Compilation](https://doi.org/10.1038/s41534-021-00514-y) (npj Quantum Information 2022), and Meuli et al. [multiplicative complexity](https://arxiv.org/abs/1908.01609). Boolean synthesis alternatives; reported Clifford+T savings are not automatically KMB score improvements.
- Gidney, [Halving the cost of quantum addition](https://doi.org/10.22331/q-2018-06-18-74) (Quantum 2018). Temporary logical-AND and measurement uncomputation concepts; incumbent already employs HMR so compare actual added benefit.
- Ballet and Rolland, [Multiplication algorithm in a finite field and tensor rank of the multiplication](https://doi.org/10.1016/j.jalgebra.2003.09.031) (Journal of Algebra 2004). Interpolation-based bilinear algorithm search; no claim that rank <42 for our chosen basis has been achieved.
- Huang et al., [Equivalence Checking of Quantum Circuits via Path-Sum and Weighted Model Counting](https://arxiv.org/abs/2604.24504) (2026 preprint). Candidate independent verifier for small supported unitary fragments. Measurements and classical guards must additionally be modeled; not a turnkey proof of this decoder.

The charter deliberately excludes unverified claims about Bohmian mechanics providing a computational shortcut, state discrimination yielding deterministic decoding, or gravity manipulation. Such ideas can inspire exact mathematical transformations only when the original task contract and independent validation are preserved.

## R5 checkpoint (2026-12-25)

See [AXIOM_OMEGA_R5.md](AXIOM_OMEGA_R5.md) and its pinned `docs/evidence/omega-r5-*` receipts. Nested tower-field inverse/division and a second in-place compact iteration passed independently checked arithmetic and the unmodified official verifier on reduced DQI instances (306 vs 339 qubits, 45.28% lower raw score, two 102,400-shot seeds). Full-size incumbent remains 900 qubits; no Kaggle promotion. Next target is projective bilinear map recognition and in-situ synthesis within the optimized incumbent, not the much wider generic reference decoder. Read the R5 negative results before starting new work.

## R6 checkpoint (2026-12-25)

See [AXIOM_OMEGA_R6.md](AXIOM_OMEGA_R6.md) and `docs/evidence/omega-r6-*`. Recovered exact actual source field isotopies for 208 GF(2^24) and 75 GF(4096) regions, directly integrated tower arithmetic into 230 disjoint actual regions, and selected a 260-block hybrid with 495,772 fewer instructions than the 900Q incumbent (655 above R7 instruction savings). Matched full-parameter reduced-budget official score components tie; no full-budget/leaderboard improvement or 889Q decoder. New triple-coordinate pivots and Chien reference support future work but no global allocation. Continue with recovered field tensor interfaces and independent nonlinear cost/width proof; preserve incumbent.

## R7 checkpoint (2026-12-26)

See [AXIOM_OMEGA_R7.md](AXIOM_OMEGA_R7.md) and `docs/evidence/omega-r7-trace-summary.json`. Verified weighted subfield trace projections across 283 actual multipliers; 69 degree-24 blocks have natural half-register matches (156 interfaces). Exact local 24-to-12 output projection requires 84 CCX/60 qubits, versus 99 CCX/72 qubits for a full product; scalar phase requires 0 CCX. The new clean-product uncompute contract is branchwise exact but no actual target satisfied the proven clean-output boundary requirement (5,892 probes; zero), and no safe arity or commuting-pair reduction was found. All five repositories updated on the research branch; 14 new regression tests pass. No whole-decoder change, no new official score, no Lean kernel receipt. Continue with consumer-row-space tracking and phase-only/clean-output proofs across actual compute/use/uncompute intervals; prioritize exact global 889Q allocation and retain incumbent, do not claim local width as global.

## R8 DARPA checkpoint (2026-12-26)

See [AXIOM_OMEGA_R8_DARPA.md](AXIOM_OMEGA_R8_DARPA.md) and [the 79-publication experiment matrix](evidence/darpa-r8-experiment-matrix.csv). Original generic implementations; 10 records mapped to experiments on real repository artifacts, 45 to bounded proxies, 24 untested/hardware/out-of-scope/review only. No patented hardware or claims reproduced. A new complete DQI same-interface splice eliminates **504,128** instructions (8,356 beyond R6), 266 independently verified source blocks, candidate SHA-256 `26b3b8ab12238d81b27d46716ccdf80542445362e0fd02022b116726e48769e4`. 900 qubits and costed gates unchanged, score not measured. Multi-anchor rectification 47/48 injected single faults (one anchor 18/48); exact structural proof reuse saves 13,104 checks, equal-budget adaptive arms tie strongest fixed policy. Fixed measurement-delimited lifetime coloring requires 60 scratch slots. 18 new plus 14 R7 regressions pass. Continue from R8 prioritized next steps, especially nonlinear global 889Q allocation and official score; retain stage and incumbent.
