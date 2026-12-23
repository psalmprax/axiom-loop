# Where does the search lose the right path? Protocol

**23 December 2026, fixed before the test tasks were drawn.** Code: `axiom_loop/investigation/trace.py`, `trace.hpp`. No learning, no network, no
promotion rights. The normal solver is unchanged: the trace exists only in a study build, and the study checks that its plain arm gives the
ordinary solver's answers and step counts.

## Question

On 25-operation programs the unassisted solver passes almost nothing under 69 hidden checks, and [four correct checkpoints](landmarks.md)
bring 49 of 150. Before anybody trains a model to rank intermediate states: is ranking what fails, and would perfect ranking be enough?

A first idea, "count the failures where the right state was reached and then dropped", decides nothing. The search tries all 24 operations on
every state it keeps, so the right next state is always reached. What matters is how early and how badly it is ranked, and what an upper
bound can solve.

## What runs

150 fresh programs (seeds 508213, 771904, 136627; 50 each), five visible examples, up to three search modes, first visible match returned.

| arm | beam width | steps per mode | what is added |
|---|---:|---:|---|
| plain | 512 | 600,000 | nothing |
| true properties | 512 | 600,000 | the earlier study's penalty, with the *true* five properties at steps 5, 10, 15 and 20 |
| keep 70, 90, 100 | 512 | 600,000 | the source program's own states are kept in the beam at 70%, 90% or all levels |
| large | 4,096 | 6,000,000 | nothing |

"Keep 100" is what a perfect ranking of the source's states could reach. "True properties" is what a perfect predictor of those five
properties could reach. Both use an oracle and are no solvers.

## Decision rule

Build a learned ranker of states only if all four hold:

1. in at least 20% of plain failures the source's path was cut by its rank (not by the step budget);
2. keep 100 passes the strict check on at least 15 more of the 150 tasks than plain;
3. exact two-sided sign test of that difference at most 0.05;
4. the large plain search gets at most half of that gain, so that more computing is not the simpler answer.

If 1 fails, work on the budget. If 2 or 3 fails, ranking is not the bottleneck: stop the ranker. If only 4 fails, enlarge the search first.

Also reported, without a rule: how far the path survived, the rank at which it was cut, and visible matches that fail hidden checks.

## Seen before

Practice programs of seed 990017 only, six of them, to test the code. There the plain search lost all six paths by rank within the first
levels, and keep 100 matched the visible examples on five but passed the strict check on one.
