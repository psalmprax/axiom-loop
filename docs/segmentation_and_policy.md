# Long program search and query policies

## How much information does the solver need?

Two held-out seeds supply 32 programs per length each, with a rotation
operation. A hit means agreement on all 69 distinct private judge inputs
for one task. It does not imply source recovery or global equivalence.
The declared source length may exceed the minimal equivalent length.

| Public evidence | Length 15, hits / 64 | Length 25, hits / 64 |
| --- | ---: | ---: |
| Five final rows, existing mode 3 | 5 | 0 |
| Five final rows, diversity mode 4 | 6 | 2 |
| Five rows with intermediate snapshots every three operations | 36 | 32 |
| 24 rows with intermediate snapshots every three operations | 52 | 53 |
| 24 rows with intermediate snapshots every four operations | 53 | 51 |

[Mode 4](../axiom_loop/investigation/bridge.cpp) reserves a quarter of the
beam for different intermediate length profiles and most recent operations.
Five fixed unlabeled probes help prune duplicate behaviors. Collisions and
aliases are possible. Mode 4 is optional. It used the same expansion ceiling
as mode 3 but more time, 13.06 versus 11.11 seconds summed across length-25
batches, excluding optional requery. With up to two additional labels the
two modes passed 2 and 1 length-25 tasks respectively. See the [blind run](../runs/investigation/blind_diversity.json).

[Segment reconstruction](../axiom_loop/investigation/segments.py) receives
visible snapshots, never the source program. It searches up to four operations
per segment by iterative deepening and checks every proposed segment and the
concatenation independently. The 53/64 length-25 condition uses eight
intermediate snapshots on 24 rows, or 192 intermediate labels plus 24 final
labels per task. Additional input requests and search work are recorded in
the [instrumented run](../runs/investigation/segments.json). These conditions
have different information budgets. Blind long-program induction remains open.

## Can learned first actions beat simple rules?

The [policy experiment](../scripts/bench_query_value.py) uses 1,792
length-three training menus and 960 length-four held-out menus across
three evaluation seeds. It tests all eight possible source programs per
menu. A case passes if the selected program agrees on all 32 fresh inputs.
None of those inputs are used as questions. Each policy gets 12 proposed
questions and up to two labels. The second action, if needed, uses exact
minimax partitioning on survivors. Candidate executions include the
first question and all remaining probes on survivors if still ambiguous.

A supervised teacher estimates expected second-round work from syntax
and question features. RLOO fine-tunes it for 480 updates with groups of
eight sampled actions on 64 menus per update. A separate JEPA-style linear
model predicts six frozen whitened execution features. It then fits a cost
head and folds both linear maps into one scorer. The target view uses the
answer multiplicities and output lengths during training. Deployment
requires no candidate execution to rank the first action. The shuffled
control permutes the target view within each menu. Prediction MSE fell
from 0.598–0.632 for the shuffled view to 0.429–0.458 for the aligned one.

| Method | Passed / 7,680 | Executions | Labels | Seconds |
| --- | ---: | ---: | ---: | ---: |
| Teacher | 7,651 | 101,964 | 9,058 | 1.616 |
| RLOO, Python | 7,647 | 99,676 | 9,002 | 1.524 |
| RLOO, native | 7,647 | 99,676 | 9,002 | 0.538 |
| Predictive representation, native | 7,652 | 99,445 | 8,983 | 0.541 |
| Permuted representation, native | 7,633 | 202,438 | 10,570 | 0.890 |
| Longest | 7,646 | 100,754 | 9,002 | 0.535 |
| Most distinct values | 7,647 | 99,852 | 8,984 | 0.511 |

The [native CPU scorer](../axiom_loop/investigation/query_kernel.c) combines
syntax interactions before scoring and falls back to the Python reference
on close ties. Both RLOO paths selected identical first actions on all 960
menus. Timing includes query selection, candidate and source evaluations
and result accounting. Training, judging and the single 0.237-second build
are excluded. The 2.83× ratio applies to native versus Python RLOO.

Resampling 960 whole menus 3,000 times keeps all eight sources together.
Against the distinct-values rule, the representation gained 0.065 percentage
points, with a nominal 95% interval from about −0.0003 to +0.1432 points.
Its execution difference was −0.053 per case, interval −0.307 to +0.205.
Both include zero. These exploratory intervals are conditional on this
generator and a single training run. Keep the simple rule available.
[Measurements and paired comparisons](../runs/investigation/query_value.json)

## Reproduction

Use a C/C++17 toolchain, CPython development headers, NumPy and sibling
checkouts. The joint verifier regenerates the MAG-GRAV enclosure and GTC
policy before checking the independent numerical samples.

```sh
export PYTHONPATH=.:../non-neural-program-search/src:../mag-grav:../axiom-gtc/src
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python scripts/bench_blind_diversity.py
python scripts/bench_segments.py
python scripts/bench_query_value.py
python scripts/verify_joint_stage.py
```
