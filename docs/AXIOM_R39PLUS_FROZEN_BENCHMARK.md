# R39+ is the frozen complete research benchmark

Adopted by the project owner on 29 December 2026. Hash-bound manifest: `runs/axiom_r39plus/R39PLUS_FROZEN_BENCHMARK.json`. The R39+ full raw circuit SHA-256 is `521dec6766c39784bacb02aec59be4422d690435cc522aafb9a6683ba24f2707`, verified from the rebuilt binary. R39 is retained, not replaced in the official competition submission.

The comparator is 900 allocated qubits, 317,207 static Toffoli-like gates, 163,877,475 instructions, 989,516,528 raw bytes and local official-core score 762,519,716,997.3185, with 4,096 matched distribution shots and zero observed value/phase errors. Official full CLI/reaction depth remained unverified. Low-weight contract coverage is explicitly incomplete: 90/90 tested weight 1–17 cases did not restore, and one weight-zero exclusive phase failure occurred. The shipped reference sample passed all 192 legal cases. No universal correctness claim.

R46 is the independent redesign: 187,362 CCX generic extraction+inverse and 45,045 CCX normalized root stage, subtotal 232,407 CCX. The not-yet-complete native synthesis and normalization stages have an 84,800 gate allowance to **tie** the frozen R39+ static count if the native accounting is comparable. It is not a verified integrated width or a scored decoder.

Any new candidate must retain this comparator and the inherited low-weight stress test, disclose refusals, count all control/cleanup and compare the actual official circuit rather than arithmetic estimates. The R39+ research comparator does not automatically promote a stage branch or competition submission.
