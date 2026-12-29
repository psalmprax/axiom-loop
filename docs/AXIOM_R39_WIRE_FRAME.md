# R39 — global reversible wire-frame architecture and exact width target map

**Accepted as a bounded source-level optimization candidate.** R38 is the frozen
benchmark; the 889-qubit goal remains outstanding. The complete actual
900-qubit decoder was transformed and independently replayed, not simulated
on a toy replacement. The incumbent official competition submission remains
unchanged.

## 1. Global and conditional wire frames

A SWAP is not itself a computation of new information: it permutes physical
locations. Maintain a bijection from logical to physical coordinates. For
each unconditional SWAP, exchange the two logical mappings and omit the
physical gate. Every subsequent quantum operand, including measured/reset
wires, is translated through the bijection. Restore the complete original
wire order at the final boundary, including the unregistered scratch wires.
Classical operand, guard, metadata and register blocks stay byte-identical.
This gives an exact channel identity on arbitrary coherent inputs, by
induction on the source events.

A second version applies the same construction within a classical guard
scope. All operations within that scope occur only on branches satisfying the
scope predicate; nested scopes refine the predicate. A sparse journal records
the physical entry coordinate of each displaced logical wire. Before the
original scope pop, a sequence of SWAPs under that same guard restores the
entry frame. Outside the scope the mapping is identical to its entry state.
This composes for nesting, including HMR: translated measurement operates
on the same logical state and retains its exact classical destination.
No measurement branch is guessed or removed.

An independent verifier tracks physical-to-logical ownership instead of using
the emitter's mapping. It checks every retained event's actual opcode, arity,
guard scope, quantum operands, classical and condition operands; every source
SWAP omission; every scope-exit restoration and its exact entry permutation;
and the terminal identity permutation. It also checks immutable header and
register/metadata/classical bytes. The entire emitted candidate passed.
Three independent signed-basis/measurement test groups passed, including
8,192 randomized branch comparisons and 1,024 explicit nested-guard branch
comparisons; tampered operand and terminal-frame controls rejected.

## 2. Actual complete decoder metrics

| Measure | Frozen R38 | Global frame | Scoped frame (preferred) |
|---|---:|---:|---:|
| Instructions | 169,813,730 | 168,220,648 | **168,219,242** |
| SWAP opcodes | 1,688,197 | 95,115 | **93,709** |
| Static Toffoli-like gates | 317,271 | 317,271 | 317,271 |
| HMR opcodes | 90,213 | 90,213 | 90,213 |
| Scoped streaming reaction depth | 19,628 | 19,628 | 19,628 |
| Actual fresh native scratch peak | 60 | 60 | 60 |
| Total qubits | 900 | 900 | 900 |

The global frame absorbs 1,593,972 SWAPs and restores 890 terminal SWAPs.
The scoped frame absorbs **all 1,688,197** original SWAPs, emits 92,819 guarded
restoration SWAPs and 890 terminal SWAPs, removing a net **1,594,488 actual
instructions** (0.939% of the entire mixed instruction stream, 94.45% of
source SWAPs). Full independent inverse-frame replay visits 168,125,533
retained source instructions, 1,688,197 omissions, 92,819 scope restorations,
and 890 terminal restorations. No costed-gate, HMR or reaction-depth regression.
Raw file bytes 1,028,524,791. The compressed file is 101,305,292 bytes, larger
than R38's 87,631,597-byte gzip due to changed operand patterns; compressed
storage did not improve. The official simulator and full competition CLI
were not rerun. No claim of physical quantum speedup.

Output raw SHA-256:
`85580d99b0d71753e4a07f346e532c00eee9e886ff7943755fc2df0b12872af7`.
External gzip SHA:
`6499f4eb358aea826664b6e16616d67d71451af3553967b16b609354d8d8bf35`.
Decompress-and-hash independently reproduced the raw SHA. The input and
large binaries are not included in Git.

## 3. Exact representation-dependent redesign envelope

The same native exact zero/lifetime scanner used for frozen R38 was compiled
with the same APEDP header (stage 20cad21bf21b33b70b17861d251e781607e90955,
header SHA 54db1099d657ef9be0f461d9c3d89921cd64105c1a3dac15edd3b6284b6de7cc).
The scoped candidate has 3,918 physical scratch lifetimes versus 33,508:
411 exact-zero, 3,495 HMR, 12 terminal; 90,272 registered-idle windows.
The change reflects physical coordinate representation, **not elimination
of 29,590 independent logical values**.

| Width target | Scratch cap | R38 fixed-ledger minimum disturbed | R39 dedicated | R39 optimistic borrowing |
|---|---:|---:|---:|---:|
| 899 | 59 | 115 | 3 | 3 |
| 894 | 54 | 761 | 33 | 32 |
| 889 | 49 | 1,418 | 63 | 62 |

Each number has an independently checked exact interval-capacity matching
certificate. Minimum whole-lifetime changes at cap49 **shrink by 95.56%**
(1,418 to 63) in the dedicated frame. This is a more compact target map,
not a feasible 889-wide circuit. Physical peak occupancy worsens:
coordinate positions at 60 scratch increase 26,383,578 to 40,500,680;
above49 increase 39,545,635 to 55,099,395, and wire-coordinate integral
2,836,194,516 to 3,300,427,940. Raw peak remains 60. Do not equate fewer
physical lifetime cuts with less actual peak residency.

The six optimistic cap49 witness cuts each have all 60 scratch occupied
and zero registered clean-idle windows certified. A complete sweep finds
4,763 distinct critical segments comprising 2,264,910 source coordinates
where even optimistic zero-certified registered borrowing still requires
60 scratch. Thus pure permutation and zero-slot packing cannot certify
899 in this representation. This is a **zero-certified clean packing
obstruction**, not an information-theoretic impossibility.

All 63/62 target IDs, exact source coordinates, closure types, actual touch
counts, write counts and longest untouched gaps are preserved in
`critical-cut-certificates.json.gz`. The 63 dedicated targets comprise
53 HMR, six ZERO and four terminal lifetimes, with 552,296 actual quantum
touches. The 62 optimistic targets comprise 52 HMR, six ZERO, four terminal.
The cap59 minimum-count witness is three long HMR lifetimes, with 78,501
actual touches. Optimizing touch count at fixed minimum cardinality finds
IDs 308, 2781 and 3772, 78,325 touches and 29,800 writes.

**Prioritize a different exact witness:** optimizing source-touch exposure
first (rather than lifetime count) finds **nine** HMR lifetimes with only
**4,797 touches and 1,024 writes**: IDs 308, 658, 960, 1035, 2529, 2556, 2580,
3755, 3771. This covers all 4,763 critical segments at cap59 with a 93.88%
lower touch-exposure proxy than the best three-lifetime witness. Integer
shortest-path primal and dual certificates independently verify all 16,560
eligible coverage edges for both weight orders. 120 randomized exhaustive
subset controls pass; multiunit deficits are explicitly refused. This is a
new exact prioritization, not proof that those nine lifetimes can be deleted.

### Concrete negative controls on narrower width

* Re-run the R38 stable-single-predicate recognizer on the framed circuit:
  1,914 proposals, **none** active at any of the six optimistic cap49
  witness cuts. No simple R38 predicate substitution resolves those cuts.
* Exact-safe HMR advancement proposer identifies 901 opportunities; a
  deliberately optimistic diagnostic ignoring all classical destination-bit
  hazards (as if SSA renaming were free) finds 1,092. Optimistic source
  coordinate profiles still have all 4,763 critical segments, with
  2,230,924 and 2,230,772 critical coordinates respectively. Neither is
  emitted as a narrower decoder, and the SSA proposals are not verified
  legal rewrites.
* Lowest-touch target 2556 (physical q868) is a copy followed by a 5,286
  instruction untouched gap and then guarded fanout. A 5,570-event
  conservative affine-invariant transport starts with 19 certified zero
  equations. After 42 instructions its exact relation is
  q868 = q4 XOR q21 XOR q517 XOR q777, surviving reset of its original
  source wire q756. HMR of q517 at source position 153067991 destroys
  that certified relation under conservative projection. At the critical
  cut 153069036 the abstraction certifies no q868 relation; no rewrite is
  admitted. Two independent affine-control test groups pass. Failure of
  this abstraction does not prove that more powerful nonlinear
  reconstruction is impossible.

## 4. Replay

From LOOP root, obtain the authorized raw R38 source:
```bash
export PYTHONPATH="$PWD:$PWD/scripts/research"
g++ -O3 -std=c++17 scripts/native/axiom_r39_wire_frame.cpp -o /tmp/frame
g++ -O3 -std=c++17 scripts/native/axiom_r39_wire_frame_verify.cpp -o /tmp/verify
/tmp/frame /authorized/r38.kmb /tmp/r39.kmb /tmp/fresh-columns scoped
/tmp/verify /authorized/r38.kmb /tmp/r39.kmb scoped
sha256sum /tmp/r39.kmb
g++ -O3 -std=c++17 scripts/native/axiom_ir_r4_reaction_depth.cpp -o /tmp/depth
/tmp/depth /tmp/r39.kmb
```
For the global-only variant omit the final `scoped` argument from both native
commands. Recompute the native width and pressure as in R38. Use compressed
scoped ledger/idle/touch/target files from the evidence directory (decompress
to ordinary TSV), then run `axiom_r39_critical_cover.py` with its named paths
and the exact source's predicate/HMR/SSA proposal files. The full actual
touch census is reproducible with `axiom_r39_lifetime_targets.cpp`.
`axiom_r39_hmr_relaxed.cpp` is a diagnostic only, never an emitter.
`axiom_r39_affine_pilot.py` replays the exact SHA-pinned short window.

All primary receipt JSON, ledgers, certificates, and test evidence are in
`docs/evidence/axiom-r39-wire-frame/`. No prior evidence altered. Seek actual
nonlinear reconstruction and measurement-safe inter-region resynthesis at
the nine touch-optimized regions; the 899/889 goals are not yet achieved.
