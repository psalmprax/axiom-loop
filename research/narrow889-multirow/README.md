# AXIOM narrow decoder — 889Q Multirow and 885Q architecture audit (2026-12-30)

## Decision

Admit the **889Q multirow parity rewrite as an arithmetic implementation improvement**, not as the competitive score benchmark. Keep the 900Q GEO/R39+ benchmark and the original frozen R13 for regression. The 885Q envelope remains conditional; no complete 885Q binary exists in the retrieved archives.

### Full-budget matched native verification

All three frozen/compiled circuits were tested on the same explicit seed 301230114500, fifty 2,048-shot batches (102,400 each), using original official sampler and original Kickmix simulator. The confidence formula is unchanged. This is a local official-core full-shot test, not a hosted submission or full official CLI result.

| Metric | GEO benchmark | R13 | R13 multirow |
|---|---:|---:|---:|
| Qubits | 900 | 889 | 889 |
| Static Toffoli-like | 317,207 | 334,768 | 334,768 |
| Instructions | 161,250,044 | 57,372,776 | 55,505,510 |
| Value errors / 102,400 | 1 | 1 | 1 |
| Exclusive phase errors | 0 | 0 | 0 |
| Mask/ancilla errors | 0 | 0 | 0 |
| Effective statistical error | 0.0009104197583 | 0.0009104197583 | 0.0009104197583 |
| Local full-budget core score (lower better) | 305,730,597,483.9385 | 316,123,985,549.8853 | 316,123,985,549.8853 |
| Reaction depth | 19,604 (streaming) | 39,540 | 39,540 |
| Fresh structured stress failures / 426 | 207 | 0 | 0 |

R13 and multirow match all50 batch results, failure indices and active-T totals. They also match both earlier 4,096-shot panels exactly, zero failures. The 102,400-shot panel reveals complementary defects: R13/R13multi fail a weight29 word at batch34 lane392, 412 incorrect syndrome bits; GEO passes it. GEO fails a separate weight33 word batch44 lane1873, R13 passes it. Stress is deliberately stratified, not the official distribution. Older prescribed-chart failures of R13 remain; the new 426-lane stress result cannot erase them.

Direct unchanged Kickmix reaction_depth returned39,540 twice, once on each889Q binary, and independent streaming recurrence agreed. The full official verify function completed shots but failed at final reaction_depth memory allocation under 6.8GB virtual-memory cap; separate-process depth succeeded. Therefore the core and depth receipts are provided separately, not misrepresented as a full CLI result. GEO depth measured using separately differential-tested streaming implementation.

### Actual native arithmetic optimization

Moving multiple independent parity rows instead of resetting every term reduces local GF4096 multiplication from1044 CX to357 CX with42 CCX unchanged and36 wires. The earlier558-CX proposal was not present in the frozen R13 raw binary. Exact operand-window matcher detected2718 admitted forward invocations, refused48 opcode-only matches; removes1,867,266 CNOTs, **3.2546% of total instructions**, no width or T increase. All other columns preserved; complete arbitrary-dirty-state ANF checks, 399 omitted-gate negatives,32768 signed local native shots, actual full-circuit replay. A second 533-CX candidate is exact but weaker. Two typed candidate lanes ×4096^3 =137,438,953,472 analytically covered tuples; not individual simulations.

Raw candidate SHA256 0323d463dde56f7213a1ef462ea15a02943814d2a8736347a993042d6b3e6606; gzip SHA256 2a7db3942581388946a7d33a355865f2d19172075dab9a25ce2caa02b483d1b5. Raw bytes486,262,847→469,457,453; gzip grows59,794,313→76,495,749, so this is not a compressed-storage saving. Timings were measured under different parallel loads; no fair speedup claim. Full score remains3.3995% worse than GEO. To beat GEO at the earlier matched zero-error rate, 889Q needs about10,993 fewer mean active T gates, or 885Q about8,064; not simply CNOT reduction.

### Partial-shtuka/Frobenius analytical campaign

Six specialist tracks, not 100 billion literal agents. Frobenius chart covariances preserve all single-site syndrome and dual-mask phase identities across 4095 legal support positions ×4095 nonzero amplitudes ×4096 masks ×12 charts = **824,231,116,800 analytically covered typed tuples**. This is not a decoder correctness proof and not an execution count. Independent actual 589,824 basis checks pass; wrong dual transformation fails270,336. 7,272 native chart shots reveal all12 charts share24 value failures and33 union failures on old stress. Fixed nonidentity charts often regress; no global chart promotion. All11 nonidentity charts repair the specific fresh weight29 failure, repeated under3 HMR seeds: 5,628 successes; original chart516 reproducible restoration failures. This is 6,144 repeated lane replays for 12 distinct semantic chart inputs, not diverse cases. Joint internal factor conjugation/selection remains necessary.

### 885Q

Nominal workspace840 data +20 packed flags +25 local scratch =885. Excludes coherent selection, history/degree, early stop, routing, phase and normalization. Actual frozen889Q liveness tracked156,288 intervals, 156,251 proven clean cuts,37 terminal unknown,49 scratch peak; fixed-schedule clean segmentation cannot fit45. Not a global lower bound. Independently reproduced352 archived lazy host words, and both host models solve the new weight29 word exactly (locator and evaluator), 20,480 signed component shots pass. Native coherent whole decoder integration unavailable. Abstract reflected-history 2^34 raw histories, exact DP counts 6,741,529,080 canonical histories requiring33 bits if standalone, not a bound for joint head/tag compression. Native history/control synthesis reveals expensive naive replay; no new width or CCX claims. Preserve conditional 885 path, use packed tags with explicit liveness and signed tests before promotion.

## Reproduction

The official Kaggle kit and user-owned circuit binaries remain private. All code/receipts here are project-derived. Use pinned official kit archive and verify hashes listed in replay scripts. Put official contest files under replay root, raw circuit filenames as indicated, invoke the replay scripts in Python3.13 (numpy2.2.4/scipy1.15.3). Archive contains segregated independent proofs, exact counts, native receipts, negative controls and component-level results. Source references for 885 recovered from pinned commit16921ef8143ea06d8eb783815d7bd08ace2931aa. No stage or hosted competition submission changed.

Additional packed-control negative evidence: native read-only tag/marker controller preserves packed history and dirty borrowed state, with 24 workspace bits including three persistent outputs. The faster tested dirty controller still requires187,616 static T-like gates at prefix34; it is not competitive and retention during local arithmetic is unpriced. The reflected-bounce state updates can mark normal nonzero heads as fallback; repacking them with the sparse codec is invalid. The previously verified 26T pair codec remains preferred.

New two-bit control encoding: signed degree satisfies d≡−1+2k (mod4); at gap1 the target is fixed by prefix parity, and inactive target/gap are irrelevant. At most four semantic control classes occur, so only two retained bits are necessary rather than three. The new native packed controller tested1,047 signed component shots, exact controls/history/phase, using23 workspace bits including two outputs. Prefix34 cost187,665 static T-like gates; too expensive as a general replay algorithm. With these two controls retained, the conditional arithmetic width accounting is840+20+25+2=887, excluding all other unpriced integration overhead. No complete887 or885 binary exists.
