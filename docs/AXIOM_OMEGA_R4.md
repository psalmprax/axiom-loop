# AXIOM-OMEGA R4 — dynamic nonlinear chart compression and whole DQI integration
Date: 25 December 2026. **Experimental candidate, not an improved Kaggle submission.** Extends the existing R1–R3 research branches targeting stage.

## Implemented and measured
1. Dynamic multi-coordinate charts. An omitted logical variable is an exact sparse Boolean polynomial in materialized coordinates. A unit Boolean derivative enables in-place pivot exchange; the independent APEDP checker proves each rechart and source-gate transition. Guarded operations may not silently change the chart.
2. Multiple dependent qubits represented concurrently. Across 74 real DQI entry frames, 351 chart attempts gave 259 independently certified cost-neutral local variants, 214 with pivots, 54 extending beyond the prior R3 window. Smallest local width 892 (8 omitted coordinates). These are variants, not 259 disjoint windows; no strict net Toffoli savings after paying exit reconstruction.
3. Joint boundary synthesis. Polar rank factorization and reversible output-basis changes reconstruct quadratic polynomials with no extra control scratch. Across the 74 previous R3 windows, explicit exit CCX counts decreased from 2,119 to 169 (92.02%); 19 now break even relative to their original source, none strictly beats it. Aggregates include potentially overlapping windows and are not whole-circuit costs.
4. Transport across adjacent regions; forward/uncompute carry. Chart checkpoints do not force decode. Virtual HMR uses independently generated X-measurement outcomes, exact conditional phase and reset, with a required external reservoir contract; tests cover both direct and pivoted HMR. On real source screen, no admitted cost-neutral virtual HMR variant actually used the reservoir; none was included in the complete candidate. The separate unconditional affine-normalized shear compiler proved synthetic 10-to-1 costed gate reduction, but across 8,059 real source blocks (250,259 CCX) accepted no strict savings. Target-only HMR absorption and conservative dead-direction screen on 15,379 terminal blocks / 230,802 CCX found zero candidates. No failed hypothesis is promoted.
5. SCIENTIA-X exact interval scheduling selects a projected 2,686 residual 900-width source steps at zero additional cost (65 nonoverlapping intervals) from the chart panel. This is diagnostic; no global physical width claim. Exact budget DP checked against brute force. MAG-GRAV not changed: no physical-model claim is needed.

## Complete DQI file
Pinned source: a09c7289acd119a4d3832e0ae4a79a65904a2b798942966f1cbf2a56bd21f6b3.
Candidate: d5cb5f64f0bdffd14e34f5957ac15605b3229320500095aec15d241c65fc1f88.

- Complete KMB assembled from 64 nonoverlapping chart patches, local minimum 892 Q, 57 pivots. 317 initial affine equations independently proved by conservative replay of original gate stream from register initialization (no rank cap hits); 16,384 arbitrary legal-entry bit-sliced paired instances preserve quantum values, signed phase, classical state and executed Toffoli; 92 source / 92 replacement costed gates. All serialized sections independently hashed, all registers preserved, operand bounds checked.
- Whole file still **900 qubits**, 170,661,968 operations vs 170,659,752 source (2,216 more). Explicit full-width entry/exit wrappers are charged, not free. Recipe independently regenerated the same complete binary digest. No redistribution of the 1 GB benchmark source or file on GitHub; pinned source + compact recipe suffice to rebuild.
- Direct official CLI attempt exited 137 (killed). The checkpoint runner uses official unmodified batch callbacks, task generation, simulator, confidence bound and score formula but stops before the unscored memory-heavy reaction-depth diagnostic. Thus receipts are **local official-score components**, not a successful unmodified CLI run or leaderboard score.
- Candidate salt omega-r4-a: 4,096 shots, 0 value / 0 phase errors, mean Toffoli 315,403.5305175781, raw task score 762,541,097,070.2734. Paired incumbent on the same RNG seed and budget: exactly identical score, errors and mean Toffoli.
- Candidate salt omega-r4-b: 4,096 shots, 0 value / 0 phase errors, mean Toffoli 315,397.8342285156, raw task score 762,527,325,333.1472. Different salt yields different samples; do not infer a score improvement.
- Default 102,400-shot full verification was NOT completed. The automatic promotion gate rejects 900 Q, reduced shot budget and no strict paired score improvement. The combined Kaggle score 33.94667 remains unchallenged by this candidate.

## Proofs and tests
13 R4 tests passed (11 LOOP and 2 SCIENTIA-X), plus 23 R2/R3 regression tests rerun. R4 tests exercise random reversible charts, explicit malformed and phase-mutant rejection, random virtual HMR, joint quadratic decoding, affine source span and chart boundary accounting; exact interval DP compared to exhaustive options. 104 prior real rewrite theorem statements retained; five new universal Boolean identities independently truth-table checked. A pinned Lean toolchain project and hosted workflow invoke actual Lean kernel checking, but no local Lean executable; no kernel pass claimed until workflow execution succeeds.

Evidence: [receipt](evidence/omega-r4-receipt.json), [complete binary recipe](evidence/omega-r4-whole-recipe.json).

## Reproduction
Use checked-out research branches from axiom-loop, axiom-gtc, non-neural-program-search, science; set PYTHONPATH to axiom-loop:axiom-gtc/src:non-neural-program-search/src:science (add MAG if rerunning R2 integrated tests). Restore the authorized pinned source at quantum-lower-qubit/r2/dqi-optimized.kmb and prior r25/compile_checkpoints.py, r25/verify_checkpoints.py, r2/dqi_audit.py reader/simulator helpers. KMB writer uses roughly 1 GB additional disk or tmpfs.

    g++ -O3 -std=c++17 scripts/native/omega_entry_audit.cpp -o /tmp/omega_entry_audit
    python scripts/omega_chart_splice.py quantum-lower-qubit/r2/dqi-optimized.kmb /tmp/omega-r4-dqi.kmb docs/evidence/omega-r4-whole-recipe.json /tmp/omega-r4-reproduce.json --entry-audit /tmp/omega_entry_audit --reference-tools quantum-lower-qubit

For raw score components, use Python 3.13, the pinned official Kickmix and verifier paths on PYTHONPATH, and the checkpoint runner. Default shot budget is 102,400; reproduce the reduced-budget receipt with --num-shots 4096 --batch-size 2048 --salt omega-r4-a (repeat with b).

    python3.13 scripts/omega_official_dqi_score.py /tmp/omega-r4-dqi.kmb /tmp/omega-r4-a-checkpoint.json /tmp/omega-r4-a-score.json --num-shots 4096 --batch-size 2048 --salt omega-r4-a

The research screens are under scripts/research and scripts/native; they use prior R3 frame fixtures and pinned source, not sampled inferred constraints. The whole recipe does not require the prior R3 search outputs. On science, run python proofs/check_omega_lean.py and then cd proofs && lean OmegaR4Identities.lean after installing the pinned Lean toolchain.

## Remaining acceptance
Global physical allocation must cover all 900-width boundaries without full-width reconstruction. Dynamic multi-chart carry and measurement reservoir synthesis are implemented locally, but no complete below-900 candidate has been constructed; no measured full DQI score reduction. Extend mathematical quotient to nonunit nonlinear pivots and multiple charts across previously unhandled measurement/guard cuts. Seek a genuine whole-circuit cost reduction before spending full official budget or submitting. Preserve incumbent.

## Future continuation
The [R4 closeout and R5+ research charter](AXIOM_OMEGA_CONTINUATION.md) is the authoritative handoff: pinned repository commits, exact residual peak ranges, reproduced score receipts, archived reference readers, and measurable acceptance criteria for all 13 proposed research workstreams. It does not promote R4 or imply a new measured result.
