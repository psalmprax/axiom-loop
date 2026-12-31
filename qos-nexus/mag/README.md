# MAG-GRAV generic metrology campaign adapter

Campaign dea7b8386f11fca637b6f82559c279273157a7432e8396e21fb9b89d354c68c8. Actual source is MAG-GRAV pinned stage 5db5b2cf60a8163d654f2ae66f63d21e70e7e4fc, generic scalable ledger and its independent exact rational replay. No propulsion/levitation model is used. It verifies declared evidence arithmetic and hard-model assumptions, not hardware.

- R3 current QEC proof artifact, checkpoint commitment and provenance reconstruct 10M modeled logical memory joint upper 0.0363794511733% under independent phenomenological X/Z data and readout p=1/1000; ideal gates/reset. R4 adopts this proof unchanged. A 3.37B modeled physical footprint is a separate quantity from 10M actually virtual allocated arithmetic width. R2's 200k native memory shots are historical and do not supply a joint whole-10M statistical certificate (batch-shared randomized tie weights); no hardware or full circuit-level error estimate.
- Exact sparse unit ledger detects percent-as-probability conversion fault via Farkas contradiction; budget and prior tighter-bound arithmetic are independently replayed.
- R4 incumbent arithmetic, source layout and actual independent native offset replay reconcile 100 disjoint offsets, 44,379,900 total gates, 1,146,400 Toffoli-like gates, 640M dirty-bit comparisons.
- R3/R4 full-versus-anchored reopen timing: exact nanosecond medians from two samples each, one-time anchor cost separate; under the observed range envelope, both workloads amortize anchor after three reopens. Exact Farkas proof establishes equality null inconsistent across observed sample envelopes. The floating proposal abstained for large nanosecond values; independent MAG replay accepted exact direct inequality certificate. This is descriptive limited host timing, not future performance confidence.
- Final native candidate captures 5.12B comparisons per arm and exact output digest equality, 330-bit corruption control, identical native scope, six measured kernel/verified-job sample vectors each. Actual cost reduced 44,379,900 ->43,802,950 gates, unchanged 1,146,400 CCX. Source upper-order medians are distinguished from conventional even-sample midpoints. Candidate conventional serial kernel 94.687→93.386 ms, verified job 165.478→167.673 ms; parallel4 kernel 34.553→37.990 ms, verified job 106.285→110.731 ms. Thus only gate-cost Pareto reduction is demonstrated, no verified-job speed superiority. Native scheduler baseline 1→4 job midpoint 181.631→108.271 ms, 1→8 duplicate 173.913→109.901 ms; finite ranges overlap and no universal worker-count claim is made.
- Scope adversaries reject physical-hardware/full-circuit claims, changed units, altered proof certificates, mismatched source/time/count, and bad output digest even after rehashing a copied receipt. No new noise model or tighter physical QEC result claimed. Seven adapter tests and twelve pinned MAG generic scalable-ledger tests pass.

## Invocation

    from adapter import run_study
    receipt = run_study({
      "root": workspace_path,
      "mag": pinned_mag_grav_checkout,
      "native": native_candidate_receipt_path,
      "native_sha": independently_retained_expected_receipt_sha
    })

For a baseline-only campaign run omit native fields. native_validation.py independently verifies the current producer source pins, exact candidate cost admit, timing samples and ledger. All source receipts are pinned; changing campaign requires explicit new admission, not silently replacing hash. Evidence uses no empirical population confidence when insufficient samples, no extrapolated hardware error rate, no dense general quantum state claim.
