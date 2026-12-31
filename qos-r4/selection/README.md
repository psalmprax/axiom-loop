# R4 deterministic advisory pass selector

The selector is an **ordering heuristic**, not a mathematical proof engine,
a learned quantum model, or a mechanism to discard compatible untested passes.
The R4 controller retains exact eligibility, prior-R3 attempt suppression,
incremental independent proof verification, strict Pareto admission and
checkpoint anchors. It must verify candidates regardless of ranking.

## Interface and model

`Selector(model)(best, eligible, history)` returns exactly the same eligible
`(Pass, manifest)` rows in deterministic ranked order. No pass is permanently
filtered by predicted utility, including unknown fingerprints or newly added
portfolio methods. A caller-imposed budget may pause; it cannot turn remaining
eligible passes into convergence. The selector records score fractions and
integer feature/prior statistics in `.last`, and sampled work in `.work`.

For literal circuits, at most **8,192** gate rows are scanned in deterministic
disjoint evenly spaced windows (small circuits scanned in full). Features
count sampled disjoint inverse opportunities, shared-control contiguous
bilinear rank upper-bound opportunities, opaque barriers and bounded
overlap-commuting inverse signals. They are conservative advisory structural
proxies, not proof of available Pareto improvements. No candidate circuit
created or validated by the scanner. Feature cache retains only a single
vector, keyed by the controller's current committed incumbent identity; a
restart rescans deterministically. Initial calls avoid reserializing the whole
circuit simply to make a heuristic cache key.

The frozen model uses pass-fingerprint/feature-bucket empirical success and
benefit counts with Laplace smoothing, plus simple explicit structural work
and cost-class priors. Scoring uses exact rational arithmetic; unknown methods
retain a nonzero exploration score. Per-job online history refers only to
previous committed pass results of that same optimization. History from
other held-out jobs never updates the model.

The two actual prior 100K R3 primary/prior-heldout checkpoint histories were
read and chain/artifact identities verified, not rerun. They contribute six
plateau trial labels (adoption excluded); only the genuinely new parallel
pass remains eligible on each historical incumbent. Twelve separate freshly
generated development circuits were executed on the actual R4 controller,
giving 80 additional pass-trial labels. Total frozen model: **86** trials
over four fingerprints. The fresh evaluation panel and SHA were fixed before
development evaluation, disjoint from development; model is immutable and
does not learn from the fresh panel. This empirical prior is not an
independently trained general ML ranker or evidence of predictive universality.

## Actual matched literal holdout

21 fresh/adversarial circuits, including three 100K-register sparse-support
cases, evaluated via the actual R4 proof-gated controller and same portfolio
(including the parallel-components method). Each arm starts from a verified
identity R3 parent created for that new circuit. Arms alternate execution
order. Every final circuit separately passes exact source→candidate ANF
verification; no unsupported operation is accepted. Timing includes
controller, checkpointing, pass execution, proof and selector overhead,
excludes common parent adoption and additional independent final audit.

| Metric | Fixed | Adaptive |
|---|---:|---:|
| Actual attempted passes | 147 | 112 |
| Accepted passes | 27 | 27 |
| Final objective equals other arm | 21/21 | 21/21 |
| Controller wall time | 4.0096 s | 4.1509 s |
| Parent-process CPU | 0.3840 s | 0.3804 s |
| Selector wall overhead | 0 | 0.0167 s |

Adaptive reduces actual pass attempts **23.81%** with equal final objectives
and zero cost regressions on this panel. It is not a wall-clock win: the small
panel was 3.52% slower, dominated partly by process/parallel overhead. CPU
reported is parent process only, not summed child-process CPU. Equal objective
does not imply byte-identical optimized topology; exact proof establishes
semantic equality. A different ordering can change local minima on future
workloads. Therefore **fixed ordering remains the default; adaptive selector
is an opt-in advisory/work-count candidate only**, not a universal or
automatically promoted runtime optimization.

Separate disclosed favorable synthetic stress: 100K-register, 9K active
wires, 10K literal replicated inverse-heavy gates, same frozen selector and
no new training. Fixed six vs adaptive five attempts, both final zero gates
with exact dirty-state equivalence; wall0.6594→0.4990 s (24.3% lower in this
particular favorable workload, selector overhead35.4ms). This does not erase
the slower fresh panel or establish arbitrary 100K native state execution.

## Separate typed 100K/10M history

Structured preparation checkpoint histories are kept separate from literal
gate training. The actual R3 pinned GHZ/phase history was independently
replayed from copied checkpoint files and produced a distinct typed prior.
The typed ranker prioritizes descriptor-compatible transforms but retains all
eligible rows. On the strongest family-specific fixed-order comparison,
historical starts14→14 attempts; fresh checkpoint jobs starting known
variants8→8. The explicitly weighted (not default Pareto) phase-chart
alternative improves4→3 attempts. All final descriptors/metrics match.
No expanded gate rows or newly executed native samples; this is scheduling
and replay evidence, not fresh 10M circuit validation or cross-family wins.
Three invalid typed descriptors refused.

## Reproduce

From repository root, using the existing pinned optimizer, structured and
parallel backends:

```sh
export PYTHONPATH="$PWD/qos-r4/selection:$PWD/qos-r4/engine:$PWD/qos-r3/optimizer:$PWD"
python -m unittest -v test_selector
python qos-r4/selection/benchmark_selection.py --out qos-r4/selection/results
python qos-r4/selection/benchmark_typed.py --out qos-r4/selection/results
python qos-r4/selection/benchmark_large.py --out qos-r4/selection/results
```

All five focused tests pass: bounded scan, all eligible passes preserved,
immutable model/disjoint fixture, deterministic restart and actual controller
portfolio extension, typed no-suppression. Frozen commitments, actual
development/fresh runs, separate typed and synthetic receipts are in
`results/`. The model used by the R4 controller is `model.json`. This study
does not modify R3, submit a quantum competition entry, or claim physical QEC
or arbitrary 10M quantum speed.
