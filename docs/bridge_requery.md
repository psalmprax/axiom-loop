# Continuation: candidate support, two-label repair and predictive policy

23 December 2026. Experimental CPU routes; earlier default solvers retained.

The research brief prioritizes questions that change the available answer set,
then training against equal-budget controls. The new native bidirectional
frontier admits exact joins and integer-affine invariant joins, with all
emitted words independently replayed on the five public examples. Search
budget, width, depth and output count are bounded. The portfolio interleaves
three different ranking heuristics. Neither the source word nor hidden judge
examples enter the proposal engine. Five observation rows, the DSL's 24
operators and length at most nine are explicit restrictions.

The new acquisition API chooses from eight pairs of fresh probes. It asks an
independent observer for exactly two labels. It filters existing proposals;
if absent, it restarts from a substituted five-row panel and checks every
returned proposal against all seven observations, including undefined outputs.
A sample-consistent word is provisional. The evaluation uses 69 independent
judge inputs per test task. Source length is not necessarily minimal length.

The representation study predicts withheld execution summaries and retains a
raw feature residual. Compare true, shuffled-target and raw-only encoders.
The common supervised teacher starts all three final policies. The final
optimization arms use 0.25 CPU seconds each: sampled best-action imitation,
leave-one-out relative policy updates and clipped group-relative updates.
The offline training and evaluation datasets record the outcome of each
candidate intervention; deployment receives only two labels. The offline
all-action repair cost is retained separately and is much larger on deep tasks.

| Held-out tasks | Exact first | Bridge first | Simple structural repair |
|---|---:|---:|---:|
| 160 length-5 sources | 123 | 123 | 142 |
| 160 length-25 sources | 1 | 1 | 4 |

Long tasks: bridge returns public fits for 35 vs 32 using the exact join;
either offers a correct candidate for only 2. Aggregate native search times
were 11.18 vs 12.72 seconds across timed batches. At width 512 on a separate
80 short and 80 deep tasks, first-success counts for heuristics 0/1/2
were 63/67/68 on short tasks and 2/2/2 on deep tasks. Portfolio long-task
aggregate time 16.57 seconds vs 9.67 for mode 0. This does not justify
promoting a slower portfolio or claiming deep generalization.

| Representation | SFT (three seed counts /160) | RLOO | Clipped group |
|---|---|---|---|
| Raw | 141/143/141 | 144/144/143 | 140/140/139 |
| Predictive | 143/141/140 | 143/145/143 | 141/140/140 |
| Shuffled | 143/141/141 | 143/143/144 | 141/138/138 |

Random-list and structural repairs obtain 141 and 142 on the same short test
set. The small raw RLOO advantage is repeatable over training seeds on that
fixed set; the shuffled negative control rivals learned prediction.
Learned policies achieve only 2–3/160 on long tasks, below structural 4.
No claim of a reliable learned-policy advantage, unique program identification,
large language-model training, or long-horizon solution. CPU-time budgets
match the final update stage, not total collection and training cost.
Exact policy weights and outcomes can vary with CPU scheduling; all per-task
results and measured draws/updates are recorded.

Reproduce from repository root with NNPS src and LOOP root on PYTHONPATH:
```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python scripts/bench_bridge.py /tmp/bridge-pool.json
python scripts/bench_requery.py /tmp/bridge-pool.json > runs/investigation/bridge.json
python scripts/bench_portfolio.py > runs/investigation/bridge_portfolio.json
python -m unittest discover -s tests -p test_bridge_requery.py
```

The cross-project stage runner now covers the new APIs alongside the existing
cross-project receipt replay. Other continuation tracks: recurrent immutable
row memory (SCIENTIA-X), quality-gated packed CPU projection and interval-range
planning (GTC), continuous ringdown bounds and energy ledger (MAG-GRAV).
The open research problems are stronger candidate generation on deep sources,
representations that beat shuffled controls, learned acquisition that beats
structural repair, robust transfer to novel symbolic input panels, full-model
compression, scalable certified experiment design and validated coupled
physical trajectories. Hardware and laboratory access remain external blockers.
