# R46 cross-repository decision record

The seven arXiv-derived research tracks have been implemented as opt-in AXIOM-GTC experiments. Exact evidence is pinned to [GTC commit 743f1fdacc8de81c1659f026137059bf71b196e2](https://github.com/psalmprax/axiom-gtc/commit/743f1fdacc8de81c1659f026137059bf71b196e2) in existing [research PR #7](https://github.com/psalmprax/axiom-gtc/pull/7). See the [combined report](https://github.com/psalmprax/axiom-gtc/blob/743f1fdacc8de81c1659f026137059bf71b196e2/docs/AXIOM_R46_SEVEN_DIRECTION_RESEARCH.md). 61 focused regression tests passed, one skipped, ten subtests passed with the repository's pinned external quantum-error-correction requirements.

## Coordinator admission decisions

1. Rank-84 projected multiplication: opt-in admission for research. The complete generic extraction+inverse is 187,362 CCX at 889 allocated qubits, 1,035 fewer than R45; 64 matched and 32 fresh independent cases passed signed replay. Classical-control cost rises. Root-phase stage adds 45,045 CCX; 232,407 subtotal does not include synthesis, evaluator normalization or zero-pivot native support. R39 317,271 static reference remains preferred for the complete official problem.
2. Single-shot correction: no new default. R40 has worsened finite confinement and unresolved observed-only recovery; the cited theorem is not a finite-code threshold result. Retain redundant checks unless objectively justified.
3. Symplectic fault matrices: independent verification route, 24 matched circuits and 736 deterministic sampled-fault shots; no general logical-channel or hardware claim. Coherent error control demonstrates Pauli-only models can underestimate infidelity.
4. Structured code-compiled simulator: new opt-in representation; exact 1013-logical/1024-site fixed-plus, diagonal/permutation family, eight queries about 471x faster than independent direct DP on coordinator replay, not arbitrary 1013-qubit circuits. Existing cached phase-polynomial evaluator wins its applicable overlap.
5. Five-cycle geometry: retain exact conditional geometry bounds and bounded planner as research; do not promote as universal runtime winner because optimized multi_dot is faster.
6. Prime-qudit code: exact conditional same-axis weight-two failure 25/[42(q-1)] in the tested many-hypercube finite family; 360,000 modeled trajectories, negative matched normalized-entropy control. No hardware threshold or blanket dimension advantage.
7. Quantum learning: 32 trained and 8 fixed-weight arms independently replayed. Causal effect varies by seed/horizon; symbolic training-label table solves the covered task 6144/6144. Preserve matched classical and symbolic controls and reject universal superiority.

## Next unified acceptance gate

Use the R46 opt-in arithmetic only on the generic R45 core. Before promoting a complete decoder: lower reversible polynomial synthesis and characteristic-two derivative normalization, handle lower-weight/zero-pivot inputs, certify actual control/measurement reaction depth and integrated width, and pass the official full verifier with the frozen R39 comparison. Other tracks remain research until equal resource/correctness comparisons and independent fresh holdouts justify promotion. No default, binary competition submission, or stage branch is changed by this record.
