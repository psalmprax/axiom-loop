# QEC R3 checkpointed model selection

The checkpoint is scoped, not a generic quantum hardware promise. It accepts only the 100,000 or 10,000,000 logical-memory widths, independent X/Z data and readout fault probabilities 1/1000 each, ideal gates/reset, separate-memory X/Z union metric, target 1/2000 (=0.05%), d rounds, randomized cardinality-first matching with secondary range64, and pinned proof runtime. Any unsupported noise/target/hardware scenario is rejected. Independent model behavior is not a full circuit-level or real-device guarantee.

Seed admission requires matching SHA-256 for eight immutable R2 code/receipt/test artifacts. It checks both basis exact upper consistency, original declared joint admissions, actual local adverse controls and the 200,000 fresh R2 d13 memory replay; then reconstructs all 24 already-tested distance/tilt results. A fresh candidate is fingerprinted by contract, source pins, distance, tilt. A checkpoint stores both rejected and admitted attempts; each persisted result is linked to immutable artifact digest and exact proof fingerprints. Best selection is strictly lexicographic: minimum modeled physical footprint, then minimum conservative failure upper. A new stronger compatible proof at the same width can supersede an old result; a failure cannot overwrite the incumbent.

Atomic filesystem replacement with fsync and process lock protects the journal. Existing state must match its canonical digest, trusted source baseline and fresh proof artifacts; stored incumbent is independently re-derived. Previously committed trials are skipped regardless of whether they failed. An orphan proof after crash before journal commit is independently recomputed before adoption, since the uncommitted artifact has no validated journal link. The optional audit mode reruns exact proofs if provenance is uncertain. This is integrity and deterministic-replay validation, not a signature protected against an attacker able to rewrite all local files and their commitments.

## Actual execution
100k: initialize from 24 frozen attempts, skip already-tested d11:t28, compute fresh d11:t30, then stop. Resume skips both frozen d11:t28 and committed d11:t30, executes only fresh d9:t30, rejects it and preserves d11. 10M: fresh d13:t30 improves the incumbent; subsequent resume executes zero new proofs and skips both d13:t28 and d13:t30. No duplicated memory-shot runs; R2 actual d13 empirical evidence is reused unchanged, R3 candidate proof is recomputed for the new tilt (same native decoder), not fresh shot evidence. R2 d11 was graph-proof admitted with local decoder controls; no matched full-distance R2 randomized shot claim.

| Width | Frozen R2 incumbent | Fresh R3 admitted | Modeled physical footprint unchanged |
|---:|---:|---:|---:|
|100,000 |d11 0.01280319768%|d11 0.01275550597%|24,100,000|
|10,000,000 |d13 0.03654150128%|d13 0.03637945117%|3,370,000,000|

Modest improvements are tighter numerical certificates under identical noise/decoder assumptions, not a new code or physical error-rate reduction.

Six tests pass: actual frozen proof revalidation; real stop/resume and improved candidate; source mutation refusal; noise/target/width mismatch refusal; checkpoint and resealed false incumbent refusal; fresh proof artifact mutation refusal. An optional full fresh exact proof audit passed in tests. No arbitrary hardware, gate, correlated-noise or OS-wide guarantee.

## Reproduce
On an environment with pinned Stim 1.16.0, PyMatching 2.4.0, numpy 2.3.5, scipy:
```sh
python checkpoint.py --checkpoint demo.json --evidence-dir frozen-r2 --width 100000 --candidate 11:28 --candidate 11:30 --candidate 9:30 --max-new 1
python checkpoint.py --checkpoint demo.json --evidence-dir frozen-r2 --width 100000 --candidate 11:28 --candidate 11:30 --candidate 9:30 --max-new 1
python checkpoint.py --checkpoint demo.json --evidence-dir frozen-r2 --width 100000 --audit-fresh
```

The test source locates the original sibling qos-r2 checkout in the parent integrated workspace. R2 evidence archive is included in this bundle as frozen-r2 for independent reproductions.
