# Search, challenge and independently replay

The original solvers and the registered GPU trial are unchanged. This CPU investigation synthesizes list programs from five examples. The solver receives no source program and no list of options containing the answer. A separate executor in non-neural-program-search checks each returned program on 69 additional lists. Success is sample agreement.

## What to use

- `feedback_search.beam` reserves part of its width for distinct length and operation families. It can meet a backward search of up to five reversible operations and synthesize an affine suffix with an overflow check. Deduplication also observes two unlabeled lists. This heuristic can still discard a useful prefix.
- `feedback_search.solve` keeps multiple visible fits. With a label provider it chooses counterexamples, charges at most the specified number of queries, and can restart once when no proposal survives. A unique answer refers only to the searched pool.
- With `challenge_first=True`, a different policy tests one-edit rivals of the first fit. It uses the label allowance even if rivals agree. It may return a provisional candidate under ambiguity. It never certifies equivalence, and it does not restart. Keep the answer and provisional fields distinct.
- `feedback_training.train` predicts the embedding of a future execution state using a frozen training-only target projection. Training includes a shuffled-target control. A supervised ranker then learns from retained and dropped competitors on its own search frontier. Training rewards combine partial and complete agreement after replaying the source suffix on training rows. No suffix or reward is given to test-time search.
- `timed_update` compares continued supervised updates, leave-one-out policy gradients and two clipped group-relative updates on the same cached process rewards. This is a contextual bandit with teacher completions. A complete multi-step rollout would cost more.

```python
from axiom_loop.investigation.feedback_search import solve

result = solve([[2, 1], [4, 3]], [[1, 2], [3, 4]],
               depth=1, observe=sorted, budget=1)
assert result["answer"] == (1,)
```

## Evidence

All studies below exclude rotation from training and require it in the source of each test task. An equivalent program may omit rotation. These small exploratory samples differ from the [150-task source-path study](source-path.md) and from the eight-candidate query problem. Comparisons across different draws cannot establish a gain.

[First trial](../runs/investigation/feedback.json) and [inverse trial](../runs/investigation/feedback_inverse.json) each used a beam of 12, three training seeds and 12 common cases per length within a trial. No arm solved a 25-operation case. The learned predictor did not consistently beat the shuffled control or the hand score. The study also recorded supervision, label costs and mixed-reward groups.

[Paired search trial](../runs/investigation/feedback_endings.json) used 48 fresh programs per length, width 32 and a common search limit. Modes 0, 1 and 2 correspond to the rows below. The added methods consume additional compute. Timings include feedback.

| Search | First correct, 5 operations | First correct, 25 operations |
| --- | ---: | ---: |
| Diverse forward | 17/48 | 1/48 |
| Plus backward search | 23/48 | 1/48 |
| Plus affine completion and correlation | 26/48 | 1/48 |

[Fresh challenge trial](../runs/investigation/feedback_challenge.json) shared the same initial beam across the three policies. Each policy received at most two labels. This experiment runs the two selection functions directly without a restart.

| Policy | Short correct out of 48 | Long correct out of 48 | Short labels | Short query executions |
| --- | ---: | ---: | ---: | ---: |
| First fit | 21 | 1 | 0 | 0 |
| Require one survivor | 9 | 0 | 11 | 8,397 |
| Challenge and retain a provisional answer | 24 | 1 | 57 | 20,466 |

The challenge generated 4,728 short mutation attempts. It recovered three answers without losing any of the original 21 successes. Four of its 28 returned short proposals failed hidden tests. Its one returned long proposal passed. Additional labels and computation preclude a claim of superiority at equal cost. The main obstacle remains finding a useful long program in the first place.

[Timed process study](../runs/investigation/process_budget.json) used a common checkpoint and reward table per seed. The final update allowance was 0.25 CPU seconds per arm, ending after the current group. The records separate shared preparation, final updates and evaluation. The same 16 short and 16 long tasks were used for each training seed. The short first-answer counts were 8, 8, 8 for supervision, 9, 9, 9 for leave-one-out, and 9, 8, 9 for the clipped group policy. All long counts were zero. Several improvements came from the same tasks. Timed runs can change with machine load. The evidence does not justify replacing the solver.

## Reproduction

From this repository with sibling checkouts, run the following. The two full integration checks require NumPy, SciPy, the CPU compiler and their normal repository dependencies.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH=$PWD:$PWD/../non-neural-program-search/src:$PWD/../axiom-gtc/src:$PWD/../mag-grav
python -m unittest discover -s tests -p test_feedback_search.py
python scripts/bench_feedback.py
python scripts/bench_feedback.py --inverse
python scripts/bench_endings.py
python scripts/bench_challenge.py
python scripts/bench_process_budget.py
python scripts/verify_stage.py
bash scripts/test_stage.sh
```

The last command fetches each other stage branch once, prints the commit IDs, and runs both the new contracts and the historical CPU replay. It requires network access. The regular regression suite still uses its pinned dependencies. Stage CI runs the live check afterwards.

The companion experiments are [error-based memory routing](https://github.com/psalmprax/non-neural-program-search/blob/dbd5b56d36ff3ce90213b44a25b4d39975abde7c/docs/validated_archive.md), [planning and kernel routes](https://github.com/psalmprax/axiom-gtc/blob/15e70ff6a1555c3bd59fe4506ebbf9e1f3f9f05d/docs/validated_routes.md) and [joint uncertainty and force controls](https://github.com/psalmprax/mag-grav/blob/bcc36a9d4d5712471c582d07470485bbe4cafd54/omega/JOINT_CALIBRATION.md).
