# Lineage 2: prices fitted to today's engine

This branch changes what the engine charges. Every run pins the files that hold the
prices, so this starts a new lineage: earlier runs stay valid as records and cannot be
resumed, replayed or compared in ticks with runs made here.

## Why

The prices of lineage 1 were fitted to the engine that ran the registered experiment. The
engine has since become about ten times faster at expansions that need no fresh model
answer, at unchanged prices. Blind search was then charged 5 to 10 ticks per microsecond
and model-guided search about 1, so a comparison "at equal compute" gave the model several
times more real time than its rival ([Scoring by the stopwatch](self_rewriting_loop.md#scoring-by-the-stopwatch)).

## What changed

| Operation | Lineage 1 | Lineage 2 |
|---|---:|---:|
| take a candidate from the queue | 4 | 0.5 |
| expand it | 20 | 2.5 |
| order the next tokens of a state afresh (new) | not charged apart | 32 |
| judge call, program tasks | 7 | 5.0 |
| judge call, mag-grav tasks | 18 | 13.6 |
| model call | 140 + 100 per token of the whole query | (260 + 100 per new token) x size factor |

- **Ordering the next tokens is charged when it happens.** An expansion with a fresh model
  answer always orders them. One without reuses the order of its state after the first
  visit. That reuse is the speed-up the old prices missed.
- **A model call is charged for the tokens it has to run.** That is the part of its query
  which the previous model query of the same search does not already begin with, and at
  least one token. The charge is computed from the queries alone and does not depend on
  any cache.
- **The loop's NeoX scorer keeps the engine's cached prompt** (`representation/reuse.py`,
  now one of the pinned files). Its answers are bit-identical to starting over.
- **Budgets are unchanged**: 60,000 ticks for a program task and 120,000 for a mag-grav
  task, meant as 60 and 120 milliseconds.

The prices assume an AXIOM-GTC engine with the roll-back call, which is on that
repository's local branch `feature/rewind-position`. With an older engine every result is
the same, but a model call takes more real time than it is charged, and
`scripts/calibrate.py` says so.

## What a tick buys now

`python -m scripts.calibrate --memory RUN/models/TAG` at 150,000 ticks:
[lineage 1](../runs/calibration/engine-f0d6584.json) with 432 NeoX and blind searches and 48
memory searches, [lineage 2](../runs/calibration/engine-lineage-2.json) with 648 and 72.

| Kind of search | Ticks per microsecond, lineage 1 | Lineage 2 |
|---|---:|---:|
| Blind, no model | 5.24 | 0.91 |
| NeoX at every step | 0.97 | 0.89 |
| NeoX at the first step | 0.89 | 0.87 |
| NeoX token bag only | 1.04 | 0.77 |
| Memory snapshot | 1.00 | 1.03 |
| largest over smallest | 5.89 | 1.35 |

The same measure on fresh tasks at the nominal budgets, from the plans of the two
stopwatch rescorings:

| System | Lineage 1 | Lineage 2 |
|---|---|---|
| blind search, starting rule | 6.1 to 10.1 | 0.71 to 0.75 |
| blind search, its best rule | 1.9 to 5.7 | 1.00 to 1.03 |
| the self-rewriting arm's certified system | 0.95 to 1.49 | 0.71 to 1.28 |
| model at every step, prompt reused | not priced for reuse | 0.76 to 0.83 |

Every kind of search is now within about 30% of one tick per microsecond. How good that
is has limits:

- The fit moves by 10 to 20% between runs on this shared machine, and the machine's own
  speed moved by up to 40% between runs an hour apart. The lineage 2 range of the certified
  system, 0.71 to 1.28, is one system measured twice. Comparisons made inside one run are
  not affected; the absolute rate is.
- The token-bag kind is the furthest from one, at 0.77.
- The size factor underestimates a larger model. The six-layer model with the wider
  middle layer cost 2.4 to 3.6 times the starting model per call in two runs of
  `python -m scripts.call_cost`, against a factor of 2.0.
- The memory model's own prices were not changed. Its rate, 1.03, was measured on a small
  snapshot from three generations.
- A model without the reusing scorer is charged far too little, 0.11 to 0.24 ticks per
  microsecond, because the prices assume reuse.

## A short run

One seed, eight minutes per arm, 100 fresh tasks per project
(`runs/l2-exp1`, plan written before the arms started):

| System | Solved at the tick budgets | Solved at equal real time |
|---|---:|---:|
| plain enumerator: no engine, no model | 161 (by its stopwatch) | 150 |
| self-rewriting loop | 155 | 136 |
| blind search, its best rule | 154 | 141 |
| same loop, hand-written rules | 154 | no model certified |
| blind search, starting rule | 100 | 83 |
| starting design (model at every step), prompt reused | | 29 |

- Ticks and the stopwatch now tell the same story. The certified system and blind search
  with its best rule are level (155 and 154 by ticks, 136 and 141 by time), the plain
  enumerator is ahead and the starting rule far behind.
- The self-rewriting arm made one certified change inside its eight minutes: it switched
  the model off for program tasks and kept it for mag-grav tasks. That system is not
  cheaper than blind search with its best rule (8.9 task budgets worse, p = 0.99 for
  "cheaper") and solves fewer tasks than the plain enumerator at equal real time (136
  against 150, p = 0.013).
- The arm with hand-written rules ran 14 generations and certified nothing, so its system
  at the deadline has no model.

This is one seed and eight minutes. It shows that the lineage runs end to end and what its
ticks buy. It is not evidence about the method: the registered experiment gave each arm 18
minutes and two seeds.

## What this leaves behind

- Every earlier result in this repository is lineage 1: the registered experiments, the
  memory comparison, the research controller, the synthesis and discovery studies and the
  ten-million-task trial. None was rerun.
- The research controller reads the mag-grav judge's price, so its accounting moves with
  it. Its own charges were not fitted again.
- CI builds AXIOM-GTC at a commit without the roll-back call. The tests pass there, with
  the one test of the call skipped, but the prices describe an engine that has it. The pin
  has to move once that branch is pushed.

## Run

```bash
python -m scripts.calibrate --out runs/calibration/NAME.json --memory RUN/models/TAG
python -m axiom_loop.experiment launch OUT --arms self,frozen-hand --seeds 0,1 --minutes 18
python -m axiom_loop.experiment final OUT
python -m axiom_loop.equal_time OUT OUT-equal-time --tests 100
```

The second command is the registered experiment under the new prices. It takes 36 minutes
on two cores and has not been run.
