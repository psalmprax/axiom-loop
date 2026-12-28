# AXIOM-IR R4 — Integrated measurement-aware validation (28 December 2026)

## Recovered full circuit and original simulator
The user's preserved input recovered the exact R11 source `89c87e70e977f90065561ca4fa2fd68ba0e454b5c1bb81bc04c38a62c9da7177`. The R3 cancellation pass reproduced candidate `b0d6efe9c019cb80ab3f8efd3cade0ae501accecb15d67bd71b49908f8004637` and proof TSV byte-for-byte. The fresh native actual-circuit scan reproduced both the 33,959 source intervals and the 69,352 idle windows byte-for-byte. The recovered official Kickmix and verifier SHA-256 values match R3. All three archived affected 2,048-shot batches were executed again on the exact candidate and reproduced complete aggregate results, not merely receipt arithmetic. See `docs/evidence/axiom-ir-r4/r3-actual-replays.json`.

## Global weighted pressure and rewritten full candidate
The cardinality certificate still requires at least 1,418 changed whole lifetimes at cap49 in the fixed-ledger relaxation. A weighted min-cost flow and independently replayable integer residual-potential proof select 579 HMR closures +839 ZERO closures at that minimum (instead of 1,228 HMR +190 ZERO). HMR-first objective achieves 543 HMR +915 ZERO =1,458 cuts, a 40-cut tradeoff. These are relaxed selection certificates, not emitted circuit improvements. The R3 same-duration clusters are real: 442 complete instruction regions fall in nine identical renaming-normalized structural classes (eight×50, one×42); boundaries and signed semantic equivalence must still be proved before using a common rewrite.

Actual early-HMR commutation was implemented on the full candidate. 14,326 unconditional HMRs move earlier past operations disjoint from both their quantum wire and destination classical/guard bit, with both insertion and source outside guards. Independent C++ direct source/candidate event replay passed all 170,108,587 operations, no additional gate or width. The moved outcome identity is preserved semantically, not the order of pseudorandom measurement draws. The exact emitted candidate has SHA-256 `622fe6c6681884c867029f79848a19ddd369c9a8a29a3146b73d03a3f437038c` and source header/register and all immutable columns match byte-for-byte. Independent actual-native scan gives:

| Metric | R3 | R4 experiment |
|---|---:|---:|
| Total qubits | 900 | 900 |
| Operations | 170,108,587 | 170,108,587 |
| Static Toffoli-like gates | 317,271 | 317,271 |
| Source positions at scratch60 (actual complete ledger) | 26,446,811 | 26,409,763 |
| Source positions over scratch49 | 39,737,240 | 39,700,873 |
| Scratch wire-position integral | 2,853,853,095 | 2,849,832,778 |
| Independently evaluated reaction depth | 19,628 | 19,628 |

Fresh official-simulator-core experiment: matched source/candidate seeds, 8,192 shots per arm, full problem m4095 n70 degree12 r2016. Zero value/restoration errors and zero phase errors in both, upper error bound 0.010771986806024515 under log2 delta −128. Mean Toffoli-like cost 315,388.9186 vs315,394.1827 (+0.001669%, finite measurement draw ordering effects). No cost/width/leaderboard improvement. Do not promote the experiment over the R3 or existing competition submission.

## Reaction depth
The official full `reaction_depth()` still raises `std::bad_alloc` even with 8,200,000 KiB virtual memory limit (actual peak RSS5,225,356 KiB). Independent streaming KMB evaluator uses per-wire/per-bit recurrence and bounded columns. Differential against exact official library: 1,210 control/random circuits and 5 real slices totaling4,100,006 ops match; 13 malformed inputs reject. Full R3 and R11 independently evaluated depth19,628 in ~2.4s and <12 MiB RSS, R4 advanced also19,628. This is independently derived and official-differential matched, not a completed official full-size invocation. See [reaction-depth details](AXIOM_IR_R4_REACTION_DEPTH.md).

## Verifier hardening
APEDP stage `3725660f156f1c06d4d29628fa3c2a86e19ab4c1` now requires exact phase-only interface and consumer-proof flag; enforces cost-bearing FF v1 opcode envelope and every supported actual count. Historical XOR declarations without CZ accepted only for actual zero CZ. All 21 frozen FF payloads passed, 55 APEDP targeted and documentation checks passed, no change to sealed spec/trustee manifest. Existing trustee warning and hosted job infrastructure failures remain gates.

## Reproduction
Inputs must match the pinned candidate and simulator digests; raw binaries are private research artifacts, not included or published in this repository. Evidence under `docs/evidence/axiom-ir-r4/`. Use `scripts/research/axiom_ir_r4_hmr.py` with certified plan and original source; native independent replay `scripts/native/axiom_ir_r4_hmr_independent_replay.cpp SOURCE CANDIDATE PLAN`; `scripts/research/axiom_ir_r4_paired_fresh_core.py OFFICIAL SOURCE CANDIDATE RECEIPT` runs the fresh paired diagnostic. All methods preserve earlier benchmarking and stage-only integration. Raw full candidate and hash-bound manifest preserved separately. The 889-qubit objective remains outstanding; no new competitive score or physical fault tolerance established.

## Largest unresolved gap: exact negative result
GTC stage `72381315124da26d44ac92f0a504d61ca212220f` certifies an actual shared 24,688,494-instruction untouched interval for twelve scratch values. Freeing all twelve would hypothetically remove 62.1292% of over49 positions but leave another 15,048,802 and peak60 outside. First post-gap gates are guarded CZs, with subsequent CX/SWAP/CCX uses, so early terminal HMR is not permitted. Exact Boolean replay of 1,024 varying arbitrary registered basis inputs under a fixed HMR transcript yielded rank increments +12 at both gap cuts (877→889;843→855); a separate Python integer rank verifier replays 1,800 wire-value rows. The 42-original-product plus affine-residual reconstruction screen also found 0/84 historical operands, 0/42 products, 0/12 residuals recoverable affinely at either cut. This rules out the tested affine family on the arbitrary-basis branch model, not nonlinear redesign or a specialized restricted input ensemble. See the GTC `docs/AXIOM_IR_R4_GAP.md` with source and compressed witness.

## Final controlled integration run
The current research runner completed successfully with the exact updated immutable companion pins in `scripts/research-project-pins.txt`: LOOP 253/253, AXIOM-GTC 30/30 (plus six subtests), SCIENTIA-X 27/27, APEDP 38/38 and MAG-GRAV 27/27 = 375/375. Additional APEDP documentation/spec integrity 17/17 passed (existing trustee manifest mismatch warning remains). Hosted push workflows for APEDP and GTC failed before recorded job steps; cause remains unconfirmed. No production or competition submission change.
