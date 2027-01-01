# AXIOM-NEXUS R2 — nonquantum STEM transfer

The adapter consumes four actual pinned repositories and refuses working-tree source drift. Generic synthetic measurements only: dimensionless input and output in length (mm/cm/µm) or mass (g/kg/mg). Eight prespecified univariate laws (affine, quadratic, cubic, inverse, saturation, quadratic ratio, inverse quadratic and linear ratio) each have an exact-centered and noisy observation regime. Hard-bound MAG reference transfers account for an independently varying nuisance instrument bias; the noisier regime hides independently drawn signed perturbations in specimen, reference and input centers. These are bounded synthetic errors, not an experimentally calibrated noise model.

Each law/regime has 32 training, 16 interpolation, 16 extrapolation and 16 replication points. All 16 panels are generated before proposal for that run under frozen seed 202612311027; only training is seen by fitting. SCIENTIA proposals: actual implicit geometry exact/noisy modules, and enhanced bounded denominator-lattice prior using actual scaled Vandermonde/Householder QR. The denominator menu has primitive coefficients [-3,3] through degree two, numerator degree ≤3 and integer coefficient bound 16. The simplest unique *training-admitted* canonical form is selected before frozen panel access. GTC computes exact rational function and exclusion set; independent SymPy cross-multiplication checks the synthetic truth only after proposal; APEDP integer outward-rounded interval arithmetic checks all 256 declared domain cells and all measurement bounds, including poles erased by algebraic cancellation. APEDP evidence tier is EMPIRICAL for admitted synthetic models. Real-world calibration is not established.

Measured results on the 16 frozen cases:

| Method | Exact synthetic law recovered | Admitted after all checks |
|---|---:|---:|
| Uncorrected SCIENTIA implicit baseline | 0/16 | 0/16 |
| Integrated reference-corrected implicit | 10/16 | 10/16 |
| Uncorrected bounded denominator QR baseline | 0/16 | 0/16 |
| Integrated reference-corrected bounded QR | 16/16 | 15/16 |

The noisy cubic is correctly recovered but refused: five replication rows fail strict full predicted-interval containment. No holdout retuning was done. The comparison shows recovery within a deliberately bounded integer-coefficient family, not superiority over arbitrary uncalibrated or unrestricted methods. Eight exact chart certificates independently replayed successfully. Seven refusal controls (missing/contradictory reference, bad unit, negative bound, true and canceled interior pole, shifted holdout) all pass. Baseline is the same proposer without calibration, evaluated against the same target effect. No claim is made of general law recovery under arbitrary noise, physical validation, or unique extrapolation.

Run `OPENBLAS_NUM_THREADS=1 python stem_upgrade.py` with adjacent `repositories/` and NEXUS `integration/`; `run_study(repos)` accepts slug→path. `receipt.json` records actual data fixtures, provenance, train/holdout digests, exact coefficient forms and directed interval bounds, and linked candidate/receipt contracts; one failing receipt remains explicitly rejected. `test_receipt.py` checks the frozen output and contract links.
