# R15: actual archived phase artifact geometric compiler

The R14 product-sharing compiler improved nonlinear synthetic residue circuits
but retained all 51 actual archived R5/R6 phase artifacts. This checkpoint
explicitly targets those 51 retained gates, not the earlier synthetic wins.
The comparison baseline is the strongest selected R14 artifact, incorporating
R13 and earlier compiler changes. No new claim of fundamental novelty relative
to the wider synthesis literature is made. All admitted candidates preserve
exact input-output phase and coordinate semantics.

## Four exact compilation arms

1. **Selective quotient parity elimination.** Keep a GF(2) matrix of only
   *unemitted* phase functionals in live coordinates. A physical `CX(a,b)`
   changes the live row `b ^= a`; in the dual expression representation it
   toggles bit a in every mask with bit b set. Select small blocks of nearby
   functionals; equal column signatures on the selected subspace permit
   a CX to clear several row constraints simultaneously. As soon as a
   functional becomes a singleton, emit its phase and remove its constraint.
   Unlike a full simultaneous chart, its physical pivot is released for
   reuse. Pivot scoring uses downstream exact Hamming changes, not prime
   positions or speculative correlations. All actual CX are recorded, and
   the original coordinate map restored by paid reverse path or exact
   alternative linear synthesis. Each candidate is independently recertified.
2. **Native phase atom graph walk.** Bounded beam over states `(live GF2
   basis, remaining phase atoms)`. An atom may be applied only when its
   physical parity coordinates coexist; a CNOT is a graph edge. Native
   P8/CZ/CCZ and exact parity expansions compete. The lower bound used in
   pruning is max(number of missing distinct phase masks, number of rows
   differing from required identity coordinates): one CX changes one row.
   Search is bounded (beam128 on reported archived panel); paths pruned by
   beam are not an optimality certificate. Every selected gate list is
   reconstructed and independently coefficient verified.
3. **Phase barrier dependency closure.** A CX commutes with diagonal phase
   gates reading unaffected wires, including its control; it cannot pass a
   phase reading the changed target. Right/left floating flushes any forced
   predecessor closure while preserving order. Exact commuting cancellation
   and paid linear block synthesis join previously separated affine maps.
   Applying this after selective routing or atom search further improves
   actual cases. It found the strict win on largest R6-5.
4. **Simultaneous parity bank.** For independent k parity rows, choose k
   physical pivot columns for invertible B; write matrix as `(B,C)` with
   external controls. Compute B and rectangular injection C (or B after
   `B^-1*C`), apply all P8 simultaneously, reverse exact chart. A rectangular
   control block shares parity walk paths between target consumers. The
   walk on a fixed pivot uses Hamming distance, exact Held-Karp for ≤6
   nontrivial states, bounded nearest neighbor/two-opt otherwise. All local
   chart operations and target fan-outs are CX counted; the block paths can
   interleave because control sets are disjoint and target writes XOR-commute.
   Bank assigns actual rows to actual pivots without free swaps. This arm
   did not strictly dominate any of the archived incumbents on all resources,
   but yields a separately verified depth/CX Pareto alternative.

The default portfolio selects lower entangler count, then T proxy, native
count and dependency depth, **only if all five metrics (CX, native count,
entangler proxy, T, logical depth) are nonincreasing** versus the R14
baseline. No scratch, ancilla or free output permutations. Exact input/output
phase offsets are retained. The CLI has optional `--depth-first` among
nonregressing candidates and `--bank` for the extra compilation effort.

## Actual archived results

| Panel | Resource-improved / retained | CX | Native gates | T proxy | Depth |
|---|---:|---:|---:|---:|---:|
| All 51 actual R5/R6 artifacts | 21 / 30 | 4,034→3,836 | 4,438→4,228 | 695→685 | 3,007→2,076 |
| Actual R5 (45) | 16 / 29 | 253→234 | 552→521 | 590→580 | 373→333 |
| Actual large R6 (4) | **4 / 0** | 3,745→3,566 | 3,841→3,662 | 96→96 | 2,594→1,704 |
| Actual small R6 (2) | 1 / 1 | 36→36 | 45→45 | 9→9 | 40→39 |

Across all 51, 11 have a strict CX saving, while 21 improve at least one
tracked resource. Aggregate CX falls **4.91%**, native gates **4.73%**,
entangler proxy 4,482→4,284 (**4.42%**), and logical depth **30.96%**.
All four large artifacts now improve, including the structure that R14 left
untouched. No admitted depth regression.

| Actual large R6 artifact | CX | Logical depth | Selected method |
|---|---:|---:|---|
| 32 data wires | 175→165 | 87→85 | phase-barrier float + block |
| 64 data wires | 601→564 | 315→170 | selective quotient + phase float |
| 128 wires R6-4 | 1,321→1,202 | 765→299 | selective quotient |
| 128 wires R6-5 | 1,648→1,635 | 1,427→1,150 | phase-barrier float + block |

R6-5 separate Pareto alternative: 2,108 CX versus the incumbent 1,648, but
logical depth 363 versus 1,427 (-74.56%), zero scratch, unchanged 40 T proxy.
This is **not** the default selected circuit and no universal superiority is
claimed. It is an independently verified speed-vs-gate-count option for
architectures where depth is more valuable than gate count. It has a complete
gate list and proof in `pareto-alternative.json`.

## Fresh heldout checks

Ten newly frozen cases seed 150711, fixture SHA
`6c47b1c4a1b196e820a37deb752a6db6736b5e5a9d18760b4882ec8bc68daab6`.
The prior live baseline uses R11 shared route, independent route, R13
phase portfolio where bounded, and paid R13 affine block compaction, then
applies the same nonregression guard. All candidate routes are exact-verified.

| Fresh family | Wins / retained | CX | Depth |
|---|---:|---:|---:|
| 4 independent fixed-weight parity panels (16/32/64/128) | 3 / 1 | 2,396→1,879 | 1,074→603 |
| 3 mixed native phase panels (5/6/7) | 3 / 0 | 28→25 | 38→33 |
| 3 disjoint pair negative controls | 0 / 3 | 112→112 | 9→9 |
| All 10 | 6 / 4 | 2,536→2,016 | 1,121→645 |

The fresh independent 128-wire case has 24 phase functionals, CX
1,626→1,128 (-30.63%), depth608→287 (-52.80%), T unchanged24. Candidate
compilation takes 75.23s versus 7.84s baseline on one loaded-machine run.
No compiler runtime improvement claim. The bank arm alone finds a lower-depth
option (1,340 CX, depth141) for this fresh case, but the default chooses the
lower gate count. Fixed-weight and native panels are synthetic heldout
workloads, not replacements for the actual archived benchmark. The four
actual large R6 artifacts are repository benchmark artifacts (not physical
hardware circuits nor external competition score).

## Verification

Six focused tests cover random parity bank and selective routes including
linearly dependent phase masks, native multiwire phase graph walk, 100 random
phase-floating programs checked on all basis inputs, exact Held-Karp tour
and rectangular parity injection, altered phase/output coordinate rejection.
Independent Boolean-vector replay against original R11/R12 source tables
checks 2,552 basis assignments for actual artifacts, four original sparse
certificates (186,387 coefficients); the bank Pareto alternative additionally
independently checks 77,482 coefficients. Fresh parities are separately
expanded from the frozen source coefficients into exact Z8 monomials, and
fresh native gates independently compared on 224 basis inputs. All final
charts, phases, offsets and zero scratch are preserved. No hardware topology,
noise, logical fault tolerance, physical runtime or quantum advantage claim.

Replay from here with exact R14 checkpoint at `../AXIOM-R14`:

```sh
export PYTHONPATH=../AXIOM-R14/AXIOM-R13/r13-compiler:../AXIOM-R14/AXIOM-R13/AXIOM-INVENTIVE-R12/r12-flat-phase/deps
python -m unittest -v
python run.py
python selective_run.py
python atom_run.py
python float_run.py
python finalize.py
python fresh.py make
python fresh.py run
python replay.py
python cli.py cli-input.json cli-output.json
```

All top-level files listed in `MANIFEST.sha256`. Earlier checkpoints are
pinned, not modified. No GitHub writes performed.
