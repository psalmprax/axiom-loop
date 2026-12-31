# AXIOM-QOS R2: historical reduction transfer

R1 remains immutable. R2 is an experimental, exact, workload-specific virtual-computation upgrade, not a physical quantum computer or proof of arbitrary 10M-qubit simulation. Six mutually exclusive research tracks plus cross-track independent checks were executed. The historical ledger inventories 164 named revision documents and pins 42 reviewed documents, classifying 18 reduction families. See [transfer ledger](root/transfer-ledger.json) for applied, analogical, partial, inapplicable and out-of-scope methods. This is not a claim that every historic patch was directly executed.

## Matched benchmarks
| Workload / metric | R1 or previous | R2 |
|---|---:|---:|
| 100K arithmetic primary total gates (V2→V3) | 482,736 | 412,066 |
| 100K primary CCX | 10,786 | 10,786 |
| 100K heldout total gates | 543,704 | 475,532 |
| 100K heldout CCX | 12,142 | 12,142 |
| 10M arithmetic 50 primary + 50 heldout independent offset tiles, gates | 51,322,000 | 44,379,900 |
| 10M arithmetic CCX | 1,146,400 | 1,146,400 |
| 100K pure phase-state preparation gates | 199,999 | 166,666 |
| 10M phase-state preparation gates | 20,149,999 | 20,099,999 |
| 100K GHZ CX depth | 99,999 | 17 |
| 10M GHZ CX depth | 9,999,999 | 24 |
| 10M connected phase-state MPS maximum bond | 4 | 2 |
| 10M logical uninterned tensor coefficient bytes | 6,826,665,856 | 2,559,999,744 |
| 10M native matched tensor total stage seconds | 1.5587604 | 1.1248409 |
| 100K modeled memory X/Z union error upper bound | 0.024461979% | 0.012803198% |
| 10M modeled memory data+syndrome qubits | 4.49 billion | 3.37 billion |
| 10M modeled memory X/Z union error upper bound | 0.03182% | 0.036541502% |
| 100K compiled V2 OS stored payload bytes | 30,300,794 | 10,101,651 |
| 10M fixed nine observable transfer products | 29,999,997 | 558 |

Arithmetic gates are measured on specific Boolean reversible functions, not a universal qubit-count-to-gate-count metric. The CCX lower bounds hold inside the fixed-function measurement-free X/CX/SWAP/CCX model, not generic Clifford+T with measurement. The 10M arithmetic workload genuinely replays physical offsets, but does not imply 10M-qubit entanglement. Phase charts preserve specific initial-state preparation, not arbitrary-input unitary equivalence. The new phase chart has exactly depth 3/5 on the two workloads with all-to-all logical connectivity; prior valid depth upper bounds are 6/8. GHZ depth counts CX layers only. The connected MPS bond 2 is optimal for its specific state, and all 10M sampled bytes match; actual peak RSS was unchanged (interned execution). Compact observable products replace analytical iterations, not physical gates or fresh native sampling.

## Additional historical kernels, directly transferred and replayed
* Rank-42 GF(4096) multiplying-accumulate, actual historical moving parity frame versus schoolbook: 100K 399,888→116,634 CCX and 1,616,228→1,108,037 total gates; 10M 39,999,888→11,666,634 CCX and 161,666,228→110,833,037 total gates. All dirty target output bit checks pass, 64 signed bitplanes per tile across every offset. This is a separate field workload, not the matched primary arithmetic benchmark.
* Measurement-based uncompute on clean cubic workspace: 100K 60,000→40,000 CCX; 10M 6,000,000→4,000,000 CCX, replacing temporary inverse with H-basis measurement/reset and conditional CZ phase payment. Exact Kraus/channel verification and native signed-lane checks; deliberately omitted phase repayment detected. This requires supported mid-circuit measurement and clean ancilla; not a universal backend feature.
* Exact phase gauge quotient: fixed nine Pauli observables in the frozen 10M chain, 29,999,997→200,000 transfer blocks and compound contraction 0.384792→0.00448786 sec; independent dense/analytic checks. Run-length product route reduces further to 558 products, without claiming native gate replay speedup.

## Reliability and limitations
The 100K literal stabilizer and 10M exact-support GHZ tests use 8,192 shots per basis with zero observed failures: simultaneous 95% upper bound 0.0450201% for the two specified ideal-state tests. The 10M literal tableau arm has only 64 shots per basis. Neither is hardware fault-tolerance evidence. The QEC estimates apply only to independent phenomenological X/Z data/readout noise p=0.001 with ideal gates/reset, including randomized tie-breaking in the probability space. No arbitrary gate noise, leakage, correlated faults, physical hardware benchmark, or universally efficient simulator is established. The 10M modeled memory footprint is billions of qubits, not a physically realized device. The narrower 887Q/889Q/R39+ competition decoder is a different fixed workload; no new leaderboard score.

## Source and reproducibility
* [Compiler](compiler/README.md), [phase](phase/README.md), [stabilizer](stabilizer/README.md), [tensor](tensor/README.md), [QEC](qec/README.md), [runtime](oslayer/README.md), [historical transfer](root/transfer-ledger.json).
* Base R1 is the sibling qos100k package in the same repository or combined archive. Use Python 3.12 and the pinned R1 dependencies (QOS-requirements.txt in the repository; qos100k/requirements.txt in the archive), with g++/OpenSSL for native test executors. Each tracked README includes exact commands. R2 persistent CLI: `python qos-r2/oslayer/cli_r2.py --help`. Large generated binaries and proof fixtures may be regenerated; full optimized V3 artifacts and proofs are included in the release archive, not embedded in source commits.
* No stage promotion until independent review. The previous R1 remains the immutable reference.
