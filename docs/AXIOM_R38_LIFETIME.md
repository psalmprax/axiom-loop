# R38 — virtual predicate lifetimes and exact quantum outcome retirement

**Outcome:** a conservative source-level improvement to the actual R37 decoder,
not a narrower decoder, hardware result, or official competition submission.
The ambitious all-admitted branch remains experimental because dependency depth
regresses. R37 and the incumbent competition file are preserved.

## Derivation

A clean scratch value (p=ab) normally consumes a scratch qubit across many
CX/CZ consumers. If the defining operands stay unchanged, substitute the
predicate into every consumer. For a common toggle on a set of distinct target
bits (t_0,dots,t_{k-1}), conjugate a CCX on the arbitrary (possibly dirty)
pivot (t_0) by the fanout network (C=prod_{j>0} CX(t_0,t_j)).
Then (C,CCX(a,b,t_0),C) toggles all targets by (ab) and restores the
pivot's original bias. The dual phase construction makes the pivot the parity
of all phase targets using incoming CXs, applies CCZ, and reverses the CXs.
Repeated target occurrences cancel modulo two. No additional clean ancilla is
needed. The kind and order of gates are proved against every actual crossing,
including signed phase operators, not inferred from a repeated motif alone.

For a clean inverse closure the virtual predicate is never materialized.
For measured uncomputation, a branch with HMR outcome (m\in\{0,1\}) has
factor ((-1)^{mab}/\sqrt{2}). Replacing HMR of the predicate with HMR on the
now-clean wire and conditional CZ of its defining operands preserves that branch.
An additional exact reduction is possible when the original conditional CZ
cancels the branch phase and the outcome is subsequently dead. The native
proposer screens the classical use chain. A separate NumPy-column verifier
checks the only guard read, stable predicate, subsequent definite overwrite
(or terminal non-observability), and absence from the actual registered-bit
interface. In that case the two original measurement branches have equal
quantum action and sum to the same channel, so the HMR and its matching
phase correction may both be deleted. **This preserves the exposed quantum
and registered classical behavior, not internal measurement transcripts or
seed-by-seed random draw assignments.**

The archived R37 clean-start lifetime ledger is SHA-bound to the exact
authorized source. The rewrite assumes computational-basis signed permutation
gates and the documented HMR semantics; linearity then preserves arbitrary
coherent superpositions on that supported input subspace. Noncommuting
crossings, mutable defining supports, unsupported arity, costed-gate
regressions, conflicting rewrites and live measurement outcomes fail closed.
Overlapping predicate windows can share immutable controls but not modified
targets or each other's virtual wire. The emitter verifies all output columns
and preserves the complete register block.

## Actual 169.8M-instruction decoder

R37 SHA-256 `70be9a990ea9fb886132df460b72ab9a4803a5fd35a7ef3b50b6066fef5673ae`.
The native proposer found 8,876 stable-predicate lifetimes; 7,174 survived
independent operator and gate-cost screening (7,165 HMR, nine ZERO aliases).
7,132 HMR outcomes had provably dead matching corrections; 33 retained HMR.
The internal outcome identities use only 23 unregistered bit indices; every
subsequent measurement overwrite or absence of reads was independently checked.
The remaining 1,702 proposals are recorded: 1 noncommuting crossing, 18
overlapping transformed supports, 1,683 costed-gate regressions.
The all-admitted emission is then compared with a strict local subset:
retain only transformations with lower instruction count after dead-outcome
retirement and no costed-gate regression.

| Whole-circuit measure | R37 | R38 all admitted | R38 all + 6 commuting passes | R38 strict subset |
|---|---:|---:|---:|---:|
| Instructions | 169,814,265 | 169,927,275 | 169,804,711 | **169,813,730** |
| Static Toffoli-like | 317,271 | 317,271 | 317,271 | 317,271 |
| HMR opcodes | 90,568 | 83,436 | 83,436 | **90,213** |
| Scoped streaming reaction depth | 19,628 | 19,660 | 19,660 | **19,628** |
| Header width | 900 | 900 | 900 | 900 |

The strict subset removes 535 instructions and 355 HMRs while preserving
costed gate count and dependency depth. It includes 364 virtual predicate
rewrites. The all-admitted branch plus six independent commuting-involution
passes deletes 122,564 instructions from its own intermediate circuit and
ends 9,554 below R37, but depth remains 32 higher. The strict subset is the
preferred no-regression candidate; do not claim the all-admitted variant is
universally superior. Full official simulator/competition CLI was **not run**.

The independently scanned all-admitted (before cancellation) ledger gives
27,008 scratch lifetimes versus 33,872, peak still 60 scratch + 840 fixed.
The fixed-lifetime cap-49 disturbance certificate falls from 1,418 to
1,409 (same bound even with optimal pointwise borrowing); cap 54 falls
761 to 757, cap 59 remains 115. This is measured relief, not the 889 target.
The remaining long-lived values, especially the extended field-arithmetic
region, require architectural restructuring. The strict subset has 33,508 scratch lifetimes (355 HMR closures and nine ZERO closures removed), still exactly 60 peak, and retains the 115/761/1,418 width-disturbance requirements. See both fresh native ledgers and pressure receipts.

Strict candidate raw SHA-256
`5a0615fb8470599093a337c754985288d4c47eb6cb2435d5212ba66ff57c3479`.
External gzip artifact (not checked into the repository):
`78a655db64c18ba4cca5ca82248c05decf15b200069b0d1bab96203bccd76e4e`,
87,631,597 bytes, decompressed SHA independently verified.

## Validation and replay

Four focused unittest groups independently model arbitrary target bias and signed
measurement branches, covering 80 randomized fanout/phase-fixture designs,
128 clean-start basis states and two outcomes per fixture (20,480 branch
comparisons), plus alias, dead-outcome, noncommutation and mutation controls.
Actual full column reconstruction and readback use the R37 input.
Each cancellation pass independently replays exact local signed commutation.
The native width scanner uses APEDP header `omega_exact_arity.cpp` from stage
`20cad21bf21b33b70b17861d251e781607e90955`, SHA-256
`54db1099d657ef9be0f461d9c3d89921cd64105c1a3dac15edd3b6284b6de7cc`.

From LOOP root, with the authorized raw source and approximately 3 GB spare disk:

```bash
export PYTHONPATH="$PWD:$PWD/scripts/research"
ev=docs/evidence/axiom-r38-lifetimes
gzip -dc docs/evidence/axiom-r37-decoder/final-lifetimes.tsv.gz > /tmp/ledger.tsv
gzip -dc "$ev/proposals.tsv.gz" >/tmp/proposals.tsv
gzip -dc "$ev/dead-outcomes.tsv.gz" >/tmp/dead.tsv
python scripts/research/axiom_r38_virtual_predicate.py /authorized/r37.kmb /tmp/ledger.tsv /tmp/proposals.tsv /tmp/full-proof.json.gz /tmp/full-receipt.json --deadfile /tmp/dead.tsv
python scripts/research/axiom_r38_pareto.py /authorized/r37.kmb /tmp/full-proof.json.gz /tmp/strict.tsv /tmp/strict-dead.tsv
python scripts/research/axiom_r38_virtual_predicate.py /authorized/r37.kmb /tmp/ledger.tsv /tmp/strict.tsv /tmp/strict-proof.json.gz /tmp/strict-receipt.json --deadfile /tmp/strict-dead.tsv --candidate /tmp/r38.kmb
sha256sum /tmp/r38.kmb
python -m unittest discover -s tests -p test_axiom_r38_virtual_predicate.py -v
```

The proof JSON gzip container may have a different timestamp; the emitted KMB
digest is deterministic. The receipt's old/new opcode subtotals describe the
virtualization stage before dead-outcome removal; the final emitted count is
authoritative. The companion native source files can independently reproduce
the initial proposals and dead-outcome screen. The strict selection was replayed
from the archived full proof and its two selection lists matched byte for byte.
All six exploratory commuting-pair certificates, exact verification receipts,
emission manifests, fresh lifetime/depth/pressure evidence are archived under
`docs/evidence/axiom-r38-lifetimes/`.
