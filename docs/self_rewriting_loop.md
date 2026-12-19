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
calculations. The original timing fit above is historical. On the current engine blind search is
charged about five times its measured time while model-guided search is charged about right, so a
certificate against a blind system is a statement about ticks, not about time. See
[what a tick buys now](memory.md#what-a-tick-buys-now).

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
- Ticks are calibrated to this machine and this Python implementation.
- APEDP-X is not in this loop: its judge takes seconds per call and has no cost model here. It
  stays in the first loop, with the replication key.
- Genes move on development-task evidence without a certificate, because they only shape future
  candidates. In the runs so far no gene edit or growth step passed even that screen.
- A certificate is about mean compute cost on tasks from the generator. It says nothing about
  tasks from anywhere else.
