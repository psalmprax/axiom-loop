# R39+ — verified complete-decoder linear challenger

The frozen 900-qubit R39 input is unchanged, with uncompressed SHA-256 `85580d99b0d71753e4a07f346e532c00eee9e886ff7943755fc2df0b12872af7`. The native gate stream has 168,219,242 instructions. This independent research track changes only contiguous opcode-33 CNOT windows. No register names, qubit coordinates, nonlinear gates, HMR measurements, classical instructions, guard controls or their order are changed. It is not a reduction in static Toffoli-like gates or qubit count.

## Method

We screen all maximal adjacent runs of ordinary CNOT instructions (opcode 33, not explicitly controlled opcode 161), selecting those of at least 10,000 instructions. An enclosing `PUSH_CONDITION` region is allowed only because no instruction within such a CNOT-only run changes the classical condition or nesting depth. If active, the block is a permutation-linear operator; inactive, both routes are identity. The independent replayer reads every source op in the replacement interval and explicitly checks that it is opcode 33 and depth does not change.

The candidate synthesizer constructs the GF(2) matrix and searches ordinary Gaussian row elimination plus panel duplicate cancellation (PMH-style block sizes 1, 3–10), including transposition and reversed wire ordering. It emits only strictly shorter CNOT lists, whose full linear maps must agree exactly with the old map. The replayer uses all 900 input basis generators (not sampled assignments) and does not rely on the candidate's reduced wire ordering. As CNOTs have no phase factors, matching reversible GF(2) linear expressions establishes equality of the basis permutation, hence equality as linear operators on arbitrary complex superpositions. There are no assumptions about cleanliness, initialization or value of the wires.

A second screen takes the full experimental delta and compares the X/Z/classical/guard dependency-depth vectors of the modified prefix with baseline at each edit boundary using the existing streaming max-plus evaluator. A candidate is admitted if the modified state is componentwise no larger than baseline after the replacement. All unchanged recurrences are monotone, so propagating this condition guarantees no final-depth increase for this original circuit and metric. This is a conservative filter and may reject changes that would improve final depth; it is not an exhaustive optimum. The exact equivalence checker replays the filtered delta again independently, and the splicer checks every emitted column byte against the unchanged source segments plus replacement coordinates. The older project depth evaluator was independently derived and differentially tested against Kickmix on fixtures; this run is NOT the official full submission CLI or quantum state simulation.

## Measured results on actual complete KMB

| Metric | Frozen R39 | All verified savings (experimental) | Pareto-filtered |
|---|---:|---:|---:|
| Qubits | 900 | 900 | 900 |
| Classical bits | 106,028 | 106,028 | 106,028 |
| Instructions | 168,219,242 | 163,034,067 | 163,901,981 |
| Unconditional CNOT (opcode33) | 46,368,427 | 41,183,252 | 42,051,166 |
| CCX (opcode49) | 310,798 | 310,798 | 310,798 |
| CCZ (opcode48) | 6,473 | 6,473 | 6,473 |
| Total T-like | 317,271 | 317,271 | 317,271 |
| Scoped streaming reaction depth | 19,628 | 19,638 | **19,628** |
| Rewritten windows | — | 140 | 90 |
| File bytes, uncompressed | 1,028,524,791 | 981,858,216 | 989,669,442 |

All 166 long runs were considered. The full 140 replacements remove 5,185,175 CNOTs, but increase modeled reaction depth by 10. The Pareto candidate removes 4,317,261 instructions (2.57% total, 9.31% unconditional CX), with unchanged reaction depth, static T-like count and width. Its SHA-256 is `9f4d18b035bd3498426ed78e531721ab472903a57ee9c78b0b575ad70a79848b`. The complete emitted experimental comparison has SHA-256 `a6e53f2f51b8436c66cf31d0ec3d77ad1d3924015692aff67b92e98d0dc3ecea`. See `evidence/r39plus-linear-verified.json` and the verified source-coordinate window tables. Binary deltas are regenerable rather than committing huge gate dumps.

A particularly large admitted rewrite turns a 245,724-CNOT block into 48,486 CNOTs (80.27% fewer). This is a local linear-operation improvement, not a result on native magic-state gates. Classical basis transformation equivalence is exact, but gate ordering may modify hardware fault exposure. Depth and static counts do not prove physical fault-tolerant performance.

## Reproduction

Compile once:

```sh
g++ -O3 -std=c++17 scripts/native/axiom_r39plus_linear.cpp -o /tmp/lcx
g++ -O3 -std=c++17 scripts/native/axiom_ir_r4_reaction_depth.cpp -o /tmp/reaction
```

Using the authorized exact original file (verify its SHA-256 above):

```sh
/tmp/lcx propose R39.kmb full.lcx 10000
/tmp/lcx verify R39.kmb full.lcx full.tsv
/tmp/lcx depth-filter R39.kmb full.lcx pareto.lcx
/tmp/lcx verify R39.kmb pareto.lcx pareto.tsv
python scripts/research/axiom_r39plus_linear_splice.py /tmp/lcx R39.kmb candidate.kmb pareto.lcx --receipt receipt.json
/tmp/reaction candidate.kmb
python tests/test_axiom_r39plus_linear.py
```

LCX binary: magic `LCX1` then little-endian uint64 window count; each record is three little-endian uint64 fields (zero-based original inclusive start, exclusive end, count of replacement CNOTs), followed by little-endian uint32 control/target pairs. Records are sorted and nonoverlapping. The verifier emits TSV `start end original_two_operand_ordinal replacement_count`. The parent integration must merge by original coordinates, not candidate offsets, and must rerun the full reaction-depth scan after other independent rewrites. The safe filter only certifies this isolated modification, not arbitrary composition of multiple independent changes.

Tests passed: hand-built guarded KMB fixture checks exact 3→2 CNOT identity; deliberately incorrect map, non-CNOT boundary, explicit conditional gate, aliased operands and non-decreasing cost are rejected. An independent Python basis evaluator checks every basis state of each chosen replacement in 80 seeded random six-wire runs, including inverse circuits; depth-filter output also re-verifies. The source's full-window checksum, candidate checksum and byte-level readback are recorded in the evidence.

## Admission

Keep the full 140-window comparison experimental for its depth regression. The 90-window variant is a measured no-regression challenger in this metric, not a new official submitted benchmark. Confirm any cross-track integrated frame/lifetime modifications separately, and run independent whole-circuit/official verification before replacing the incumbent.
