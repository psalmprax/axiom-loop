# R12 verified joint chart search and structural discovery memory

This research implements an exact, bounded extension to R11's target
parity basis optimizer. The central change is not a new numerical
constant or ranking by candidate position: **both sides of a vector
quadratic map become discoverable representations**.

## Joint coordinate search

For invariant Boolean controls `x` and targets `y`, write
`(x,y) -> (x,y XOR q(x))` where each component of q is square-free
linear/quadratic ANF over GF(2). A control transvection `x_u ^= x_v`
substitutes in every affected monomial, while a target transvection
`y_v ^= y_u` combines output rows. In particular
`x_u*x_v -> x_u*x_v XOR x_v`, so the induced linear term is charged
as an actual CX, not thrown away. Distinct contributions that arrive
at the same monomial are XORed before evaluating cost. An early
incremental-gain check caught precisely this collision between a linear
term and a quadratic term; the correction was tested with 80 randomly
composed control/target chart sequences and independent exact APEDP
semantic proofs.

A physical sequence of input transvections, the transformed ANF circuit,
and the reverse transvections implements the original reversible map.
Every CX coordinate change is charged twice, including inverse; no
ancillas, relabeling or dropped linear corrections. The beam ranks
candidate moves using their exact immediate net weighted gain, not
prime/constant-position numerology. At each step, the search may retain
intermediate states up to two CX cost units above its initial state so
complementary moves can escape a strictly greedy local optimum. Depth8,
beam3, branch6, up to 4 global R6 coordinate witnesses were fixed before
the test. Higher-degree input may still contain eligible local commuting
CCX blocks. Candidate admission requires lower weighted cost and
nonincreasing CCX versus strongest concrete incumbent. Selected exact
phase-free unitary equality is independently certified by APEDP named-
variable ANF. Logical depth and proxy weights are NOT routed hardware
costs.

## Negative evidence memory

The structural state is the dimensions plus the canonical coefficient
bitsets and explicit search budget. The search deduplicates states
reachable by different coordinate paths, retaining a shorter physical
path. It stores accepted and failed transitions, including exact gain,
resource costs and state hashes, so repeated canonical blocks at different
wire locations can reuse local search. It caches exact no-improvement
results only at the identical budget, not as global optimality claims.
The full physical candidate is independently recertified each time.
A separate learned ordering experiment used only first16 prior-artifact
development traces, fitting beta-smoothed empirical success rates for
first-move mode and gain sign; it applies a bounded ±3-unit ordering bonus
with the same number of executed candidates. Unseen feature classes have
smoothed, weak evidence (not a mathematical advantage). It did **not**
improve final heldout cost over exact-gain ordering.

## Measurement

| Panel | Strict wins | Weighted cost | CCX | Raw gates | Sum logical depth |
|---|---:|---:|---:|---:|---:|
| 40 stored R11 outputs (28 frozen +12 R10 retrospective) | 15/40 | 14772→14526 | 997→953 | 8744→8762 | 3626→3601 |
| 8 fresh deterministic heldout synthetic cases | 4/8 | 944→656 | 118→76 | 236→200 | 118→83 |
| Learned ordering, same 8 | 4/8 | 944→656 | 118→76 | 236→200 | 118→83 |

Against strongest R11 selected circuits, weighted cost falls **1.67%**,
CCX **4.41%**, but raw gates increase **0.21%**. The aggregate logical
depth reduction is only 0.69%. The full new search and verification took
25.52 seconds across 40 cases; not a runtime improvement claim. The 8
fresh fixtures were frozen before their evaluation, generated locally
from hidden control/target bilinear charts (positive) and sparse/cubic
negatives. Fixture hash `2b977175f0a3fa9b8e4e17c4a5344f4d4ddecc6a6a7ccfc223390440604a4e89`.
Fresh baselines were live R6.1 **plus R11**, not raw source. All four
structured positives improved, all four negatives retained, with a
30.51% weighted reduction and 35.59% fewer CCX. The data are intentionally
structure-aligned synthetic controls, not evidence of arbitrary circuit
advantage. The learned-ordering policy does not alter this outcome.
One measured run reported 1.24s vs 1.11s, but that is not a reliable
learned runtime result (no repeated timing panel).

Across the 40 stored artifacts, exact fingerprint memory recorded 62
hits, 31 negative hits and 127 unique searched structures. Direct
cross-block replay tests a 32-wire fresh hidden block in four distinct
physical locations at n=128. Both cold and shared cache candidates are
byte-identical and independently APEDP-proved. Three cache hits reduce
measured search 0.233s→0.165s; search+proof 0.263s→0.202s in a single paired
run, not a universal speed claim. See complete traces in JSON receipts.
No physical-device tests, QEC or LLM breakthrough claims from this module.

## Exact replay

Restored R11 minimal dependencies are sibling `r11-pinned-loop-apedp`
and `r11-parity-portfolio`; source module hashes and complete prior
manifest are recorded in R11's `check_dependencies.py` and manifest.
From this directory:

```bash
export PYTHONPATH=../r11-pinned-loop-apedp:../r11-parity-portfolio
python -m unittest -v
python benchmark.py
python heldout.py run
python trace_order.py train
python trace_order.py evaluate
python memory_replay.py
python cli.py cli-input.json cli-output.json
```

`benchmark.py` uses saved R11 full source+strongest selected output.
`heldout.py run` regenerates live strong baselines from frozen fixture.
`trace_order.py train` only first16 rows of the R11 benchmark, then
`evaluate` reads previously frozen eight heldout baselines. All receipts
include input hashes and exact admitted gates. CLI accepts phase-free
`{"n": n, "circuit": [...], "incumbent": [...]}`; optional incumbent is
independently proven before selection, otherwise live R11 baseline runs.
Proof cap failures stop without candidate. Invalid input is rejected.
No remote writes.
