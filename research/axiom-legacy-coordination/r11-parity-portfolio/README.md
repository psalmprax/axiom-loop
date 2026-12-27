# R11 exact parity-coordinate compiler portfolio

**Result:** a cost-bearing, ancilla-free output parity basis for the
quadratic reversible compiler, integrated with the frozen R6.1 and R10
incumbents, independent APEDP symbolic verification, and exact GTC
interference/readout. It is not a quantum-hardware speed claim.

## Algorithm

For a block of commuting controlled-controlled-X gates with invariant
controls, write its reversible map as

\[ (x,y)\mapsto(x,y\oplus M\,m(x)), \]

where `m(x)` enumerates distinct quadratic control monomials, and each
row of the binary matrix M is the support of the corresponding target.
R6.1 shares identical target directions. R11 instead compares every
ordered pair of nonzero target rows in a bounded greedy search. If
`row_v ^= row_u` lowers the number of Toffoli terms, it emits a physical
CX `u→v` in the input coordinate transformation and its inverse. Each
addition is accepted only if its immediate weighted reduction is positive:
`7*(old_support - new_support) - 2 > 0`. Therefore the coordinate map
and inverse are never free. The circuit is explicitly `L; U(LM); L^-1`.
The rows of M are bitsets, and the operations are exact GF(2) parity.

The portfolio considers this form in maximal disjoint control/target
CCX blocks in the source and strongest incumbent, then in up to 12
R6 radical-coordinate witnesses, with and without a certified R3/R4
rewrite. It retains the previous incumbent unless weighted cost strictly
improves and CCX count does not increase. The selected candidate is
independently proven by named-variable APEDP Boolean ANF on all n input
variables: exact coherent unitary equality and absolute phase preservation
because this gate alphabet is phase-free. Intermediate trial costs are
not advertised as proof certificates; only admitted improvements and
baseline are independently certified. Source, candidate, proof hashes,
resource limits and metrics are recorded. No extra quantum wires, virtual
wire relabel or ignored mapping cost. Weighted cost is CX + X + 3 SWAP +
7 CCX; logical depth is greedy gate-dependency depth, not a physical
routing/scheduling estimate.

## Frozen panel and results

Fixture SHA256 `04b676994efbc1e6dad1d5c0ab0a5f07d4b0e43c86b7cfff23941e43b4dc3bb1`:
16 previously independent R6.1 fanout/artifact cases not inspected or
used in the R10 coordinate tests (eight structural positive cases and
eight higher-degree/near-optimal controls), plus 12 fresh deterministic
synthetic circuits of widths 16/32/64/128. Baseline is the actual archived
strong R6.1 candidate for the existing cases, and fresh live R6.1 for
the constructed cases. Timings include proof and candidate search.

| Panel | Strict wins | Weighted cost | CCX | Raw gates | Sum logical depth |
|---|---:|---:|---:|---:|---:|
| 16 prior independent R6.1 artifacts | 8/16 | 3149→2578 | 122→105 | 2345→1902 | 989→373 |
| 12 new structured synthetic circuits | 0/12 | 9433→9433 | 720→720 | 5113→5113 | 2780→2780 |
| 12 retrospective R10 actual maps | 4/12 | 2834→2761 | 172→172 | 1798→1729 | 533→473 |

On the archived independent cases: weighted −18.13%, CCX −13.93%,
raw gates −18.89%, summed depth −62.29%. The fresh constructed panel
fails to improve on R6.1; the 52.43s measured live R6.1 compilation plus
12.10s portfolio overhead on that panel is a genuine negative result.
Prior-artifact search/proof adds 8.00s in aggregate; never infer faster
end-to-end computation just from smaller logical circuits. R10
retrospective reruns retain the best exact cost among the original
incumbent, admitted R10 independent GL proposals, and all applicable R10
constant-coordinate/shuffled proposals with nonincreasing CCX. This
compares against the strongest available concrete candidate, not an
unoptimized identity chart. R10 sample is NOT fresh evidence.

`coherent.py` executes actual H/T/CX sandwiches around four optimized
16–128-wire source circuits, two distinct seeded trials each, in GTC's
exact cyclotomic BatchFrameSimulator. Source, strongest incumbent and
new circuit agree on 110 exact basis-probability queries (46 nonzero)
and 80 Pauli-expectation queries and norm. Basis probes include actual
positive-support samples and random controls. The algebraic APEDP proof
certifies absolute phase; the frame probabilities alone cannot. GTC
aggregate times in the matched replay were approximately 1.068s source,
0.0391s strongest incumbent, 0.0386s new: the new GTC runtime is essentially
a tie with the strong prior compiler, not a claimed speed breakthrough.
The selected circuits may still be useful for physical resource reduction;
hardware routing, calibrated noise, and fault-tolerant logical decomposition
are untested here. No QEC code change or cryptanalytic application.

## Replay and entry point

Three exact checkout dependencies are pinned in DEPENDENCIES.md and
`check_dependencies.py`. Commands from this directory:

```bash
export PYTHONPATH=../axiom-loop-r7:../apedp-r7:../axiom-ir-gtc/src
python check_dependencies.py
python -m unittest -v
python replay.py          # revalidate exact selected circuits using saved strongest baselines
python coherent.py        # rerun GTC exact interference queries
python benchmark.py run   # regenerate complete live R6.1 fresh baselines; slower
python r10_replay.py      # optional, requires sibling R10 reversible arithmetic checkpoint
python parity_portfolio.py circuit-input.json output.json
```

Input JSON `{"n": 4, "circuit": [["CCX",0,1,2],["CCX",0,1,3]]}`.
Optionally include `incumbent` as a gate list; it must pass exact APEDP
semantic equivalence before it can enter the portfolio. Without it the
live R6.1 compiler runs. Current scope phase-free X/CX/CCX/SWAP, width
≤128; arbitrary mixed gates are not accepted as direct input. Caps and
invalid incumbents fail closed. Five focused tests cover exact distinct
vector overlap, invalid incumbent, optimal retention, work-cap stop and
an actual prior artifact. The GTC test is a separate compositional
interference check of an exact unitary replacement; it does not claim
general dense 128-qubit simulation.
