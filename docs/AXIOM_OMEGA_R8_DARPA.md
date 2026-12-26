# AXIOM-OMEGA R8 — DARPA-inspired research program
**26 December 2026 | all five repositories | research branches only**

## Scope and evidence standard

The supplied catalog contains 79 publication identifiers, not necessarily 79 unique patent families. It is not a complete DARPA patent census. The original source documents and funding statements were cataloged previously. This round tests *original, generic algorithms inspired by the stated research topics*, not the patented inventions themselves, their legal claims, reported performance, or physical implementations. Related records share experiments. The catalog is preserved verbatim (SHA-256 `c5ce54f946417ecdf8d9b356f0dd6e99ded59d8c4189178fd869e87f67685b0c`).

- [Original catalog](evidence/darpa-catalog-20261226.csv)
- [Complete publication-by-publication experiment matrix](evidence/darpa-r8-experiment-matrix.csv): 79/79 dispositions, priority, mapping, evidence scope, next test, and source URL.
- 10 publication records map to actual-repository-artifact experiments; 45 map to bounded generic software/synthetic/analytic proxies; 20 require physical hardware/measurement, 3 are outside current scope, and 1 is review-only. **55 records have some experimental evidence, not 55 independent tests or patent validations.**
- Related primary documents reviewed include [hypothesis generation](https://patents.google.com/patent/US20230281490A1/en), [symbolic rectification](https://patents.google.com/patent/US20240346106A1/en), [learning-based scheduling](https://patents.google.com/patent/US11966776B2/en), [resource sharing](https://patents.google.com/patent/US20260236651A1/en) and [hierarchical sparse multiplication](https://patents.google.com/patent/US20220374496A1/en). The experiments below do not reproduce the specific claimed architectures or treat a patent as performance evidence. Review relevant claims/licensing/status before product integration.

## Strongest result: complete actual DQI circuit

Source SHA-256 `a09c7289acd119a4d3832e0ae4a79a65904a2b798942966f1cbf2a56bd21f6b3`, from the authorized saved candidate. R8 reuses actual source tensor models and replays the prior R6 tower compiler arm, plus four fresh sharing/order variants. Each alternative has exact bilinear ANF verification, the selected same-interface replacement is independently checked against the actual source block and the full KMB is spliced and read back.

| Resource | Pinned incumbent | R6 hybrid | R8 full source splice |
|---|---:|---:|---:|
| Qubits | 900 | 900 | 900 |
| Static total Toffoli-like gates | 317,271 | 317,271 | 317,271 |
| Instructions | 170,659,752 | 170,163,980 | **170,155,624** |
| Instructions eliminated vs incumbent | 0 | 495,772 | **504,128** |
| Admitted replacement regions | — | 260 | 266 |

R8 eliminates 8,356 more instructions than the reconstructed R6 hybrid, with unchanged width and costed gates. Selected regions have 23,028 costed gates before and after. Exact source-block ANF passes for 266 replacements and non-quantum metadata columns are byte-identical. Candidate SHA-256 `26b3b8ab12238d81b27d46716ccdf80542445362e0fd02022b116726e48769e4`.

This is a genuine instruction-count improvement **not a demonstrated speedup or Kaggle score gain**. No official verifier binaries were available; no full-budget salt or leaderboard score was rerun. The 900-qubit candidate has not been submitted, and the reported aggregate 33.94667 remains unsuperseded.

## Experiment results

| ID | Technique | Scope/results | Decision |
|---|---|---|---|
| D01 | Multi-anchor field rectification | Actual 48 single-cell / 16 double-cell fault injections. One-anchor 18/48, eight-anchor 47/48; zero double-fault accepts under one-edit limit. Independent exact field proof, not globally unique repair. | Retain as bounded fault-recovery primitive; compare compute budgets. |
| D02 | Theory-constrained sparse discovery | 32 synthetic oscillator tasks, 400 out-of-domain test points per task. Mean RMSE dense OLS 1.979, best sparse 1.236, constrained 1.236. The stronger sparse baseline ties; 32/32 forced-model rejections, exact declared dissipation sign. | Keep theory gate, not accuracy-superiority claim. |
| D03 | Moving rectangular parity frames and phase bank synthesis | 283 actual full interfaces. Phase-only local gates 222,664 → 86,962; 69 natural half-register projections 217,118 → 80,681. All compiled outputs independently verified. Whole decoder exact splice above. | Promote to research compiler library; projected contract not whole-decoder substitution. |
| D04 | Structural evidence reuse | 243 exact unique tensors / 283 interfaces; 40 content-key hits. 130,608 → 117,504 basis checks; full immutable tensor equality, not hash trust. | Reuse only mathematical tensor proof; per-block/guard proofs remain separate. |
| D05 | Evidence-guided arm selection | 227 training / 56 test regions, identical tensor groups never cross split; exactly two arms per test. Best fixed and degree-conditioned arm sets both choose original/reverse; 105,101 instructions on held-out set, tie. All-five oracle 105,049 uses a larger search budget. | Reject adaptive-superiority claim; strongest fixed policy wins on simplicity. |
| D06 | Probability/confidence calibration | 41 train / 23 held-out fault trials, content-group split. Brier raw 0.1196, constant 0.2141, binned/Laplace 0.00455. Very small and synthetic fault distribution. | Keep as exploratory calibration; no general reliability claim. |
| D07 | Measurement-delimited scratch interval allocation | Full pinned source; 24,845 conservative intervals, 24,818 unguarded HMR resets, 1,345 guarded resets not released. Independent interval coloring proves exactly 60 slots for these fixed lifetimes; all overlap at instruction 112,459,647. | No 889Q via simple reuse; only a bound within this fixed model. |
| D08 | Hierarchical sparse storage proxy | CPU 1024×1024 block matrices, 16 RHS, 16×16 blocks. BSR uses less storage than CSR at all three densities; CSR faster than BSR in all three measured cases. Dense beats sparse at high density; conversion overhead reported. | Choose layout by measured end-to-end cost; no BSR universal gain. |
| D09 | Algebraic elimination | 50,000 fixed 2-variable linear algebraic stages; residual ≤6.67e-16; median direct 5.80 ms vs elimination 0.171 ms in final run. | Retain for supported constant algebraic blocks; not a general DAE solver benchmark. |
| D10 | Matrix-free stencil | 192×192 periodic stencil; identical numerical outputs, omits 2,359,300-byte sparse operator. Runtime advantage varies across replay; final run 0.141→0.103 ms. | Memory win; no universal speedup claim. |
| D11 | Packed binary scientific matrix kernels | 283 actual GF12/GF24 scalar bilinear coefficient matrices, 256 sample vectors/matrix, exact parity equality. Final single-thread CPU median including matrix and input pack: GF12 4.168→1.062 ms, GF24 29.892→7.775 ms. Storage 241,200→80,400 and 1,397,760→232,960 bytes (inputs+matrix only). | Retain CPU scientific kernel; no GPU/accelerator certification. |
| D12 | Quantum logical/physical accounting | Actual 283 phase blocks, line-layout swap-out/back proxy: separate banks 1,326,692 modeled swaps vs interleaved 2,316,660 (worse). Ideal 3-qubit bit-flip repetition code at p=.01: X error .000298; Z error .029404, fully correlated X error .01. | Physical FT overhead separate, no fault-tolerance or routing performance assertion. |
| D13 | Spectral reference | 4-dimensional Hermitian model; spectral weight and first moment sum rules agree ~1e-15, classical exact diagonalization only. | Reference for future quantum sampling. |
| D14 | Conventional synthetic metrology | 128 seeds: vector calibration error 0.1383→0.0260 (all 128 improve), damping fit 0.01975→0.00369 (117 improve). Scalar error worsens 0.0001087→0.0001253 (63 improve), nominal 95% interval coverage 96.1%. | Retain vector/damping tests, reject scalar universal improvement; no physical sensor result. |
| D15 | Multiscale design search | 32 synthetic smooth quadratic surfaces, 128 evaluations/arm; mean best 0.001695 vs random .013304 and grid .017094, 29/32 wins against each. | Candidate for validated design tasks; no FPGA/real-part claim. |
| D16 | Exact Boolean permutation synthesis | 64 synthetic 3-wire circuits, 768→321 gates, 149→85 CCX with existing exact graph search; all permutations restored. Unateness measured, no patented algorithm claim. | Existing method verified on bounded tasks. |
| D17 | Graph features | 48 synthetic path/cycle/star cases, all classified by degree invariants. Trivial family-specific classifier. | Screening only; no general topology-discovery claim. |
| D18 | Mechanical energy audit | Externally driven damped oscillator integration: 26.3834 input work, 16.9373 extracted, 8.1299 dissipated, 1.3161 stored; max balance residual 3.9e-9. | Retain external energy accounting; no self-contained propulsion/levitation. |
| D19 | Nonnegative inverse spectrum | 32 synthetic reference-mixture datasets; coefficient error 0.30688→0.07322, 32/32 wins. | Candidate for real spectral data, not atomic-structure identification. |
| D20 | Experiment dependencies/falsification | Actual 12-tensor mutation panels: 6,912 possible probes → 36 selected; intentional alias remains unseparable in all 12. Exact finite optimum checked after mask reduction. Dependency ledger rejects score promotion when prerequisites not met. | Retain exact finite evidence management. |
| D21 | Subgroup audit | Single-fault GF12 recovery 24/24, GF24 23/24. Fault-injection subgroup audit only, not demographic or general deep-learning fairness. | Extend sampling and don't infer causality. |

Timing results are CPU medians from one environment and can vary with contention; all baseline/candidate outputs are checked. Packing costs are measured separately and included in D11 totals, but peak temporary memory and hardware bandwidth/energy are not measured. Replaying all scientific tests may produce different timings. Synthetic models are explicitly limited to their generating assumptions; no physical experiments or patent-architecture validations were performed.

Evidence: [dataflow](evidence/omega-r8-dataflow.json), [rectification/calibration](evidence/omega-r8-rectification.json), [scientific and quantum proxies](evidence/omega-r8-science-all.json), [fixed-lifetime proof](evidence/omega-r8-lifetime-proof.json), [research admissibility DAG](evidence/omega-r8-evidence-dag.json), [coverage and tests](evidence/omega-r8-acceptance.json).

## Next steps — prioritized

1. **P0 AXIOM-Q / GTC:** use the exact full-source splice as an instruction-count research baseline. Trace consumer row spaces and joint compute/use/uncompute around the 69 natural projected regions; prove omitted information and every measurement branch. The fixed-lifetime clique pinpoints the first bottleneck. Target globally 889 Q or fewer and lower costed count; independently verify full phase and register restoration.
2. **P0 GTC:** integrate packed scientific GF2 kernels only behind dispatch and a dense reference; test larger real corpora, packing reuse, allocation and measured latency on target CPU/GPU. Compare CSR/BSR/dense at matched density/format, include conversion costs. No GPU or neural acceleration result in R8.
3. **P0 SCIENTIA-X/APEDP:** use multi-anchor hypothesis recovery with fail-closed independent certificates; add multi-cell/missing observations, adversarial and out-of-family tests, repair uniqueness study, matched-budget comparison. Extend constrained discovery to measured datasets and formal Lean kernel verification (Lean unavailable here).
4. **P0 AXIOM-LOOP:** integrate immutable proof reuse and prerequisite-closed evidence logging; adapt scheduling only if prospective held-out performance beats fixed strongest heuristics at equal resource budget. Expand independent calibration cohorts.
5. **P1 APEDP/MAG-GRAV:** use traceable conventional vector/resonator measurements, not merely synthetic evidence. Reject false positives and analyze noise, drift and model mismatch. Test real sparse differential/algebraic workloads and inverse spectra. Preserve energy/momentum balance.
6. **P1/P2 hardware:** the 20 hardware/material/measurement-dependent records need characterized data, approved hardware or validated simulators. Optical, memory device and superconductor claims remain untested. Biomedical tracks are outside the current repos; review-only neural accelerator gets a separate validated workload. See per-row next step in the experiment matrix.
7. **P0 competition:** official complete verifier with pinned versions, matched salts/budget and independent full score acceptance remains outstanding. Do not upload R8 merely because its gate count is smaller. Preserve stage and incumbent submission.

## Reproduction

Use the five sibling repos on PYTHONPATH (`axiom-gtc/src:non-neural-program-search/src:science:mag-grav:axiom-loop` relative to their common parent). In the restored workspace use authorized saved R4 source as `quantum/r2/dqi-optimized.kmb`, historical R7 extraction/synthesis/splicer helpers, and the R7 trace-study output. The 1 GB source/output and the competition verifier are not redistributed. All scripts are original research implementations or extensions of existing repo methods. Python 3.12, NumPy 2.3.5 (bitwise_count), SciPy and threadpoolctl.

1. Reproduce R7 models with `python scripts/research/omega_trace_boundary_probes.py <quantum-root> <models-prefix.tsv>` (generates .models.json) and R7 trace output using `omega_trace_study.py`.
2. Run `python scripts/research/omega_darpa_dataflow_study.py <quantum-root> <models.json> <trace.json> <dataflow.json>`. It reconstructs the R6 arm and creates a same-interface manifest.
3. Independently run historical `r7/splice_exact.py <source.kmb> <dataflow.manifest.json> <candidate.kmb> <receipt.json>`. Check exact source and candidate hashes and nonquantum columns. Do not treat raw instructions as T score.
4. Run `python scripts/research/omega_darpa_rectification_study.py <models.json> <rectification.json>` and `python scripts/research/omega_darpa_science_study.py <models.json> <science.json>`.
5. Build `scripts/native/omega_scratch_lifetimes.cpp` with C++17 -O3; run source and interval TSV path. Parse half-open rows, run GTC `omega_interval_allocation.allocate` then APEDP `omega_interval_certificate.verify_allocation`. A guarded HMR never releases a scratch interval.
6. Run `tests/test_omega_darpa_r8.py`, `tests/test_omega_darpa_native.py`, `tests/test_omega_trace_projection.py` and `tests/test_omega_native_screen.py` with sibling repos available. 18 new and 14 R7 regression tests passed; the earlier full 48-test suite was not rerun. Lean kernel and official verifier unavailable.

Research boundary: no changes to stage, no new competition submission, no physical discovery or patent validity/freedom-to-operate claim.
