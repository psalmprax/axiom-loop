# Where does the search lose the right path?

## Protocol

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

# Result (23 December 2026)

Registered run: [rows](../runs/investigation/source-path.json), protocol commit `3021f86`, pushed before the tasks were drawn. **All four conditions hold: a ranker is
worth building.** It would have to be very good.

| arm | visible match | five hidden | all 69 hidden | gained / lost against plain | steps, millions |
|---|---:|---:|---:|---:|---:|
| plain | 39 | 3 | **1** | | 217.5 |
| true properties | 47 | 6 | 2 | 1 / 0 | 205.9 |
| keep 70 | 53 | 10 | 5 | 4 / 0 | 194.7 |
| keep 90 | 83 | 32 | 17 | 16 / 0 | 149.6 |
| keep 100 | 138 | 81 | **48** | 47 / 0 (p = 1.4e-14) | 70.4 |
| large | 60 | 10 | 3 | 2 / 0 | 1,816.4 |

| condition | needed | found |
|---|---|---|
| 1. path cut by its rank | at least 20% of plain failures | 138 of 149 (93%) |
| 2. keep 100 over plain | at least 15 tasks | 47 |
| 3. sign test | at most 0.05 | 1.4e-14 |
| 4. large search's gain | at most half of 47 | 2 |

**What it says**

- **The path dies at once.** In 102 of 149 failures it survives no further than the second operation; in 138, no further than the fifth.
- **More computing is not the answer.** Ten times the steps and eight times the width gain 2 tasks.
- **Five true properties are not enough.** Even with the *correct* length, sign, parity, size and order at four checkpoints, one task more is
  solved. The earlier attempt to predict them could not have worked, however good the predictor. A state ranker needs a richer target.
- **Near misses count for little.** Keeping the path at 90% of the levels gives 17, at 70% gives 5. A path has to survive every level.
- **Perfect ranking is not perfect solving.** With the path always kept, 90 of 138 visible matches still fail a hidden check: another program fits
  the five examples first. That limit is about too few examples, not about ranking.

## The present score works against the right path (exploratory, after the run)

The ranks at the levels where the path was cut are bad by construction. So the source's states were kept at every level, and the ordinary score's
own rank for them was read off (`runs/investigation/source-ranks.json`, first search mode).

On the 1,124 levels with more than ten times as many candidates as places, the ordinary score puts the right state behind 95% of the candidates
in the median. It would keep it on **1.9%** of these levels; drawing the beam at random would keep it on **7.8%**. The score rewards looking like the
final answer, and halfway through a long program the right list usually does not.

Caveat: once the source path is forced in, the rest of the beam is still filled by the old score, so its candidates are the ones that score likes.

## Next, cheapest first

1. **No learning:** give part of the beam to states chosen for difference, or at random, in place of likeness to the answer. If that alone beats plain,
   it is the control a learned ranker has to beat.
2. **Then a learned ranker** of states given input and answer, trained on programs whose steps are known, on new seeds, against that control.
   Stop if it does not beat it. Do not enlarge the model.

## Limits

One generator of random 25-operation programs, many with a shorter equivalent. The source's path is one right path; others may exist and are not
followed. The oracle arms are upper bounds for keeping *this* path, not solvers.

Reproduce: `python -m axiom_loop.investigation.trace NEW.json` (17 minutes or less on two cores); `--audit` checks the saved run without searching.
