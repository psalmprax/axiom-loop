# Choosing an informative query under an execution budget

The first label is expensive when it requires asking a user or measuring
a real system. The candidate programs can be run locally before choosing
that label. The optional `max_probes` argument to `acquire` controls how
many ranked questions may be tested against the eight candidate programs.
The default is one. The selector maximizes the number of distinct outputs
and stops if a question separates all eight programs. Equal counts preserve
the learned order. Only the chosen question goes to the source.

The second stage reuses evaluated columns, evaluates missing columns on
survivors alone and asks at most one more question. With `early_stop=True`
it can stop the scan at a separating question. Both stages use the
ranker's own feature map. The native implementation resolves close score
ties with the Python reference.

## One-label experiment

Run `python scripts/bench_hard_query_policy.py` with this repository
and the sibling non-neural-program-search src directory on PYTHONPATH.
The [measured results](../runs/investigation/hard_query_policy.json)
cover 960 generated menus and all eight possible sources for each.
There are 12 questions per menu, matched in length and diversity.
Only public candidate outputs are used for first-choice selection.
Private judge outputs enter the accuracy calculation afterward.

| Ranking | Maximum questions tested | Correct out of 7,680 | Mean candidate executions per decision |
| --- | ---: | ---: | ---: |
| Rich | 1 | 7,322 | 8.00 |
| Fixed menu order | 4 | 7,562 | 14.41 |
| Rich | 4 | 7,602 | 12.27 |
| Original learned | 4 | 7,604 | 12.17 |
| Rich | 12 | 7,646 | 15.38 |
| Original learned | 12 | 7,646 | 15.09 |

The four-question rich policy improves on a single rich choice by 3.65
percentage points with a paired 95% bootstrap interval of 3.18 to 4.15
points. It uses more candidate executions. Against fixed order under the
same cap the improvement was 0.52 points, with an interval of 0.26 to
0.78 points. The difference between the two learned policies included
zero. These are counts of program evaluations. Feature construction,
training and latency are separate costs. No reinforcement learning or
general language-model superiority follows from this experiment.

## Native search

Mode 7 compares adjacent differences for each input row with suffix targets
using one shared integer scale. This preserves independent row offsets.
All candidates replay in the bounded interpreter. Empty and one-element
rows both map to empty differences. Each attempted primitive in a macro
now consumes one search step. Joins have a separate counter. Macros
remain opt-in.
