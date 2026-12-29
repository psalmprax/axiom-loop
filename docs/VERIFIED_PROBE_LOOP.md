# Verified iterative probe-search optimization

The existing bounded two-observation DSL search originally predicted every
candidate/query pair for the exact policy and all surviving pairs for the
second heuristic-policy observation. This experiment refines that **same
classical policy** without changing actions, answers, or observation budget.
It does not train a new neural ranker, improve a quantum LLM, or establish a
quantum advantage.

Use the existing application entry point explicitly:

```python
from axiom_loop.investigation.sequential_probe import deploy
result = deploy(programs, queries, observe, planning="incremental")
```

The default remains the historical `legacy` planner so historical experiment
receipts and existing consumers are unaffected. The promoted challenger is
opt-in; `lazy` and `bounded` remain available for reproduction.

## Finite automatic refinement

All three candidates preserve original query order and exact lexicographic
partition objective. For n hypotheses, the best possible maximum group size
and squared group mass are (1,n). A partially constructed partition has lower
bounds given by the observed maximum and squared mass plus the count of
unseen hypothesis outputs. Since remaining outputs cannot improve that lower
bound, a dominated candidate can be skipped. A singleton partition's second
action is the smallest eligible menu index. Predictions may be cached; actual
observations are not cached or replaced.

The CLI freezes the development (64 length-three tasks) and validation (192
length-four tasks) panels, evaluates candidates in fixed order, and saves an
atomic JSON checkpoint after each round. The incumbent changes only after
strict aggregate reduction in candidate executions, no per-policy validation
cost regression and no legacy result mismatch. The list is deliberately
finite; a rejected tie is never promoted. No model parameters are fitted.
After candidate exhaustion, the champion is frozen before independent
length-five holdout generation; a failed holdout reverts to legacy without
testing or selecting alternate challengers.

Reproduce from repository root with SCIENTIA-X's `src` on PYTHONPATH:

```sh
PYTHONPATH=/path/to/non-neural-program-search/src:. python scripts/bench_verified_probe_loop.py --receipt /tmp/probe.json --stop-after-validation
PYTHONPATH=/path/to/non-neural-program-search/src:. python scripts/bench_verified_probe_loop.py --receipt /tmp/probe.json --resume
```

Checkpoint identity binds source files, candidate order, seed/split settings,
independent DSL implementation and old branch commit.

## Measured result

Validation covers both exact and longest policies on every one of eight
possible source indices for each task. This yields 3,072 target-policy
cases. No mismatches in actions, answers, status, survivor counts, observer
calls, or exact finite independent judge outcomes.

| Candidate | Validation predictions | Decision |
|---|---:|---|
| legacy | 180,886 | fixed reference |
| lazy | 83,883 | accepted |
| bounded | 83,883 | rejected tie |
| incremental | 83,084 | accepted |

Two separate untouched length-five panels, 192 tasks each, compare frozen
incremental to legacy. The independent SCIENTIA-X DSL generates observation
values and 32 judge inputs per task; the local interpreter checks every
generated judge output and observation. The judge cannot change the actions
or acceptance policy.

| Heldout | Legacy executions | Incremental executions | Result mismatches |
|---|---:|---:|---:|
| seed 627233 | 184,560 | 95,557 | 0 |
| seed 627234 | 186,364 | 101,385 | 0 |
| Total | 370,924 | 196,942 | 0 |

**46.91% fewer candidate evaluations**, same 6,088/6,144 finite-judge correct
answers, zero action/result disagreements. There were 196,608 judged
target-policy predictions and 12,288 actual observation calls per planner.
Wall times in this single run totalled 8.86s legacy versus 2.66s incremental;
not a standalone latency guarantee. Validation reduction: 54.07%.

Machine-readable receipt: [research/verified-probe-loop/receipt.json](../research/verified-probe-loop/receipt.json).

## Limits and safety

This is bounded search cost reduction, not a proof of globally minimal
execution count, universal program equivalence, or model prediction gains.
The holdout contains generated list DSL tasks within the repository's existing
limits, not arbitrary STEM problems. The code still makes real observations,
including when a singleton already identifies a candidate, and preserves
out-of-pool behavior. Source programs and independent judge are not provided
to deployment. Predictions remain host-side and exact.

Tests include generated random probes, duplicate hypotheses, overflow,
out-of-pool responses, all historical heuristic modes, learned-predictor
interface compatibility, invalid mode rejection and comparison to legacy.
