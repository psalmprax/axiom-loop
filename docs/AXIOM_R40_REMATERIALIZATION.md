# R40 — exact rematerialization and zero-slot obstruction on the full decoder

**R39 remains preferred and frozen.** R40 produces an independently verified
actual partial rematerialization candidate, but it does not lower the full
decoder width, and adds gates and reaction depth. No official competition
submission or simulator result changed. Do not claim the 899 target.

Frozen R39 raw KMB:
`85580d99b0d71753e4a07f346e532c00eee9e886ff7943755fc2df0b12872af7`,
LOOP review head `f775614d257d3d6e0268481cf9be21382834d92b`.
All source event positions below refer to that exact R39 file.

## 1. Exact gap rematerialization

If the target wire is (q=f_a(x)) at a depth-zero cut (a), untouched by
all source instructions until the second depth-zero cut (b), and
(q=f_b(y)) at (b), insert XOR-to-target (f_a) at (a) to clear it and
XOR-to-target (f_b) at (b) to restore the original state. No external
operation sees the omitted state. This is branchwise exact on every
computational-basis input satisfying the independently certified equations;
by linearity it preserves arbitrary coherent amplitudes and phase, including
the original HMR outcomes mapped by event identity. Only affine formulas
were emitted here. They are sequences of X/CX gates; all original instructions,
classical operands, register data and guards remain unchanged.

Three independent analyses were used:

* Full-prefix symbolic Boolean propagation through all actual source
  instructions (pinned APEDP header, exact XORs of opaque unique symbols).
  Gaussian reduction queries whether the target is an affine function of the
  other materialized wires; a bounded nonlinear screen also tests whether
  unresolved product symbols have factors representable as present-wire
  affine forms. Hashes choose cache buckets only; no approximate equality.
* Independent full-prefix column-major affine-equation transport. Exact X,
  CX and SWAP substitutions preserve the equations; HMR projects old
  measured coordinate out of the affine row space and inserts the exact
  reset equation. Unknown nonlinear or guarded targets are projected
  conservatively, with direct known-control simplifications and exact
  tri-state classical guard evaluation. Thus a surviving relation is
  sufficient, while absence is not impossibility.
* Separate row-major full-prefix verifier checks supplied equations by
  exact GF(2) row-space membership without solving for the target. For
  symbolic affine relations the existing independent APEDP full-prefix
  query verifier checks the supplied equation directly. Proof-support
  binding refuses mismatched or incomplete replay records. A separate
  native full retained-event verifier checks every emitted operation and
  every original operation and independently enforces untouched targets.

## 2. Nine frozen targets and relation-first alternative

The nine touch-minimal R39 lifetime regions have 3,260 maximal
guard-depth-zero untouched gaps. Of these, 391 intersect the R39 critical
coordinates. Even if their rematerialization were free, their union covers
2,264,441 of 2,264,910 critical source coordinates, leaving **469**
coordinates uncovered. A separate sweep over all scratch lifetimes finds
2,371 alternate gaps around those holes; seven selected alternate gaps
cover all 469 geometrically. That is not an algebraic proof of recovery:
only one alternate pair (18 of those coordinates) has an affine proposal;
all 14 alternate endpoint symbolic queries refuse.

| Actual source search | Queries | Positive relations | Both-end gap proposals |
|---|---:|---:|---:|
| Nine-target endpoints + six critical-cut scratch panels, symbolic | 1,142 | 37 affine + 12 product | 9 (298 summed critical coordinates) |
| Same queries, independent affine transport | 1,142 | 99 affine | 21 (3,100 summed critical coordinates) |
| All-scratch relation-first, all gaps crossing six witness points + top100 by critical coverage, symbolic | 912 | 41 affine + 3 product | 19 (1,318 summed critical coordinates) |
| Same relation-first panel, independent affine transport | 912 | 82 affine | 28 (1,714 summed critical coordinates) |

Summed coordinates may overlap and are not union coverage. The 456 distinct
relation-first gaps cover four of six witness points with affine
both-end proposals. Neither source point 153069036 nor 156147608 has a
both-end scratch proposal. A separate bounded distributive Boolean/product
screen (358 queries on those two unresolved points and possible covering
gap endpoints) gives two isolated affine relations and zero product
relations; neither is at the two critical cuts. The nonlinear product
proposals elsewhere are archived but not emitted.

## 3. Stronger independent clean-window union and exact obstruction

The two last unresolved cut points do have certified affine singleton
relations, but on **registered** coordinates:

| Critical source position | Certified zero immediately before source gate | Actual gate consuming that zero slot |
|---:|---|---|
| 153069036 | q829 = 0 | CX(503,829) |
| 156147608 | q487 = 0 | CX(247,487) |

Their actual untouched clean intervals end exactly at the corresponding
gate: q829 [153068933,153069036), q487 [156132606,156147608). A zero
before a gate is not a free physical slot during that gate.

The stronger exact row-major affine idle sweep emits 50,501 known-zero
**and untouched** windows across all quantum wires. Union with R39
source-bound scratch lifetimes and registered clean windows produces
94,970 merged zero intervals. Independently swept pointwise occupancy:

| Metric | R39 prior clean certificates | R40 union |
|---|---:|---:|
| Peak full logical occupancy | 900 | **900** |
| No-free-slot critical coordinates | 2,264,910 | 2,263,949 |
| Critical segments | 4,763 | 4,767 |

The union removes 961 critical coordinates (0.0424%) but does not permit
even pointwise capacity 899; all six witness cuts still require 900
materialized/touched slots. Consequently no allocator that relies only on
these exact certified idle intervals can produce a 899-width coloring,
even if it freely renames and reuses registered coordinates. No compact
header is emitted. This is a conservative zero-certified packing
obstruction, not a proof of information-theoretic minimal width.

A future route is deferring write-only prefixes from known zero and
reconstructing at the first read, rather than only lifting untouched
gaps. A bounded actual source screen finds 5,943 such prefixes that
intersect critical source ranges. For example q487 at 156147608 has
three writes before its first read at 156147619; proving its
reconstruction or a safe delayed equivalent may free that 11-coordinate
initial residency. These prefixes are **unverified proposals**; none
was substituted or counted as a gain in R40.

## 4. Actual bounded emitted candidate: exact but not preferred

A maximum-coverage nonoverlapping selection (tie: fewer inserted gates)
from independently replayed affine endpoint equations admits 16
rematerialization gaps with 1,682 covered critical source coordinates.
Both-boundary evidence was independently replayed (42 row-major
equations and 10 symbolic equations checked). The selected supports
are checked against the exact proof inputs, not merely matching cut IDs.

| Whole-circuit metric | Frozen R39 | R40 rematerialization experiment |
|---|---:|---:|
| Instructions | 168,219,242 | 168,219,936 (+694 CX) |
| Static Toffoli-like | 317,271 | 317,271 |
| HMR opcodes | 90,213 | 90,213 |
| Scoped streaming reaction depth | 19,628 | 19,632 (+4) |
| Fresh exact native physical scratch peak | 60 | 60 |
| Actual total width | 900 | 900 |

The independent native full event replay verifies all **168,219,242**
retained events, all 694 inserted gates, all 16 target-untouched gaps, and
byte-identical register/nonquantum columns. Fresh actual native scanner
recognizes five additional exact-zero closures (3,918→3,923 lifetimes,
411→416 exact-zero closures, 3,495 HMR closures unchanged); its opaque
abstraction does not recognize every valid affine equation established
by the separate row-space verifier. The actual native pressure bounds
remain 3/33/63 dedicated and 3/32/62 optimistic for 899/894/889 targets.
Neither width nor reaction depth improved, so do not promote R40 over R39.

Actual experimental output raw SHA:
`f65bd8db685cd73d36a3be6eae95fc3da83b781f0754236df7e49243a912bde2`.
No new large binary is checked in or delivered because this candidate is
not a strict gain.

## 5. Reproduction and tests

Three focused test groups pass, covering the signed action with measurement
outcomes on a deliberately reconstructed gap, independent native
equation and retained-event replay, proof-tamper rejection, and exact
idle-window union checks. Full source and all emitted columns replayed
and hashed; full official simulator/core and competition CLI not rerun.

The native APEDP header is pinned to stage
`20cad21bf21b33b70b17861d251e781607e90955`, SHA
`54db1099d657ef9be0f461d9c3d89921cd64105c1a3dac15edd3b6284b6de7cc`.
All proposals, queries, full replay receipts and exact merged interval
data are under `docs/evidence/axiom-r40-rematerialization/`.
Decompress archived TSVs to ordinary files; use the authorized R39
binary and the pinned header. For the emitted experiment:
```bash
export PYTHONPATH="$PWD:$PWD/scripts/research"
ev=docs/evidence/axiom-r40-rematerialization
gzip -dc "$ev/row-proof.tsv.gz" >/tmp/row-proof.tsv
gzip -dc "$ev/row-check.tsv.gz" >/tmp/row-check.tsv
gzip -dc "$ev/affine-proof.tsv.gz" >/tmp/affine-proof.tsv
gzip -dc "$ev/exact-check.tsv.gz" >/tmp/exact-check.tsv
# Reverify equation files independently before emission.
g++ -O3 -std=c++17 scripts/native/axiom_r40_affine_replay.cpp -o /tmp/affine-replay
/tmp/affine-replay /authorized/r39.kmb /tmp/row-proof.tsv >/tmp/row-check-fresh.tsv
cmp /tmp/row-check.tsv /tmp/row-check-fresh.tsv
# Compile pinned APEDP omega_exact_arity.cpp and replay affine-proof.tsv
# as independently documented in prior AXIOM-IR source verification.
python scripts/research/axiom_r40_emit_rematerialized.py /authorized/r39.kmb "$ev/selected-plan.json" /tmp/row-proof.tsv /tmp/row-check.tsv /tmp/affine-proof.tsv /tmp/exact-check.tsv /tmp/r40.kmb /tmp/receipt.json
g++ -O3 -std=c++17 scripts/native/axiom_r40_rematerialization_replay.cpp -o /tmp/full-gap-replay
/tmp/full-gap-replay /authorized/r39.kmb /tmp/r40.kmb "$ev/selected-plan.tsv"
sha256sum /tmp/r40.kmb
```
For the stronger clean-window union run
`axiom_r40_affine_idle.cpp SOURCE` to recreate the extra affine idle ledger,
then `axiom_r40_unified_idle.py` with that ledger and the decompressed frozen
R39 scoped lifetime and idle ledgers. Verify exact source SHA and use
existing native scan and pressure scripts for the actual emitted KMB.
The global relation and alternate-gap scanners are diagnostic and
never output a width-reduced circuit.
