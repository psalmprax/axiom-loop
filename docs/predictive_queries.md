# Predicting the value of an experiment before running it

## What worked best

On two 512-task sets, an exact pruning rule with longest-input-first ordering preserved all successful answers and reduced CPU time for query selection. Eight programs agreed on two public input lists. The system could ask for the output on one of twelve new lists. It chose a query maximizing the number of different answers, then took the first consistent program. The judge checked that program on 24 separately drawn lists.

| Four-operation test seed | Exhaustive calls | Pruned calls | Correct with either policy | Median CPU-host speed ratio |
| --- | ---: | ---: | ---: | ---: |
| 318352 | 49,152 | 15,892 | 505/512 | 2.34× |
| 958630 | 49,152 | 15,694 | 505/512 | 2.49× |

Each call executes one program on one proposed input. Timing includes query ordering, program evaluation and selection. It excludes training, generation, external oracle and judging. Ten warmed trials alternated method order on this machine. Ratios divide full median wall time by pruned median wall time. These are CPU measurements for this DSL workload. See [times](../runs/investigation/probe_cost.json).

The [selector](../axiom_loop/investigation/predictive_queries.py) stops evaluating a query as soon as its current distinct count plus the number still unseen cannot improve the best result, including canonical tie order. A perfect split identifies every program and ends the search. Different perfect splits always identify the same source. The guarantee assumes a validated menu with total program semantics. The benchmark checks all rows for overflow independently. The selector alone only checks rows it executes.

```python
from axiom_loop.research.verify import execute
from axiom_loop.investigation.predictive_queries import select_probe

j, answers, calls = select_probe(beam, menu, list(map(len, menu)), execute)
# Ask the external oracle exactly once, on menu[j]. Match its result to answers.
```

## Learned representations

The training set has 1,536 distinct source programs of length three. The first challenge set has 512 distinct sources of length four. Eligible programs have at least seven distractors matching both public examples. The source is uniform in the sampled eight-program beam. Training and evaluation program lengths are disjoint. Semantically equivalent programs may remain. Two independent interpreters agree on visible examples, possible actions and test outputs. This is a generated ambiguity task, with no claim about arbitrary programs or LLM-scale behavior.

A JEPA-style predictive objective maps the syntactic beam and unevaluated input features through a 48-unit tanh network to six latent coordinates. The training-only target encoder is a frozen whitened PCA projection of the sorted answer multiplicities and output-length histogram. It learns the geometry from executed training responses. Neither query executions nor hidden judge outputs enter the predictor at inference. The tests cover the analytical derivatives, whitening, rank failure, clipping, zero-advantage groups, canonical ties and 250 randomized selection cases.

Across seeds 121–123, held-out mean squared error was 0.379–0.384 versus 0.816–0.831 for shuffled training and 0.793 for a constant zero prediction. Effective rank was 5.54–5.72 out of six. The latent head retained meaningful information. A direct linear feature baseline scored 483/512, close to the predictive head at 482–484/512. The learned ordering needed 16,119–16,219 executions in exact search. The cheaper longest-input rule took 15,892. Use the simple rule on this workload.

This experiment adapts the representation-prediction principle from [I-JEPA](https://arxiv.org/abs/2301.08243) and uses explicit whitening for collapse control. It does not reproduce an image encoder or establish a general solution to representation collapse.

## Post-training and reinforcement learning

All models begin from the same per-seed supervised head on frozen latent features. The teacher distributes credit uniformly across actions tied for the most distinct outputs. The two policy-gradient arms use eight sampled actions against a common hidden source, binary judged success and exact categorical KL regularization. One uses leave-one-out credit. The other standardizes within each group and performs three clipped likelihood-ratio updates. These are one-step adaptations of [RLOO](https://arxiv.org/abs/2402.14740) and [group-relative optimization](https://arxiv.org/abs/2402.03300).

| Seed | Continued supervision | Leave-one-out | Group-relative |
| --- | ---: | ---: | ---: |
| 121 | 482 | 480 | 480 |
| 122 | 483 | 481 | 479 |
| 123 | 484 | 484 | 484 |

The fixed-data comparison logs 61,440 sampled rewards per arm. Supervision uses teacher labels, with sampled rewards serving only as diagnostics. Its per-step compute differs from the reinforcement arms. Of 7,680 sampled groups per arm, the group-relative arm saw 1,158–1,255 groups with reward variation. In the first challenge set, 379/512 tasks had actions with different rewards and four lacked any successful action. [Full results](../runs/investigation/predictive_queries.json) include paired bootstrap intervals over episodes conditional on this generator. Training seeds reuse the same test data.

The [separate time-budget run](../runs/investigation/policy_budget.json) used freshly sampled training and challenge tasks with seeds 641011 and 841011. Each post-training arm received a 250 ms process-CPU target after common preprocessing and warmup. The final mini-batch took actual times to 250.0–257.1 ms. The timer includes sampling, labels from cached tables and optimizer work. It excludes table construction, latent pre-training and evaluation. On this second challenge set, supervision scored 474–477, leave-one-out 472–475 and group-relative 470–476 out of 512. The longest-input baseline scored 478 and exhaustive split selection scored 502. These results give no consistent reason to prefer RL. Exact reported timings and time-limited weights will vary.

## Reproduction

From AXIOM-LOOP, with the corresponding non-neural-program-search checkout alongside it and NumPy installed, run the following. The optional checkpoint directory receives predictor parameters and all four heads for each seed. The script reopens each archive without pickle and checks the predicted latents.

```sh
export PYTHONPATH=.:../non-neural-program-search/src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m unittest discover -s tests -p test_predictive_queries.py
python scripts/bench_predictive_queries.py --checkpoints /tmp/query-checkpoints
python scripts/bench_policy_budget.py
python scripts/bench_probe_cost.py
```
