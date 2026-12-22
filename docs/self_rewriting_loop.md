# The self-rewriting loop (`axiom_loop.rsi`)

The first loop in this repo (`axiom_loop.loop`) improves model weights with a fixed procedure.
This one also rewrites the procedure, and adopts nothing without a statistical certificate.

## What the system is

| part | what it is | who may change it |
|---|---|---|
| weights | the shared NeoX model or the [memory model](memory.md) (initially blind search) | the loop, with a certificate |
| rules | per project: a `priority` formula (which candidate next), a `consult` formula (is a model call worth its cost here), and a switch (use the model at all) | the loop, with a certificate |
| genes | training steps and rate, how many practice tasks it invents, how often it makes them one step harder; also growing the model by a layer or wider MLPs | the loop, on development-task evidence (genes only shape future candidates) |
| judges, task generators, search engine, cost model, certificate tests, ledger | pinned by commit and file hash | nobody during a run |

A rule is a formula of at most 7 nodes over six facts about a partial answer (its log-probability
so far `L`, its last step `l`, depth `d`, open slots `o`, the uncertainty of the last choice `H`,
its log-probability under no knowledge `U`) and the constants 1 and 2, with `+ - * / min max`.
For example `L - (2 * (2 * o))` tries complete answers early, and `1 - d` asks the model only at
the first step. The language cannot name a judge, an answer, a test set or the ledger, so a
rewrite can change how the loop searches and never how it is graded. Every rewrite is short
enough to read.

NeoX writes these rules itself. They are one more token family in its vocabulary, so it
proposes them with the same formula-writing it uses for mag-grav laws. Rules that beat the
current one on development tasks become its training examples for this family.

## Equal compute

The original engine charged steps in ticks, modelled microseconds calibrated on the original machine
(`scripts/calibrate.py`, R² = 0.998 against wall-clock over 432 searches): taking a candidate
from the queue, expanding it, a judge call, and above all a model call (140 + 100 per token for
the starting model, more for a grown one). A task has a fixed budget (60 ms for the program
tasks, 120 ms for mag-grav). All comparisons are at equal budget. A model call here costs as
much as 50 to 100 blind candidates, so a model has to earn its calls.

When a rule decides not to ask the model at some step, the search falls back on the model's
"bag" answer for the task (which tokens the answer contains, regardless of position), fetched
once with a single call.

The current engine enforces the budget before each operation and shares repeated expansion
calculations. The original timing fit above is historical, and with those prices the current
engine charged blind search about five times its measured time. **This branch is lineage 2: the
prices were fitted again**, a model call is charged for the tokens it has to run, and every kind
of search is within about 30% of one tick per microsecond. The numbers in this document were made
with the earlier prices. See [lineage 2](lineage2.md).

## One generation

1. Search fresh tasks with the current system. Judge-accepted answers become training data.
   Each judge is audited against the hidden answers as this happens (the model never sees
   which answers were wrong); a judge whose measured wrong-accept rate is confidently above
   10% is no longer learned from.
2. Invent practice tasks: sample answers from the token frequencies of the loop's own verified
   answers, make some one step harder, run them through the project's executor, and keep the
   ones the project's judge accepts. No hidden answer is read.
3. Train a child from the newest model. Every third generation also train a second child under
   one edited gene or grown (growth leaves every output unchanged at the moment it happens).
4. The child proposes rules for its own use: samples from the model itself, next to random
   rules, random edits and every small systematic step from the current rule as controls. Each
   proposal is scored by replay on 12 fresh development tasks per project.
5. Screening on the development tasks: is the candidate system promising against the current
   one, and is the edited child better than the plain one?
6. A promising candidate gets one certificate attempt against the current system.
7. The system changes only if the attempt succeeds (or, with `--approval human`, when a person
   then approves it with `python -m axiom_loop.approve`).

## Certificates

The statistical guarantee assumes nonpositive conditional expected savings under the
null for each successive bet. Fresh task keys alone cannot establish that assumption.
The procedure does not guarantee improvement for arbitrary task distributions.

A certificate attempt compares candidate and current system on fresh tasks that this run has
never drawn before for any purpose. Each task gives a saving in [-1, 1]: the compute the
candidate saved, as a fraction of the task's budget (an unsolved task costs the whole budget,
so solving more and solving faster both count, in proportion). The evidence is a betting
product over these savings that is valid at any stopping time, so an attempt samples in batches
of 40 tasks until it succeeds, looks futile, or reaches 480 tasks.

All attempts in a run share one error budget: the k-th attempt gets level 0.05 / (k (k + 1)),
and these levels sum to 0.05. So the chance that a run ever adopts a change that is not an
improvement in mean compute cost is at most 5%, however long it runs. A project that gets
significantly worse vetoes. `tests/test_cert.py` checks the guarantee by simulation with
peeking after every single task.

This is the Statistical Gödel Machine recipe (Wu et al., 2025, arXiv:2510.10232): a Gödel
machine demands a proof before it rewrites itself; here the proof is replaced by a statistical
certificate and a global error budget.

## Running it

```
python -m axiom_loop.rsi --workdir runs/x --arm self --minutes 20
python -m axiom_loop.rsi --workdir runs/x --resume --minutes 20          # continues exactly where it stopped
python -m axiom_loop.recover runs/x --by NAME                           # first, if it died inside a generation
python -m axiom_loop.rsi --workdir runs/y --arm frozen --rules '{"nnps": {"consult": ["-", "1", "d"]}}' --minutes 20
python -m axiom_loop.rsi --workdir runs/z --approval human --minutes 20  # certified systems wait for a person
python -m axiom_loop.approve runs/z --list
python -m axiom_loop.approve runs/z g4 --by NAME
```

The review file for a pending system (`runs/z/review/g4.md`) shows the rules before and after
as formulas, the gene changes and the certificate numbers.

## Scoring by the stopwatch

Ticks are a model of time, not time, and since the engine was made faster the model is uneven.
The prices were fitted to the engine that ran the registered experiment, and for that engine
ticks stayed within 20% of real time for every system, blind search included. The engine has
since learned to reuse the ordered list of next tokens between states (commit 584a57b), which
makes an expansion without a fresh model answer about ten times faster. The prices were not
changed. Measured on fresh tasks at the nominal budgets, today's engine charges blind search
6 to 10 ticks per microsecond and a model-guided search about 1
(`runs/exp1-equal-time/preregistration-s*.json`). At equal ticks blind search now gets a sixth
to a tenth of the real time, so a comparison in ticks made with today's engine favours the
model. The experiment's own tick comparisons were made before that change and were fair by
the stopwatch at the time.

```
python -m axiom_loop.equal_time runs/exp1 runs/exp1-equal-time --tests 100
```

rescores the systems of a finished experiment by the stopwatch, all on today's engine. Every
system gets the same real time per fresh task, 60 ms for program tasks and 120 ms for mag-grav tasks, and a task
counts as solved only if its answer came within that time. Ticks only cap a single search:
the cap starts at 1.25 times the system's measured rate and doubles until the task is solved,
the time is used up or the candidates run out. The plan, with every system's rules and first
cap, is written before the test tasks are drawn. The plain enumerator is `experiment.tight`:
shortest-first generate and test, outside the engine, with no model. Paired comparisons are
exact two-sided McNemar tests.

Solved of 400 fresh tasks (two seeds, 100 program tasks and 100 mag-grav tasks each):

| system | programs | mag-grav | total |
|---|---:|---:|---:|
| same loop, hand-written rules | 148 | 176 | 324 |
| self-rewriting loop | 138 | 166 | 304 |
| plain enumerator: no engine, no model | 137 | 154 | 291 |
| blind search, its best rule | 125 | 118 | 243 |
| starting design (model at every step), prompt reused | 99 | 94 | 193 |
| blind search, starting rule | 113 | 56 | 169 |
| starting design (model at every step) | 77 | 34 | 111 |

Paired, of 200 tasks per seed:

| comparison | seed 0 | p | seed 1 | p |
|---|---|---:|---|---:|
| self-rewriting against blind, best rule (registered) | 150 : 120 | 1.4e-6 | 154 : 123 | 1.5e-5 |
| self-rewriting against plain enumerator (registered) | 150 : 146 | 0.60 | 154 : 145 | 0.11 |
| hand-written rules against plain enumerator | 163 : 146 | 0.0015 | 161 : 145 | 0.0025 |
| hand-written rules against blind, best rule | 163 : 120 | 7e-11 | 161 : 123 | 1.6e-9 |
| starting design, prompt reused or not | 92 : 50 | 5e-13 | 101 : 61 | 2e-12 |
| starting design with reuse against blind, best rule | 92 : 120 | 1.3e-4 | 101 : 123 | 0.0071 |
| self-rewriting, prompt reused or not | 147 : 150 | 0.45 | 158 : 154 | 0.12 |

What this says:

- With hand-written rules the model earns its cost by the stopwatch. That system beats the
  plain enumerator, the best baseline without a model, in both seeds. The comparison was not
  one of the two registered ones; it holds after dividing 5% by the eight comparisons made.
- The self-rewriting loop does not. It ties with the plain enumerator and stays behind the
  hand-written rules, as in the registered experiment.
- The engine's blind search is a weak baseline. The plain enumerator solves 291 where the
  engine's blind search with its best rule solves 243, so a result "against blind search"
  overstates what the model adds. The registered experiment already reported the plain
  enumerator level with its systems (153 and 160 of 200 against 157 and 155).
- The faster engine did not change the picture between the self-rewriting system and blind
  search with its best rule: 157 and 155 against 131 and 130 in the registered experiment,
  150 and 154 against 120 and 123 at equal real time on today's engine, on other tasks. The
  certified rules ask the model about 1.5 times per task, so that system is mostly blind
  search too and became faster with it.
- Reusing the cached prompt nearly doubles what the starting design solves, and that design
  still loses to blind search. The rules the loop certified ask the model about 1.5 times per
  task, so they have almost nothing to reuse.

One machine, two seeds, 100 tasks per project and seed. A search is not interrupted by the
clock, so a system can spend more than its allowance on a task it then fails.

## Practice on one project, tested on the other

```
python -m axiom_loop.transfer runs/transfer-s1 --examples 3000 --steps 1500 --seed 1
```

Four models start from the same weights. One is left untrained, one practises on program
tasks only, one on mag-grav tasks only, one on both. All then search fresh tasks under the
starting rules, which ask the model at every step, with the loop's budgets and prices. Each
comparison is one of the loop's certificates, and all tests of a run share one 5% error
budget. The plan is written before any test task is drawn.

The baseline is a guide that knows nothing and is charged like a model: every allowed token
equally likely. An untrained model is not a fair baseline, because its random preferences
mislead the search.

| test (seed 1) | paired tasks | solved | task budgets saved | outcome |
|---|---:|---|---:|---|
| transfer to mag-grav: practised on programs only, against the uniform guide | 80 | 0 : 3 | -0.2 | not certified, stopped as futile |
| transfer to programs: practised on mag-grav only, against the uniform guide | 240 | 35 : 35 | +2.5 | not certified, stopped as futile |
| control on programs: practised on programs, against the uniform guide | 80 | 18 : 12 | +12.8 | certified |
| control on mag-grav: practised on mag-grav, against the uniform guide | 80 | 27 : 3 | +13.2 | certified |
| both projects against own project only, programs | 80 | 12 : 18 | -3.1 | not certified, stopped as futile |
| both projects against own project only, mag-grav | 80 | 20 : 24 | -3.6 | not certified, stopped as futile |
| untrained model against the uniform guide, programs | 80 | 0 : 15 | -2.1 | not certified, stopped as futile |
| untrained model against the uniform guide, mag-grav | 80 | 0 : 0 | 0.0 | not certified, stopped as futile |

Both controls were certified, so the test can see learning when it is there: practice on a
project's own tasks saved about 16% of a budget per task. Across projects it found nothing.
The estimates are -0.3% of a budget per task in one direction and +1% in the other, and
adding the other project's practice to a model's own did not help it either. A futility stop
is not proof of no effect; an effect of a percent or so is not excluded by 80 to 240 tasks.

The first run (`runs/transfer-s0`) compared against the untrained model and is kept as a
warning. Practice on mag-grav alone then appeared to solve 38 program tasks against 0. The
uniform guide solves 42 of the same 240 tasks (`uniform_control.json`): the apparent transfer
was the untrained model being worse than no model. Its plan file, and that of the second run,
hold a `NaN` for the untrained model's training loss, which strict JSON readers reject; the
code now writes `null`.

## What is borrowed and what is specific to this loop

Borrowed: certificates with a global error budget (Statistical Gödel Machine), practice tasks
(DreamCoder's fantasies), training on verified search results (expert iteration, STaR), growing
a network without changing its function (Net2Net), the archive option of the first loop
(Darwin Gödel Machine).

Specific here: the loop's own procedure is written in a small formula language the model itself
writes in and that cannot touch the grading; every comparison charges the model's own compute;
judges are measured rather than trusted; and no task is ever used twice.

## Limits

- The rule language, the gene menu and the proposal sources are designed by a person; the loop
  chooses within them. Open-ended self-modification needs a model that can write code.
- The evidence so far is three seeds of 12 to 18 minutes on one machine, 100 test tasks per project.
- The tasks are synthetic and small: plain enumeration nearly exhausts them within the budget
  (see the results in the README).
- Ticks are calibrated to this machine and to the engine that ran the registered experiment.
  Today's engine runs blind search several times faster than its price says (see "Scoring by
  the stopwatch").
- APEDP-X is not in this loop: its judge takes seconds per call and has no cost model here. It
  stays in the first loop, with the replication key.
- Genes move on development-task evidence without a certificate, because they only shape future
  candidates. In the runs so far no gene edit or growth step passed even that screen.
- A certificate is about mean compute cost on tasks from the generator. It says nothing about
  tasks from anywhere else.
