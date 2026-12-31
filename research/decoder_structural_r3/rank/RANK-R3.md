# R3 controlled-bilinear rank compression on actual native decoders

This work does not repeat isolated rank42 multiplication searches. It finds *cross-call* nonlinear redundancy in the actual KMB instruction stream by representing coherent controlled linear maps as exact binary tensors. Every admitted rewrite is verified in the physical wire chart on arbitrary dirty states. The 900Q low-memory benchmark remains unchanged by this track.

## Exact scan and rank synthesis

On a region consisting only of unguarded X/CX/SWAP and CCX (with classical guards retained), maintain the affine prefix frame `A` and its inverse. Each CCX is represented by two control linear/affine forms `a,b` in the input frame and output direction `v=A^{-1}e_target`. A commuting nonlinear region is admitted only if every control annihilates every output direction, so the nonlinear controls remain stable while updates are moved. Separate guarded terms are never combined across unequal guards. Nonlinear or classical/measurement/diagonal barriers flush strict regions. A looser variant allows unrelated nonlinear operations and permits phase gates only if the selected update direction annihilates every phase operand, retaining phase safety. This yields conservative candidate screens, not general rank optimality.

For terms sharing selector `a`, their joint map is `a(x) M x`, where `M = XOR_i b_i ⊗ v_i`. Independent elimination on both factors produces a matrix-rank decomposition. The actual Cost58 and Cost52 streams each contain two groups of 24 CCX sharing a selector, with rank12. Their source/target banks are independent and dirty. The source stream performs `A ^= s*x; x=L*x; B ^= s*L*x`. To replace 24 CCX with 12, conjugate the first 12 controlled copies by the reversible target shear `B ^= L*A`: execute shear, controlled copy into A, undo shear, and then the original source linear map. The two shears cancel the dirty initial A exactly. Zero-initialized scratch is not assumed. The CNOT-cost search evaluates 2,400 schedules per shear; an alternative exact bipartite edge-coloring of the commuting cross-bank CNOT edges minimizes layer count but adds six instructions to the full decoder compared with the CX-minimum selected variant.

First source windows on both Cost58 and Cost52 are `[14075408,14075500)`, `[37709575,37709659)`. Each is 37 physical dirty qubits (12 source, 24 target and selector). Exact forward/inverse Boolean ANF over all 2^37 input states, full omitted-gate tests and signed native forward/inverse replay verify these replacements. The source and replacement intervals contain only X/CX/SWAP/CCX (here no X). The complete KMB splice changes only those exact columns, preserves all register bytes, and fully byte-verifies output.

## Cross-control matrix pencil

For distinct selectors a and b, find a rank-one shared matrix S such that `rank(M1+S)=rank(M1)-1` and `rank(M2+S)=rank(M2)-1`. Then `a M1 + b M2 = a(M1+S) + b(M2+S) + (a+b)S`, saving at least one CCX. In compressed independent rank decompositions, S must use an output direction and second-input form from the pairwise span intersections; in the corresponding coefficient bases the pairings must both equal one. This can be found exactly by testing basis vectors and pairwise sums: if each of two linear maps is nonzero on the intersection but no basis vector satisfies both nonzero conditions, the sum of one witness for each does. The same argument applies to the second vector choice. `cross_control_scan.cpp` counts actual group-pair intersections and verifies both rank drops before proposing a witness.

On Cost58 the new shared rank-one witness spans the earlier literal CCX `[49,0,24,840]` at 44,679,458 and later 24-term selector-copy block 44,683,588–44,683,611, separated by 4,129 actual retained operations. Its source/target coefficients in the later physical chart are p=`0xcb`, v=`0xc24c53` with `p·v=1`. The earlier selector becomes the parity of physical qubits `{24,25,27,30,31,42,47}`. Let P be a matched 24-row basis change with selected row p and `Pv=e_k`; construction uses row XORs only. Apply P to both source and target banks, copy through the shared selector `q878 + parity` at the selected coordinate, use q878 for the other 23, and undo P. This reduces 25 selected CCX to24 without changing the other operations. The exact proof is independent full Boolean ANF of the entire 4,154-instruction physical interval (73 arbitrary dirty qubits), its inverse, and all newly emitted group gate omission controls. Another 32,768 independent native signed forward/inverse original+candidate replays have zero observed errors. The shifted Cost52 interval is separately detected (44,679,692–44,683,846); that additional one-gate splice was not yet separately compiled on Cost52.

## Complete measured results

| Actual source | Candidate | Width | Static T-like | Active T reduction per 4096 matched shots | Streaming reaction depth |
|---|---|---:|---:|---:|---:|
| Cost58 66927a3a… | common rank (0f50fc4d…) | 889 | 334710→334686 | 98,304 | 39,595 unchanged |
| Cost52 69125120… | common rank (e32ce93c…) | 889 | 334716→334692 | 98,304 | 39,539 unchanged |
| Cost58 66927a3a… | common+cross rank (df69f098…) | 889 | 334710→334685 | 102,400 | 39,595 unchanged |

Every row uses fresh official-sampler and original simulator core, matched seeds, identical value/mask/ancilla/phase digests; zero observed errors in both source and candidate. These are native-core results, not competition CLI submissions or proofs of the decoder against all legal samples. Local native exact signed replay totals: 65,536 original+candidate executions across the first two windows, and 32,768 across the cross window; all values and phases match their independent literal oracle. The Cost58 combined artifact has +293 instructions, +318 CX, same width. It is not a breakthrough against the complete 900Q competition cost benchmark.

The 900Q low-memory source was fully scanned by strict, loose, diagonal-safe and cross-control variants. No eligible CCX rank decrease was found. Other nonlinear/circuit families remain possible. No global optimum claim is made.

## Shifted integration

`patch_cross_only.py` accepts a source KMB and fresh cross-control scan output, re-derives the exact physical chart and verifies arbitrary dirty-state equivalence; it does not blindly substitute offsets from another stream. This was applied to the already combined `narrow-phase/combined-final.kmb` (db008a11…) at shifted interval `[65032949,65037103)` and to the stronger partition replacement `r3/narrow-architecture/replacement_mode.kmb` (c697b35e…) at `[59227876,59232030)`. The latter candidate SHA256 05e6c6d14ceca3061e3f43f8103fc36b0fdd0bbe608a602ebf4c776e4d700be3, 889Q static334685/64,208,244 instructions. Source-bound matched native and depth receipts are separately generated. Each shifted proof rechecks physical operands, exact full ANF, inverse and byte readback; no old proof is reused for changed source coordinates.

## Reproduction

Assume the original artifact layout under `r3/assets/` and local `r3/rank/`. C++17 and NumPy are required; pinned Kikmix native library requires Python 3.13 (the default Python may not export its ABI symbols).

```sh
for f in common_rank_scan common_rank_loose common_rank_diagonal cross_control_scan cross_control_loose; do g++ -O3 -std=c++17 "$f.cpp" -o "$f"; done
./common_rank_scan ../assets/cost58.kmb common-cost58.txt 256 >common-cost58.log
./cross_control_scan ../assets/cost58.kmb cross-cost58.txt 256 >cross-cost58.log
python synth_common.py cost58 cost58-common-rank.kmb cx
python cross_synth.py cost58 cost58-common-rank-cross.kmb
/usr/bin/python3.13 native_windows.py
/usr/bin/python3.13 native_cross.py
/usr/bin/python3.13 full_common_replay.py cost58 4096 cross
./cross_control_scan ../narrow-architecture/replacement_mode.kmb cross-replacement-mode.txt 256 >cross-replacement-mode.log
python patch_cross_only.py ../narrow-architecture/replacement_mode.kmb cross-replacement-mode.txt replacement-mode-cross.kmb replacement-mode-cross-receipt.json
/usr/bin/python3.13 replay_patch.py ../narrow-architecture/replacement_mode.kmb replacement-mode-cross.kmb replacement-mode-cross-receipt.json replacement-mode-cross-replay-4096.json 4096
```

Source and candidate SHA256 values are bound in each receipt. Final `rank_r3_study.py` aggregates actual screens, local proof receipts and native-core results for coordinator. Only immutable source artifacts and explicit generated evidence are used.
