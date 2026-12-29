# R37 — exact complete-decoder commuting-involution experiment

**Status: accepted as a bounded source-level optimization candidate, not an accepted narrower decoder.** The 889-qubit target is still outstanding. No official submission or leaderboard change; no remote branch changed by this experiment. This is not a quantum-hardware result.

## Source and results

The complete user-supplied experimental R4 KMB was recovered and independently SHA-256 identified as `622fe6c6681884c867029f79848a19ddd369c9a8a29a3146b73d03a3f437038c` (1,045,529,596 bytes). Repository stage was `0a2452de8df24d87ad5be483d48e4a36bfd9d468`, open review PR #7 was `25ad91cb1a0d2f13ed51a72ece1df27e2dc26163` (ranker work, no newer complete decoder). The experiment was preregistered in commit `8227b92`, then extended from one pass to a bounded eight-pass sequence over proven-deletion outputs. Later passes are explicitly follow-up search, not a claim of a preregistered convergence optimum.

| Actual emitted full circuit metric | R4 source | R37 eight-pass candidate |
|---|---:|---:|
| KMB instructions | 170,108,587 | 169,814,265 |
| Unconditional CX | 46,662,280 | 46,368,252 |
| Unconditional X | 126,037 | 125,857 |
| Unconditional SWAP | 1,688,311 | 1,688,197 |
| Static three-operand/Toffoli-like instructions | 317,271 | 317,271 |
| Qubits | 900 | 900 |
| Registered quantum wires | 840 | 840 |
| Exact scanned scratch peak | 60 | 60 |
| Closed/terminal scratch intervals | 33,959 | 33,872 |
| Registered idle windows | 69,352 | 69,130 |
| Scoped streaming reaction depth | 19,628 | 19,628 |

Removed **294,322 actual instructions** (0.1730% of the entire mixed instruction stream): 294,028 unconditional CX (0.6301% of their original count), 180 X, 114 SWAP. No costed three-operand or reported reaction-depth gain. No conditional instructions, measurements, or interface entries were removed. Final KMB SHA-256: `70be9a990ea9fb886132df460b72ab9a4803a5fd35a7ef3b50b6066fef5673ae`.

## Independent exact replay

C++ proposes pairs under conservative read/write/measurement hazards. An independent algorithm does not rely on that hazard screen: it scans original intersecting gates and exhaustively applies both operator orderings to every Boolean basis vector on their local union, preserving relative phase signs. For disjoint supports commutation follows by tensor-product structure. Candidates are identical involutions placed outside all classical guard scopes. Thus a pair can commute across retained conditional quantum operations only when it commutes with the unconditional operator as well; disjoint HMR channels commute, overlapping HMR is rejected. Pair endpoints cannot overlap; each pair is checked against every original intermediate gate, so removing other certified pairs cannot break the commutation proof. The full composition is channel-equivalent under this supported KMB gate semantics, not an approximation or sample-based assertion.

Eight sequential passes produced 147,161 pairs, 5,109,017 independently checked intersecting events. The output emitter re-reads every retained byte in every column, independently checks opcode/arity counts and preserves register, classical, and condition columns byte-for-byte. The archived proof contains every pair endpoint, operator, operands, source digest, candidate digest, and independent verification receipt. Source and resulting KMB are intentionally kept outside the repository and official submission; the user's authorized input is needed to reproduce.

Five local unittest groups passed, including 40 independently generated complete signed-permutation fixtures (all 32 basis states, 1,280 comparisons), phase-sensitive counterexamples, measurement and conditional endpoints, and malformed, duplicate or wrong-operand proofs. The independent small simulator is distinct from the verifier. Full official simulator/competition CLI was **not rerun**; prior R4 samples are not R37 samples. Existing independent streaming reaction-depth evaluator accepted the full emitted KMB.

## Width obstruction

A fresh native exact scan of the final 169.8M-instruction KMB gives fixed 840 wires and peak scratch demand 60. The trace's half-open interval sweep, which uses a separate coordinate convention from the native scanning counter, gives 26,383,578 peak-occupancy coordinates, 39,545,635 above 49 scratch and wire integral 2,836,211,915 (R4 ledger: 26,409,763, 39,700,873 and 2,849,832,778 respectively). Source-coordinate counts are not runtime estimates.

Recomputed primal/dual fixed-ledger witness and independently checked integer feasibility and matching lower bound:

| Target width | Scratch cap | Minimum changes to existing lifetimes | Same result with all idle slots optimistically available |
|---|---:|---:|---:|
| 900 | 60 | 0 | 0 |
| 899 | 59 | 115 | 115 |
| 894 | 54 | 761 | 761 |
| 889 | 49 | 1,418 | 1,418 |

For 889, this particular minimum cut includes 1,228 HMR-closed and 190 exact-zero-closed intervals across all 60 scratch wires, from instruction 112,455,387 to 169,105,766. Eleven of the long 27.68M-coordinate HMR lifetimes are in that witness, but cutting them alone does not solve global pressure. This is a fixed-schedule deletion/architecture-redesign lower bound, **not** quantum-circuit minimal-width impossibility; the 889 target needs globally redesigned values/schedules, not just routing, adjacent cancellations or optimistic borrowed idle intervals. This experiment supplies a cheaper 900-wide semantically preserved source for the next architectural search, not proof that that search will succeed.

## Reproduce

From repository root, with the exact source available (approximately 1 GB) and 3 GB spare disk:

```bash
python scripts/research/axiom_r37_replay.py /authorized/source.kmb /new/candidate.kmb
python -m unittest discover -s tests -p test_axiom_r37_commuting.py -v
gzip -dc docs/evidence/axiom-r37-decoder/final-lifetimes.tsv.gz > /tmp/ledger.tsv
gzip -dc docs/evidence/axiom-r37-decoder/final-idle.tsv.gz > /tmp/idle.tsv
PYTHONPATH=. python scripts/research/axiom_r37_pressure.py /tmp/ledger.tsv /tmp/idle.tsv /tmp/pressure.json
```

The complete physical lifetime scan is provided by the existing independent `omega_global_idle.cpp` scanner with its pinned APEDP header `omega_exact_arity.cpp`. Historical R4 source and candidate scans, code and scoped limits are documented separately. The complete proof and fresh receipt reside under `docs/evidence/axiom-r37-decoder/`.

Full reproducibility replay from the original SHA-pinned source and only the archived compressed certificates regenerated all eight exact intermediate digests and the final candidate byte-for-byte (independent verifier executed again on every pass; see `full-proof-replay.txt`).
