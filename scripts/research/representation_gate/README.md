# AXIOM R8 representation admission

Independent exact finite linear / bilinear / vec producer and checker: see CONTRACT.md. The metadata gate independently validates an externally hash-pinned contract and evidence references; it never substitutes for the domain checker or runs arbitrary manifest commands. Domain verification and negative test results are included in the R8 evidence package. The gate refuses global equivalence, complete decoder and general model promotions: those require separate prelocked application validation.

Run `python test_gate.py` (16 tests). See docs/AXIOM_STEM_REPRESENTATION_R8.md.

Use the combined entry point after all independent domain checkers execute:

`python combined_gate.py R8-representation-manifest.json R8-representation-policy.json R8-application-release.json --policy-sha256 <externally recorded digest> --release-gate ../axiom_release_gate/release_gate.py`

For a future promotion also pass `--application-lock-sha256` for the independently frozen application benchmark. The representation and application records must have the same release identity. A successful scoped representation check alone cannot advance the benchmark. Run `python test_combined.py` (5 policy-combination controls). Neither gate executes supplied untrusted code or independently proves that a declared empirical test was honest; domain replay remains mandatory.
