# AXIOM-IR R4: measurement-aware redesign evidence

## Exact source and scope

The archived R11 input was located and matched SHA-256 `89c87e70e977f90065561ca4fa2fd68ba0e454b5c1bb81bc04c38a62c9da7177`. The R3 cancellation reproduced the exact published candidate `b0d6efe9c019cb80ab3f8efd3cade0ae501accecb15d67bd71b49908f8004637`, including its deletion proof, before these experiments. R3 has 840 registered wires, 60 scratch wires, 33,959 lifetimes and 170,108,587 instructions. The private binaries are excluded from Git.

## Exact redesign envelopes, not a narrower circuit

R3's greedy minimum-cardinality witness disturbs 1,418 whole intervals, of which 1,228 close with HMR (X measurement/reset) and 190 close at proved zero. Reweighting the same fixed-ledger interval selection problem gives much better alternatives.

| Objective (49 scratch slots) | Total disturbed | HMR | Proved ZERO |
|---|---:|---:|---:|
| R3 minimum-cardinality witness | 1,418 | 1,228 | 190 |
| R4 minimum count, then minimum HMR | **1,418** | **579** | **839** |
| R4 minimum HMR, then minimum count | 1,458 | **543** | 915 |

The first R4 witness disturbs 52.85% fewer HMR-ending intervals than the R3 witness while retaining the same minimum total. The second meets the HMR-only lower bound of 543 (even if all non-HMR intervals are erased freely), at 40 additional whole-interval changes. Neither erases a physical gate or proves feasible circuit rewriting.

`axiom_loop/ir/weighted_pressure.py` models each retained interval as a unit shortcut between ordered endpoint coordinates, with 49 flow units on a timeline. Interval weight is positive; a shortcut has negative cost. The selected shortcuts overlap at most 49 at any instant. Successive shortest augmentations use exact Python integer costs/potentials; a separate verifier checks residual costs in **both directions** for every interval and timeline arc, and independently checks primal capacity. A feasible flow with no negative reduced-cost residual arc is optimal. The 33,960 primary multiplier exceeds the entire secondary count of intervals. The receipts bind the exact R3 ledger SHA, both optimal selections and their residual potentials for 66,911 coordinates. The HMR-only witness independently uses the prior cardinality verifier. See [weighted-pressure.json](evidence/axiom-ir-r4/weighted-pressure.json).

## Actual structural repetitions

Of the R3 witness's 451 intervals in duration classes occurring at least 40 times, 442 fall into **nine repeated full-window structural families** (eight ×50 and one ×42), with nine singleton variations. Each full interval is 22,170–23,048 instructions. The full-trace partition exactly equals the narrower target-touch partition. Both bind source event order, opcodes, quantum operand roles, classical-bit aliases and guard events; the full-trace digest traverses *every* event, including operations not touching the target. Registered and scratch first-occurrence renaming domains are kept separate. The nine repeated families each contain 241–436 target touches including CX, CCX, SWAP, guarded phase and HMR.

See [repeated-motifs.json](evidence/axiom-ir-r4/repeated-motifs.json). Whole-window structural isomorphism suggests reusable schedule families, not proof that their input states, external guard stacks or replacement costs are interchangeable. A semantic proof still needs the boundary conditions at each occurrence.

## Actual full decoder: advance legal measurement/reset operations

The native proposer scans the exact R3 KMB and advances a scratch-closing, unconditional HMR on wire `q` writing bit `b` to a depth-zero boundary after the most recent use of `q` or `b`. The independent Python verifier checks the original opcode and operands and every intervening unary/binary/ternary quantum column and bit/guard column. Both boundaries must have guard depth zero; complete intervening guard scopes may not read or write `b` or touch `q`. Each original lifetime must actually be shortened. The emitter applies stable source-coordinate insertions/deletions and reads back every column; header/register and all sections except opcode (1), unary quantum (7) and classical-bit (8) columns are byte-identical. An independent native replay additionally verifies the resulting event permutation.

For computational basis value `v` and HMR outcome `m`, the X measurement/reset branch map has coefficient `(-1)^(mv)/sqrt(2)` and resets the wire to zero. A moved HMR commutes with the intervening disjoint operations, including complete independent guarded scopes. Group outcomes by original measurement-event identity, not draw order. For any reversed event pair in the final stable insertion ordering, the originally later event is a moved HMR and the earlier event lies in its checked source interval. Thus the local commutations compose into the full event permutation. This preserves the signed branch maps modulo outcome-event ordering, but a common seed can assign different random draws to different physical measurements. No measurement gate was deleted or replaced by an unsupported opcode.

| Quantity | Exact R3 | R4 earlier HMR |
|---|---:|---:|
| Full instructions | 170,108,587 | 170,108,587 |
| Width | 900 | **900** |
| Peak scratch | 60 | 60 |
| Native peak steps (excludes guard push/pop) | 26,024,983 | 25,987,937 |
| All-source-coordinate positions at peak | 26,446,811 | 26,409,763 |
| All-source-coordinate positions above 49 | 39,737,240 | 39,700,873 |
| Scratch wire-coordinate integral | 2,853,853,095 | 2,849,832,778 |
| Exact minimum disturbed intervals at cap 49 | 1,418 | 1,418 |

14,326 HMRs move earlier by an aggregate 4,121,948 source positions. Fresh native scan of emitted SHA-256 `622fe6c6681884c867029f79848a19ddd369c9a8a29a3146b73d03a3f437038c` confirms 33,959 intervals, the same closure counts, and 0.14087% lower wire-coordinate integral. The earliest peak is unchanged at 112,457,060; neither weighted redesign envelope changes. The independently streamed reaction depth stays 19,628 under the measured model. A fresh matched simulator-core diagnostic of 8,192 shots per arm reported zero value/phase errors in both, upper confidence bound 0.010771986806025 and mean Toffoli-like 315,388.9186→315,394.1827. The small mean increase is consistent with changed draw assignment; no optimality, official CLI, score or narrowed decoder claim. Retain the incumbent competition submission.

## Reproduction

Run from LOOP root with the same pinned companions as R3 and the private original binary/ledger recovered from the user's evidence. Use fresh output filenames; scripts refuse unrecognized R3 source/ledger identities or existing emitted outputs.

```bash
export PYTHONPATH="$PWD"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
r=scripts/research
python "$r/axiom_ir_r4_pressure.py" "$ledger" "$r3_pressure" "$out/weighted-pressure.json"
python "$r/axiom_ir_r4_motifs.py" "$r3_candidate" "$ledger" "$r3_pressure" "$out/repeated-motifs.json"
g++ -O3 -std=c++17 scripts/native/axiom_ir_r4_hmr_advance.cpp -o "$out/propose"
"$out/propose" "$r3_candidate" > "$out/raw-moves.tsv"
python "$r/axiom_ir_r4_hmr.py" "$r3_candidate" "$ledger" "$out/raw-moves.tsv" "$out/moves.tsv" "$out/hmr-receipt.json" --candidate "$out/advanced.kmb"
g++ -O3 -std=c++17 -I ../science/apedp_dyn scripts/native/omega_global_idle.cpp -o "$out/idle"
"$out/idle" "$out/advanced.kmb" "$out/advanced.tsv" "$out/noops.tsv" "$out/idle.tsv"
python -m pytest -q tests/test_axiom_ir_weighted_pressure.py tests/test_axiom_ir_r4_hmr.py
```

Focused tests include 240 freshly generated interval selection instances against exhaustive subsets, residual-potential and certificate tampering, actual synthetic KMB column emission, exhaustive signed branch-column equality in 1,024 basis/classical/outcome assignments, rejected quantum/bit/guard hazards, stable ordering at duplicate sparse-column insertion coordinates, and detection of a changed middle event invisible to the target-touch fingerprint. The real width-49 target remains open; next work should exploit the nine repeated whole-region families with independent boundary-state and phase proofs, especially the 543 unavoidable HMR-ending lifetime changes.
