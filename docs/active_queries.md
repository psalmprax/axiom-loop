# Choosing two questions for an ambiguous program search

Exploratory results, 23 December 2026. This is separate from [RANKER-GPU-001](training.md). The registered 25-operation experiment and its evaluation procedure are unchanged.

## Research question

When several programs produce the five observed outputs, can two more observations identify a program that generalizes? A simulated teacher supplies labels only after an action is chosen. A deployment needs a real source of answers and an explicitly authorized query set.

The [policy](../axiom_loop/investigation/active_queries.py) uses the independent LOOP interpreter. The [study](../scripts/bench_active_queries.py) enumerates 14,424 one-, two- and three-instruction programs from the 24 NNPS list operations. Five visible lists define each group. We require at least three different outputs and 2–4096 programs. We draw source programs from these groups. All candidate outputs on visible and candidate query lists are cross-checked against NNPS. The judge checks the first surviving program on 32 additional inputs. Passing is agreement on those samples only.

## Training and controls

The six-dimensional policy uses partition statistics including maximum and expected surviving mass, number of labels, singleton fraction, normalized entropy and size of the first program's partition. The pre-training step imitates the minimax rule. From identical weights, the supervised arm continues imitation. The other arm applies two-step REINFORCE with a leave-one-out baseline and group size eight. The reward is one when the selected answer passes every training check. Evaluation uses greedy actions. Trainer seeds are 51, 52 and 53. Eight repeated teacher rollouts and eight stochastic trajectories match the count, with different computational costs.

Training uses four input pools starting at seed 27200. The original evaluation uses four other pools starting at 37300. Removing overlapping target programs leaves 372 training items. Evaluation has 384 tasks and 378 distinct targets. Half the pools narrow visible values to 0, 1 or 2. Tasks sharing the same inputs are correlated. No confidence interval treating the tasks as independent is justified.

| Choice | Passes out of 384 | Passes on the 146 splittable tasks | Queries |
|---|---:|---:|---:|
| First program, no question | 304 | 66 | 0 |
| Seeded random | 364 | 126 | 227 |
| Seeded random among splitting questions | 377 | 139 | 186 |
| Minimax | 382 | 144 | 170 |
| Supervised pre-training, continued supervision or RL | 382 | 144 | 171 |

Exact expectations from enumerating random choices were 365.92 and 377.84 passes. Only 5, 6 and 7 training groups gave differing rewards within the group across the three seeds. More RL did not establish a gain. A test of learning should measure the share of informative trajectories as well as end-to-end search cost.

## Planning and the allowed questions

The [transfer test](../scripts/bench_query_transfer.py) compares votes per program with votes per distinct predicted signature and with GTC's exact two-step planner. A signature is the output vector over the allowed queries. Equal signatures can differ on unseen inputs. We use the first program in grammar order within a signature. Before asking the teacher we check every possible first answer against the proposed follow-up. If more than 64 signatures remain or no two-step guarantee exists, we fall back to greedy selection over signatures and report that status. The guarantee concerns only the signatures.

| Collection | Original 16, greedy over programs | Expanded 171, greedy over programs | Expanded 171, greedy over signatures | Expanded 171, adaptive |
|---|---:|---:|---:|---:|
| Original 37300–37303 | 382 | 383 | 382 | 382 |
| Fresh at transfer time, 49100–49103 | 376 | 382 | 383 | 383 |

The additional 155 choices exhaust lists of lengths one to three over −2 through 2. One missed pair needs at least four surviving positives to expose truncation. Another needs two different positive even values to reveal a rotation. An extra menu covers repeated values, distinct same-sign values of the same parity, short inputs and zeros. These choices were informed by the first two collections, which are development data for this follow-up.

The [support test](../scripts/bench_query_support.py) used a new collection starting at seed 58100. Each menu allows at most two labels per task, but generating predictions for a larger menu costs more.

| Menu | Greedy correct / 384 | Greedy labels | Adaptive correct / 384 | Adaptive labels |
|---|---:|---:|---:|---:|
| Original 16 | 383 | 158 | 383 | 163 |
| Structural 16 only | 380 | 165 | 382 | 173 |
| Mixed 32 | 384 | 161 | 384 | 170 |
| Short-list expansion to 171 | 383 | 160 | 383 | 168 |
| All 187 | 384 | 160 | 384 | 169 |

The expanded 187-question adaptive policy scored 383 and 383 on the two earlier collections. Including a useful question does not ensure the selector asks it. Prefer the simple baseline until more demanding evaluation justifies extra planning. Future tests should separate unseen operations or task families, monitor wrong-but-consistent answers, charge all candidate evaluations and withhold the final judge from training. These results do not establish an improvement on the 25-operation beam.

## Replay

Use sibling checkouts on work/active-experiment-kernels. The first experiment requires NumPy and the NNPS DSL. GTC is required for transfer and support. The reference CPU plan also uses cc. Each JSON record stores the outcomes and question indices. The compressed records are ordinary gzip JSON.

```sh
export PYTHONPATH=.:../non-neural-program-search/src:../axiom-gtc/src OPENBLAS_NUM_THREADS=1
python -m unittest discover -s tests -p test_active_queries.py
python -m unittest discover -s tests -p test_query_transfer.py
python scripts/bench_active_queries.py
python scripts/bench_query_transfer.py --plan cpu
python scripts/bench_query_support.py --plan cpu
```

[Training verdicts](../runs/investigation/active_queries.json) · [Transfer records](../runs/investigation/query_transfer.json.gz) · [Menu records](../runs/investigation/query_support.json.gz)

Background includes [CrossBeam](https://arxiv.org/abs/2203.10452), [reinforcement learning for program synthesis](https://arxiv.org/abs/1805.04276) and [REINFORCE with a leave-one-out baseline](https://arxiv.org/abs/2402.14740).
