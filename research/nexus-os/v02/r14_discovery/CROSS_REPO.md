# R14 source-pinned cross-repository mathematical discovery audit

This is an executable host adapter/evaluation, not a second guest discovery engine.
The native Rust solver is a separate implementation. The actual host companion
libraries were imported, their module paths and all selected file hashes checked
against read-only Git blobs at the exact pinned commits:

- AXIOM-LOOP / AXIOM-GEO: restored R13 local head `6a1866347279fd16bd19bb6a59dbd8bdd820ef77`, all selected source blobs byte-identical to earlier audited local R10 `7d80a0102f66b03aa117bf5ccbe48aeb76eb4e3b`
- SCIENTIA-X: local audit `9812a6f0ec44c12a8a3bb8caa28e866651c7d531`; reachable remote stage merge `0a3909c751e5fd33c41ee7ae04170717ceb2e2d2` (default)
- AXIOM-GTC: local audit `2ff3ddd8f207e0f9d2dff1ebcc891cbc3cee3bdf`; reachable remote stage merge `bc163d2537d4444f2d0ea505785688c6a4c54df6` (default)

Run from a trusted source tree with Python and NumPy:

```sh
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python crossrepo_math.py \
  --loop /path/to/axiom-loop --loop-commit <exact-40-hex-loop-head> --scientia /path/to/non-neural-program-search \
  --gtc /path/to/axiom-gtc --native /path/to/libmath_discovery.so \
  --out /fresh/output-directory
```

All three explicit commit overrides must equal actual lowercase 40-hex Git HEAD; all selected files must also match hardcoded source-byte pins and the Git blobs at that head. This permits replay from an exact alternate source revision with unchanged verified companion modules, but refuses drift. For the preexisting local audit checkouts use `--gtc-commit 2ff3ddd8f207e0f9d2dff1ebcc891cbc3cee3bdf --scientia-commit 9812a6f0ec44c12a8a3bb8caa28e866651c7d531`. The two default remote stage merges have been retrieved from GitHub by exact commit and all six decoded source files compared directly byte-for-byte; see `remote-source-pins.json`. Omit `--native` to execute just the three host companions. Native test inputs
and expected full receipts are also retained in `run-native-remotepins/native-panel.json`.
Native library SHA-256 in the matched receipt:
`076592e291dbc516dc86aeff11a57d58fa4cb9126cb8769406c2abcd967a5663`.

## Actual checks

- 30 integer-valued polynomial trajectories spanning Newton degrees 0-5.
  SCIENTIA-X `polynomial_trajectory.infer/state_at` fit only the first 9 of
  12 observations. Exact polynomial normal-form verification admits the
  Newton/ordinary-power identity for all 30 models and refuses every changed
  constant term. Independently withheld predictions matched.
- 20 order-1/-2 rational homogeneous recurrence sequences. AXIOM-GEO
  `geometry.invariants.nullspace/rank` reconstruct the unique primitive
  relation from training sample rows; actual SCIENTIA-X
  `linear_discovery.discover` independently reconstructs its coefficient
  image modulo the declared prime 1000003. Finite-field agreement alone
  cannot establish rational coefficients; exact rational rank and replay
  are separate checks. Two actual fractional-coefficient models included.
- 12 affine lines, 12 transformed parabolas (primitive bivariate conics).
  Actual `implicit_geometry.discover` and independently implemented
  `implicit_geometry_verify.verify` see 12 fit points followed by three
  disjoint 4-point holdout blocks. Exact AXIOM-GEO nullspace reconstructs
  the same primitive equation. Intervention violating one held-out point
  causes all 24 cases to abstain. Forged certificate generators refused.
- Actual GTC `discover_rank2_skeleton/verify_rank2_skeleton` and
  `prepare_rank2_skeleton` evaluate exact fitted design matrices: 1328
  reconstruction cells, 1416 independent Python-integer dot-product
  comparisons, 42 forged pivot certificates refused. All 12 tested conic
  feature design matrices of rank five refused (rank-two scope boundary).
- 458 companion held-out scalar/point comparisons, 784 AXIOM-GEO exact
  vanishing rows. These counts overlap the preceding cases, not additional
  discoveries.
- Native R14 C ABI `nx_math_discover` agrees field-for-field on all 74
  positive and 74 deliberately corrupted held-out data cases: 148 receipts,
  1776 fields. These are additional independent fixtures, not a claim that
  all 148 are new equations.
- Existing AXIOM-LOOP `scientific_portfolio.run` on 8 exact discovery jobs
  (4 positives and 4 intervention controls): first run 8 fresh calls,
  second run 8 replay calls and 8 verified cache reuse promotions (proposal
  work 1 -> 0; independent verification still executes), third no-op 0
  calls and exact checkpoint bytes preserved. Raw altered seal, resealed
  stale request binding, and changed child certificate refused. This is
  trusted-local integrity tracking, not adversarial cryptographic
  attestation or measured wall-time acceleration.

No companion code was changed. The actual existing host path
`discovery.implicit_polynomial` already invoked a vendored exact copy of
the source-pinned SCIENTIA-X modules; the new guest native service is a
bounded implementation and does not execute Python or these host repo
packages inside the OS. Findings are sample-supported hypotheses in
specified finite model classes. The 30 symbolic polynomial representation
identities are exact algebraic equivalence within the supported grammar,
not proof of physical universality or novelty. No unrestricted
mathematical discovery claim, no quantum hardware or advantage claim.

The compact checked result is `crossrepo-summary.json`. All raw final proof/holdout evidence is in `run-native-remotepins/`; earlier host and native attempts are retained separately. Copy `crossrepo_math.py` into repository tools without workspace path dependencies; the CLI always takes its three trust-root checkouts and fresh artifact output explicitly.
