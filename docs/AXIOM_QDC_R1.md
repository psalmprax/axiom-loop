# AXIOM-QDC R1 — problem-first quantum discovery compiler
2026-12-27; exploratory runner GPT-6.2. Existing five stage-targeted draft PRs, no production route or competition submission changed. No independent cold reviewer, external SDK or hardware benchmark. See the [pre-run plan](AXIOM_QDC_R1_PLAN.md).

## Architecture
AXIOM-LOOP owns a versioned problem and receipt API; SCIENTIA-X recovers ANFs, locally adaptive algebraic factors, Shannon XAGs and sparse invertible output-coordinate transforms; AXIOM-GTC lowers independent/shared monomials, rank-factorized joint quadratic forms, nonlinear-only grouped XAG schedules, and borrowed-bit recursive commutators; MAG-GRAV proposes abstract line/ring/grid placement and actual SWAP routing, including retained placement and spanning-tree restoration. APEDP independently replays signed unitary semantics on the declared subspace, graph legality, clean scratch, arbitrary target restoration, exact phase, cost and circuit digests. The coordinator keeps an exact-certified Pareto portfolio and selects by explicit lexicographic objectives and width/Toffoli/depth caps. Unsupported, duplicate, over-bound or rejected candidates remain visible. Verification is separate code, authored by the same runner, not cold review or cryptographically signed admission.

Contract `axiom.qdc.problem/v1`: xor/phase Boolean tables, 1–12 inputs, 1–16 outputs (one for phase); bilinear/bilinear_phase square coefficient tensors of dimension 1–24 and output projections. Integer truth tables may be passed as hex strings. Optional existing source circuit in gate IR is independently checked; `redesign_circuit` extracts and certifies a compatible Boolean contract without providing tables. Gates are X/CX/CCX/Z/CZ/CCZ/SWAP/NEG, not arbitrary unitaries; targets may start in arbitrary superposition and clean scratch must be returned to zero. The normal verifier packs every input assignment with symbolic affine arbitrary-target masks; nonlinear target controls trigger full input/target bitset verification up to 16 total data bits. Wider nonlinear target cases are unsupported rather than treated as valid. 128-wire logical cap; 200,000-gate cap. Width reflects declared wires, not physical hardware count.

Borrowed-bit commutator A B A B is a width-conscious candidate generator: A toggles a borrowed bit by P, B conditions a target operation on borrowed*Q, so the two B actions cancel the initial dirty bit and leave P*Q. Subcalls restore other wires; verifier explicitly checks actual complete gate semantics. It is not a DQI 889-qubit claim.

## Reproducible results
52 generated mathematical problems (12 quadratic, 12 cubic, 12 small arithmetic, 8 arbitrary Boolean, 8 phase). All 52 compiled with both unrestricted and baseline-width caps; 46/52 compiled with zero clean scratch, 31 of these use the borrowed-bit route. All 168 serialized selected receipts (52+52+46+2 actual tensor+16 routed) were independently replayed after reading the raw JSON. The remaining six zero-workspace phase tasks were unsupported in the attempted portfolio, not mathematically proved infeasible.

| Mode | Feasible | Direct ANF Toffoli-like total (same feasible cases) | Selected Toffoli-like total | Direct total gates | Selected total gates |
|---|---:|---:|---:|---:|---:|
| Unrestricted | 52/52 | 4266 | 1102 | 4462 | 5560 |
| Width capped at direct reference | 52/52 | 4266 | 2721 | 4462 | 3757 |
| No clean scratch | 46/52 | 4190 | 5140 | 4332 | 6320 |

Unrestricted saves 74.17% Toffoli-like relative to the direct reference, but increases width in 32 and total gate count in aggregate. The fair fixed-width comparison saves 36.22% vs direct and 1.16% vs the stronger shared-ANF reference (2753); selected gate count is down 15.80% vs direct. No width increase on the fixed-width panel. Zero-scratch trades gates for width, not blanket superiority. 942 distinct candidates certified in unrestricted runs, 177 exact duplicates, 6 unsupported, 3 exceed verifier width. No exact rejects in this panel; malformed and altered-gate tests exercise rejection. Synthetic panel not locked independent blind evaluation.

Two actual DQI tensors, verified against the stronger of two fixed original-order projective-chart compiler references from the previous research method. Only arithmetic regions, not the complete decoder, and not necessarily the installed R10 local blocks:
| Tensor | Reference gates | QDC gates | Ref/QDC depth | Toffoli-like | Width |
|---|---:|---:|---:|---:|---:|
| GF(2^12) | 576 | 553 | 193 / 163 | 42 unchanged | 36 unchanged |
| GF(2^24) | 2223 | 2223 | 607 / 607 | 99 unchanged | 72 unchanged |

Four problems under line and grid, eight comparisons: routed direct reference totals 1022 gates; Toffoli-first 2718 gates but 140 Toffoli-like vs reference 392; gate-first selects 838 gates, 277 Toffoli-like. These are portfolio comparisons at the candidate's declared width; graph models are abstract and allow connected-triple CCX/CCZ, not real processor primitives. They demonstrate that optimizing only nonlinear counts can harm routing cost. The retained-layout route competes against swap-back, with actual layout restoration checked. No measured hardware speed, noise, fidelity, fault-tolerant cost, or universal optimality claimed.

## Validation
14 new focused tests pass across the five repositories; the pinned AXIOM-LOOP research suite passes 178; APEDP prescribed 315 tests pass (185 warnings), repeated after dirty-target verification changes. Prior Lean proof coverage unchanged; no new Lean formalization is claimed for QDC. External QASM parser / SDK not installed; export is syntactically generated but not independently executed in external SDK. Hosted CI must still be checked before merging. Existing 900-qubit full decoder and competition receipt are unchanged.

## Usage
Run with the five sibling repos on PYTHONPATH as in `scripts/test_research_projects.sh`.
```bash
python -m axiom_loop.research.omega_qdc docs/examples/qdc-problem.json /tmp/receipt.json --qasm /tmp/circuit.qasm --max-width 5 --orders 2
```
The example generates a five-qubit, 4-CCX + 2-CX oracle for two shared cubic output functions with no clean scratch. See [problem](examples/qdc-problem.json), [receipt](examples/qdc-receipt.json), [OpenQASM 3](examples/qdc-circuit.qasm). QASM output does not encode preconditions or layout alone; preserve companion receipt, including qubit mapping. `--topology line|ring|grid`, `--objective gates,toffoli_like,width,depth`, `--max-toffoli` and `--max-depth` control design. For API source-only redesign, `redesign_circuit({'width':5,'gates':...}, inputs=3, outputs=2)` recovers the compatible contract. All candidates satisfy the selected contract before admission.

Reproduce benchmark: `python scripts/research/omega_qdc_benchmark.py MODELS.json benchmark.json example.qasm` with authorized recovered actual DQI model file. Exact dataset hash recorded. [Summary](evidence/qdc-r1-benchmark-summary.json) and [compressed full raw receipts](evidence/qdc-r1-benchmark.json.gz). Run independent APEDP `verify_receipt` on any successful receipt. Source-only format is internal gate IR, not an arbitrary QASM importer. No protected heldback data was accessed.

## Next stages
Expand beyond monomial signed oracles to Clifford/non-Clifford arbitrary basis transformations and program composition; integrate problem-specific algorithms and actual hardware gate sets/noise; replace speculative connected-triple legality with device-native decomposition and measured validation. Extend bounded dirty ancilla synthesis to global DQI arithmetic schedules and independently rerun full official simulator if a new complete candidate emerges. Add blind external comparison and controlled compute-budget self-improvement; this R1 portfolio selection is not evidence of genuine RSI.
