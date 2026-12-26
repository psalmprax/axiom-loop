# Global geometric rematerialization — 26 Dec 2026

Research only. The authorized R4 source `candidate/dqi.kmb` in the user's saved R4 candidate archive is 1,050,490,081 bytes, SHA-256 `a09c7289acd119a4d3832e0ae4a79a65904a2b798942966f1cbf2a56bd21f6b3`. Match the digest before running. APEDP's exact symbolic engine is pinned to commit `b326462c8bc7ff4fd5474d1bc10e1382ae3f3538`; no trusted gate or score was weakened.

## Results

- Exact source analysis found 75,243 positive-length registered-wire idle gaps with a proven zero state and no original use throughout the gap. A whole-interval greedy allocation with an independent structural partition/nonoverlap check assigns 11,817 scratch lifetimes to these gaps, up to 8 simultaneous loans. It is an allocation screen, not an emitted lower-width circuit. The unconstrained optimistic screen still leaves 2,456,829 source steps requiring 60 scratch positions. No global width reduction follows.
- At 14,347 pre-operation start/middle/end probes inside the optimistic 60-scratch bottlenecks, 13,801 had full scratch rank modulo the registered row span in the conservative opaque-symbol GF(2) abstraction. A rank deficit is a valid linear relation; full rank of this abstraction is **not** a physical lower bound or a proof that nonlinear compression is impossible.
- New lazy geometric rematerialization extends the fixed-version parity delay: accumulate a clean scratch wire using only unconditional X/CX targets, defer its materialization until its first non-prefix touch, and express its required value as an exact GF(2) combination of other live wires and a constant. Exact sparse row elimination yields witnesses; direct symmetric difference checks each relation. The original source scan certifies 5,193 proposals from 19,962 attempts. The conflict screen selected 4,051; no selected materialization reads another delayed wire. The serialized compiler verifies the original target-only prefix and all retained bytes, and never modifies costed gates or classical/guard columns.

| Resource | Pinned source | New full candidate |
|---|---:|---:|
| Qubits | 900 | 900 |
| Instructions | 170,659,752 | 170,651,724 |
| Static costed operations | 317,271 | 317,271 |
| Source schedule steps with all 60 scratch intervals live (half-open endpoint sweep) | 26,590,132 | 26,523,453 |
| Scratch interval count | 72,323 | 72,083 |

The candidate removes 15,455 original X/CX operations and emits 7,427 rematerializing X/CX operations, saving **8,028** instructions against this source. In three independent seeded bit-parallel replays (192 arbitrary registered basis / measurement histories), complete final quantum and classical state, signed phase, executed cost per lane and HMR counts match byte-for-byte. The candidate's SHA-256 is `fb6e9bff31b2089bf03c34737204084dfec21ef80fb3fb0ba94a44b6059b09f6`. This is a structural and bounded differential result, not a fully certified quantum channel or official score result. The R8 candidate remains better in raw instruction count; this experiment is not applied on top of it. Conservatively excluding all 283 recorded R7/R8 tensor windows leaves 2,781 selected prefixes with a potential 4,304 raw-instruction savings, but no composition has been compiled or verified. Do not add these savings to previous totals.

## Reproduction

Use the sibling APEDP checkout above and this repository. Compile `scripts/native/omega_global_idle.cpp`, `omega_global_rank.cpp`, `omega_lazy_geometry.cpp` with `g++ -O3 -std=c++17 -I ../science/apedp_dyn`, and `omega_global_replay.cpp` with the same compiler flags. Run `python scripts/research/omega_global_geometry_splice.py <source.kmb> <new-candidate.kmb> <receipt.json> --idle-checker <compiled-idle-binary> --geometry-checker <compiled-geometry-binary> --workdir <fresh-dir>`. The compiler regenerates source proof data rather than accepting a supplied proof list. Run the independent replay binary against source and candidate with seeds 41017, 91241 and 145721 and compare the resulting binary states. Scan the emitted candidate separately. `python -m unittest discover -s tests -p test_omega_global_geometry.py` runs four small positive/negative controls, including changed-and-restored parity controls and signed replay. The native scanners are research tools for the pinned KMB source; they are not hardened parsers for arbitrary untrusted circuit files.

Full numerical receipt: [omega-global-geometry-20261226.json](evidence/omega-global-geometry-20261226.json). No official verifier, no Lean kernel proof, no 889Q claim or competition submission. Keep R8/incumbent and the stage defaults unchanged. Next: apply geometry to genuine nonlinear values at first full-rank bottleneck, use an exact compact representation or recomputation policy, and then compose only after independent global verification.
