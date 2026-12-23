# Compositional search, two-step representations and policy controls (cycle 2)

The earlier affine bridge joins prefixes to exact inverse/affine suffixes,
but directly scores prefixes against the goal. Mode 3 introduces a
landmark objective: up to 14 distinct signatures from verified inverse
suffixes, with one third of the beam allocated to distance from plausible
predecessor goals. Modes 0–2 are retained. The whole-program splice route
independently mutates, inserts, deletes, swaps and recombines candidate
words and preserves distinct length/exact-row fitness families. It counts
primitive applications, caps mutation attempts, and replays all accepted
programs with the independent Python semantics. Both routes use only
five public examples. Whole-word search has no completeness claim.

Fresh rotation-held-out sources (48 per length, 69 independent judge inputs):
| Source length | Bridge first | Landmark first | Splice first | Splice any | Union selected |
|---|---:|---:|---:|---:|---:|
| 5 | 39 | 41 | 38 | 45 | 46 |
| 15 | 0 | 3 | 0 | 1 | 0 |
| 25 | 0 | 0 | 0 | 1 | 1 |

The landmark comparison has the same expansion ceiling, not the same
runtime (length-25 aggregate batch time 8.04s versus 3.01s). Splice was
slower on short sources. The union route adds both search budgets and
buys up to two independently supplied fresh labels, selecting from
public-consistent candidates by minimax disagreement and shortest-word
tie breaking. It does not claim equal end-to-end compute to either route.
It recovered one length-25 task, but long reasoning remains unsolved.
Every candidate is checked independently before judging. Source lengths
are not minimal program lengths.

A second experiment pretrains a masked, action-conditioned predictor of
first- and second-step surviving candidate group sizes. The context adds
three fixed public-hypothesis execution probes; actual source labels are
not used in context. The training set uses 640 length-three episodes; 256
length-four episodes are held out, 32 separate judge calls per episode.
Second actions are chosen only after obtaining the first actual label,
using the remaining candidate pool. Offline training evaluates every
intervention; final SFT, RLOO and clipped group-relative updates have
matched 0.20 CPU-second budgets after a shared teacher. Reward trades
strict success against 0.35 times the first survivor fraction; this
weight is an experimental design choice. All routes have a two-label
ceiling. Unknown answers outside the candidate pool fail closed.

Prediction MSE on the held-out set: 0.634–0.666 with the aligned target,
0.981–0.992 with shuffled targets, 0.931 for a zero prediction. This
supports the representation's predictive value, but it does not
establish an advantage for the learned decision policy.

All learned arms and cheap first-query controls succeeded on 255/256
held-out episodes. Exact two-step planning succeeded on 256/256.
Cheap longest first used 5,843 candidate executions; learned routes used
11,800–11,888, including the 24 context executions per episode. Full
exact planning used 24,576. The fixed first used 9,055. Keep cheap
deterministic first selection and exact planning as controls; training
did not earn promotion. These are small symbolic policy models rather
than large-scale language-model training.

Reproduce from LOOP root with NNPS src on PYTHONPATH:
python scripts/bench_landmark_bridge.py
python scripts/bench_splice.py
python scripts/bench_pool_selection.py
python scripts/bench_sequential_probe.py
JSON receipts under runs/investigation/ retain per-episode observations,
metrics and training work. CPU-time training can vary with scheduling.
