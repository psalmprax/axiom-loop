# How far does the query policy transfer?

Train on 1,536 three-operation list programs, validate on 256 four-operation programs, then evaluate on two fresh sets of 384 five-operation tasks each. Each task contains eight candidates, twelve possible inputs and one oracle call. The judge uses 24 separate examples. The candidate programs come from the same DSL across splits. This tests program length transfer on generated tasks, with no inference about large language models.

## Decision

Keep longest-input-first **with exact pruning**. The rule selects a probe by the number of distinct answers and skips executions only when they cannot improve that decision. Each challenger must match optimal split quality, require no more candidate executions and improve median validation latency by at least 10% before replacement. The validation set used 8,909 calls for the baseline and 8,936 for the diversity rule. No challenger met both cost conditions. The longer test sets were evaluated after the decision.

On the combined 768 tasks the selected method found 749 correct answers on the judge using 27,613 candidate executions, down from 73,728 for exhaustive evaluation. The diversity rule used 27,380 executions but took longer on both timing samples. Its score adds sign, parity and value diversity. The exact guarantee covers the best available partition, which can still leave programs indistinguishable. All tested menus were checked for overflow and for agreement between two independent interpreters.

## Ranking alone

These results use each policy's top-ranked input directly, without exact reranking. All three seeds see the same test tasks. The direct linear and heuristic arms are deterministic.

| Policy | Seed 745 | Seed 746 | Seed 747 |
| --- | ---: | ---: | ---: |
| Longest | 705 | 705 | 705 |
| Diversity | 716 | 716 | 716 |
| Direct linear | 717 | 717 | 717 |
| Shuffled targets | 612 | 641 | 647 |
| Predictive checkpoint | 716 | 704 | 713 |
| Continued supervision | 713 | 704 | 710 |
| Leave-one-out | 714 | 705 | 712 |
| Clipped group-relative | 713 | 705 | 712 |
| Full-action expected utility | 715 | 706 | 706 |

The additional full-action head maximizes expected reward using exact categorical gradients over the twelve training actions. Reward gives one unit for perfect separation plus a small credit per distinct output. It does not consume hidden judge values. Its gradient is checked by finite differences. The other training methods use the [earlier study](predictive_queries.md) with one shared predictive checkpoint per seed. The sampled arms use eight actions per group. Optimizer update counts and teacher access differ. This is a matched-data study. See the previous study for the separate CPU-time experiment.

The six held-out prediction errors for the latent encoder range from 0.486 to 0.512, compared with 0.659 to 0.690 for shuffled targets. The representation learns useful structure. The direct linear baseline still wins on unaided top-one accuracy. Each reinforcement-learning arm's paired 95% episode-bootstrap interval against supervision includes zero on both samples for all seeds. There is insufficient evidence to promote either.

## Reproduce

```sh
export PYTHONPATH=.:../non-neural-program-search/src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m unittest discover -s tests -p test_probe_utility.py
python scripts/bench_policy_generalization.py
```

[Results](../runs/investigation/policy_generalization.json) include sampled reward counts, paired differences and timings. Positive differences in calls saved indicate less work. Online timings use the first training seed and three measured passes after warmup. They include feature computation, scoring and exact selection. Dataset generation, training and the external oracle are excluded. Time is machine-dependent.
