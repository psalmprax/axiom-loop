# axiom-loop

Two self-improvement loops learn from project verifiers. Both support the shared NeoX model
run by [axiom-gtc](https://github.com/psalmprax/axiom-gtc). The self-rewriting loop also
supports a small CPU memory model that learns from verified examples.

| | `axiom_loop.rsi` (self-rewriting loop) | `axiom_loop.loop` (first loop) |
|---|---|---|
| improves | model weights **and its own search procedure and training recipe** | model weights |
| projects | non-neural-program-search, mag-grav (exact judges) | those two and APEDP-X |
| compares at | equal compute, the model's own calls included | equal number of candidates |
| adopts a change when | an anytime-valid certificate on never-reused tasks says so; all certificates share one 5% error budget | a sign test on a frozen holdout passes |
| details | [docs/self_rewriting_loop.md](docs/self_rewriting_loop.md), results below | second half of this file |

**This branch is [lineage 2](docs/lineage2.md): the engine's prices were fitted again to the
stopwatch.** Blind search was charged 5 to 10 ticks per microsecond and is now charged 0.7 to
1.0; a model call is charged for the tokens it has to run. Every result below was made with the
earlier prices and none was rerun, except one short run described on that page.

Judges are always the projects' own code, imported from checkouts pinned by commit and file hash:

| Project | Task the model gets | Judge |
|---|---|---|
| non-neural-program-search | 15 discrete I/O features of a list-processing task | the project's DSL executor |
| mag-grav (OMEGA) | scale-free fingerprint of exact rational observations | the project's `propose` interval rule and `replay` held-out rule, in exact `Fraction` arithmetic |
| APEDP-X | statistical fingerprint of noisy rows y = f(a, b) | `main_search.discover`, plus a replication check on fresh measurements |

## Cross-project verified research pilot

[2027-01-01 NEXUS integration](docs/NEXUS-INTEGRATION-20270101.md) reconciles the research branch with the later stage implementation without rewriting history. The [R6 QEC optimizer](research/nexus-qec/README.md), [R8 circuit-model certificates](research/nexus-qec/r8/README.md), [R14 modeled hardware co-design](research/nexus-qec/r14/README.md), [VQC V4](research/nexus-vqc/v4/README.md) and [native NEXUS-QOS 0.2](research/nexus-os/v02/README.md) retain separate, bounded evidence contracts. They do not represent unrestricted state-vector simulation, general quantum advantage, or measured hardware reliability.

[AXIOM-NEXUS R2](docs/nexus_r2/README.md) extends the linked research workflow with semantic deduplication, exact nonoverlapping search partitions, verified geometry improvements, a tested 887Q terminal component, guarded learned feedback, synthetic STEM transfer and signed evidence custody.

[AXIOM-NEXUS R1](docs/nexus_r1/README.md) is a bounded five-repository integration runner: a strict mathematical contract, transactional work/evidence ledger, finite geometry transfers, and independent quantum and non-quantum pipelines. It does not replace existing benchmarks, claim a full 887Q decoder, or train model weights on held-out evidence.


[AXIOM-LOOP × AXIOM-GTC × AXIOM-Q](docs/CROSS_VERIFIED_RESEARCH_WORKFLOW.md): bounded shared experiment ledger with independent proof and circuit gates, pinned APEDP certificate checks, and explicit holdout confirmation. Research only; no default or competition promotion.

## Long-program research

The [R1–R32 investigation](docs/investigation.md) compares seven strategies on
120 new long programs. All passed the same single task under 69 hidden checks.
On a separate short-program test, one carefully chosen teacher response raised
success from 148/200 with a random query to 178/200. The report also covers
online memory writes, verified corrections and exact formula compression.

The [original research programme](docs/research-programme.md) starts with
a [paired study of 150 new programs](docs/landmarks.md). With four correct
intermediate checkpoints supplied by a teacher, 49 programs passed all 69
hidden checks. The unassisted solver passed none on this draw. Predicting
those checkpoints from the visible examples remains open.

[Where the search loses the right path](docs/source-path.md) (23 December 2026, 150 new programs): the right intermediate state is almost always
ranked out within the first five operations. Keeping it raises strict passes from 1 to 48; ten times the computing raises them to 3.

[Pre-training, post-training and reinforcement learning](docs/training.md): research, a pilot and a registered GPU test, repeated on a second
service. Post-training did not beat an untrained search with five times the steps, and RL did not beat post-training. Pre-training alone did best in all
six repeats (36 of 600 programs against 26), a lead that needs its own test.

## Ten-million-task trial

[What was run and what the numbers measure](docs/discovery.md). The experimental
solver passed **9,953,313 of 10,000,000** synthetic cases on the five-input hidden
check. [Controls](runs/discovery/controls.json) on the same archives say what that
number is made of:

- **The equation half is a table lookup.** The task space holds 2,096 expressions
  of up to nine nodes. The solver tabulates all of them and looks each task up.
  The five million tasks have 1,864 distinct answers and otherwise differ only by
  a random multiplier.
- **The program half is mostly search.** On the first 100,000 program tasks the
  native search with an empty ranked list passes 98,755. The ranked list raises
  that to 99,098 and cuts the counted work 3.4×. The list is ranked from one
  million labelled samples of the task generator's own hidden programs and holds
  every program of up to three operations. 98.6% of the five million test tasks
  ask for a function that is already in it.
- **The hidden check is short.** Re-scored on 200 inputs as well as the five,
  4,921,554 of the 4,953,429 program passes remain: 98.43% instead of 99.07%.

A separate 100-round campaign solved 72.10% of tasks whose program token sequence
was withheld. 2,457 of those 3,000 tasks ask for a function the teaching data
already held under another spelling. On the other 543 no answer survives the
200-input check, and none can: the campaign only returns programs it was taught.
Long tasks remain the open problem: 4 of 50 programs with 25 planted operations,
none of 24 with 50 or 100, 47 of 50 equations with 31 nodes and 3 of 12 with 63.

Read the trial as fast, verified lookup and search on two small generators. The
controls give no evidence of finding functions that were neither taught nor
tabulated.

[External memory for program search](docs/adviser.md) compares the original
tree with exact lookup, a fast-weight network and the same network after
reviewing early practice. Try `--mode tree --advice fast --limit 16` for
a small candidate budget. The default order and promotion rules are unchanged.

## Experimental synthesis and million-task results

[Run the new solvers and audit the results](docs/synthesis.md). The revised system
passed 995,114 of 1,000,000 synthetic tasks, split equally between short programs
and small equations. With the same 128-candidate cap, a learned decision tree
improved from 55.10% to 84.84% over five rounds on a separate program test.
On harder draws it remains difficult to identify long programs from five examples.
All synthesis modes are opt-in and leave the promotion ledger alone.

## Optional second pass for difficult tasks

[Deep search](docs/deep.md) retries unsolved tasks with a compiled list-program
search and a rational expression index. On the original 10,000 synthetic tasks,
it recovered **321 additional hidden passes**, bringing the total to **9,899**.
It uses extra computation outside the original cost certificate. Earlier
controller checkpoints and the default solver remain unchanged.

## Research controller

The optional [research controller](docs/research.md) starts from a promoted memory
snapshot. On 10,000 fresh synthetic tasks, ten continuations passed **9,578 hidden
checks** against **8,556** for their shared generation-16 parent. The controller adds
backward search on visible examples and an indexed catalogue of rational expressions.
Its modeled search cost fell 60.08%. The test does not measure end-to-end speed.
Only one of 40 uniformly sampled long programs passed the separate stress test.
Nearly all of the gain comes from the added search and catalogue: the controller
as initialized, before its first update, already scores 95.69% on the same tasks
against 95.78% after its 100 updates ([control](docs/research.md#how-much-did-the-updates-add)).

[Run the experiment or load a checkpoint](docs/research.md#run-it) ·
[Paired results](runs/research-g16/summary.json) · [Stress probes](runs/research-g16/stress.json)

## Representation tools

[Twenty roadmap workstreams as small checked tools](docs/representation.md):
conserved quantities, symmetries, collective coordinates, momentum and energy
accounts, cheaper forms of matrices, and equality of computations. Each change of
description is proposed by one method and accepted only after another has checked
it, and each result says how strong the check was. The package is opt-in and
separate from both loops.

Against the roadmap's targets: all **23 of 23** known invariants of 13 textbook
systems were recovered and proved, and merging equivalent list programs evaluated
**54.5% fewer** candidates at four operations with the same program returned. A
period law fitted on four planets predicts five more bodies within **1.3%**, and
measured electron speeds fit the relativistic law and reject the classical one;
both laws were already known.

The speed target is reached by not running the same tokens twice: with the
engine's cached prompt reused, a search that asks the model at every step runs
**5.4 times** faster with bit-identical results. That needs a roll-back call
that is on a local AXIOM-GTC branch, and it gives 1.05x under the rules the loop
certified for itself, which ask the model 1.5 times per task. No tensor form
(low rank, 8-bit weights) reaches the target on the trained checkpoint.

Two targets are **not met**, and they are now judged by the self-rewriting loop
instead of a constructed benchmark. Practice on one project does not lower
search cost on the other. The self-rewriting arm is not cheaper than hand-written
rules and ties with a plain enumerator at equal real time. Nothing in the package
gives a route to lift; its physics checks say why.

[Results](runs/representation/acceptance.json) ·
[What each workstream became and what is not claimed](docs/representation.md)

## Try the memory model

On the [seed 17 CPU comparison](docs/memory.md), the memory loop solved **179 of 200**
fresh tasks and passed **176** hidden checks. The NeoX loop solved **140** and passed
**138**. Both had three minutes to earn promotions. These are synthetic tasks from one
training seed. NeoX remains the default.

On Linux with Python 3.12 and a C++17 compiler, start from the repository root in a fresh virtual environment.
The test script fetches the two pinned project judges into `.test-projects`.

```bash
python -m pip install numpy scipy sympy pytest
bash scripts/test_projects.sh --memory
export AXIOM_LOOP_NNPS="$PWD/.test-projects/non-neural-program-search"
export AXIOM_LOOP_MAGGRAV="$PWD/.test-projects/mag-grav"
python -m axiom_loop.rsi --backend memory --workdir runs/demo --generations 3 --seed 17
echo '{"ins":[[3,1,3],[2,5,-1,0],[4,4,0,1]],"outs":[[3,1,3],[0,-1,5,2],[1,0,4,4]]}' |
  python -m axiom_loop.solve runs/demo nnps
```

[How retrieval, budgets, evaluation and restart checks work](docs/memory.md) ·
[Full experiment output](runs/memory-s17/results.json)

## Original NeoX experiments

Full description: [docs/self_rewriting_loop.md](docs/self_rewriting_loop.md).

The plan (question, metric, test) was written to `runs/exp*/preregistration.json` before the runs
started. Every arm ran for the same wall-clock time on one CPU core; the system an arm had
certified by the deadline was then scored on 100 fresh program tasks and 100 fresh mag-grav
tasks that no arm of that seed had seen, at the same compute budget per task (60 ms and 120 ms).

Solved, program tasks + mag-grav tasks:

| system | seed 0 (18 min) | seed 1 (18 min) | seed 2 (12 min) |
|---|---|---|---|
| **self-rewriting loop** | 72 + 85 | 77 + 78 | 73 + 79 |
| same loop, rules fixed at a hand-written design | 73 + 85 | 80 + 78 | not run |
| same loop, rules fixed at the starting design | not run | not run | 44 + 29 |
| blind search, starting rule | 44 + 21 | 47 + 21 | 44 + 29 |
| blind search, its best rule | 56 + 75 | 56 + 74 | 59 + 82 |
| tight enumerator (no search-engine overhead), equal real time | 77 + 76 | 85 + 75 | 79 + 82 |
| NNPS project's own MLP proposer (program tasks only; not in the plan) | 93 | 99 | 96 |

Pre-registered test (mean compute cost per task, self-rewriting loop against each control, paired
sign-flip test on the 200 tasks; "budgets saved" is the total saving in units of one task's budget):

| against | budgets saved | p |
|---|---|---|
| same loop, starting design (seed 2) | +61.8 | < 0.0001 |
| blind, best rule (seeds 0, 1, 2) | +20.7, +19.2, +13.2 | < 0.0001 each |
| same loop, hand-written design (seeds 0, 1) | -4.9, -4.2 | 0.95, 0.98 |

### Reading the numbers

1. **It does rewrite its own procedure, and the rewrites are real.** All three runs started from
   the same poor procedure (best-first by probability, ask the model at every step), which at
   equal compute is far worse than blind search. Within the first generation (1.6 minutes) each
   run had rewritten its search order to rules like `L - (2 * (2 * o))` (test complete answers
   early) and stopped asking the model at every step: for each project it either switched the
   young model off or cut it to a few calls per task. By the end every run used the model in
   both projects, asking it only at the start of a task or along its most likely answers
   (`U + 2`, `L + 2`), or once for the "bag" answer. Every one of these changes carries a
   certificate on fresh tasks. Certified systems over time, seed 0: start 44 + 21; minute 1.6:
   56 + 75; minute 5.5: 71 + 75; minute 10.6: 72 + 85.
2. **Without the rewriting, the same loop goes nowhere.** Fixed at the starting procedure, the
   loop trained 22 models in 12 minutes and none was ever promising enough to test: it ended
   where it started (44 + 29).
3. **It does not beat a good hand-written procedure.** Given the rules I would write by hand, the
   fixed loop ended slightly ahead in both seeds (by about 2% of a task's budget per task): it spent no
   time searching for rules and so trained 33-34 models where the self-rewriting loop trained
   18. The self-rewriting loop found essentially that same design on its own; it did not find a
   better one.
4. **The model learned to propose rules for itself.** From generation 2 on, rules sampled from
   the model beat the current rule on development tasks 15% of the time (106 of 708), random
   rules 6% (30 of 539), random edits 7% (36 of 483), and the exhaustive small-step neighbourhood
   15% (245 of 1597). Model against random: Fisher exact p = 1.7e-5 (seeds 0-1) and 3.1e-4
   (seed 2). Part of this is repetition: once the model knows a rule that works, it proposes it
   again each generation until it is certified.
5. **At this task size the learned model is not worth its cost.** A plain generate-and-test
   loop with a stopwatch solves as many tasks in the same real time as either learned system
   (153, 160, 161 of 200 against 157, 155, 152). Inside the same search engine the model's
   guidance is worth 13-21 task budgets over blind search, while the engine's own overhead
   costs blind search 20-30 solved tasks against the tight loop. And on the program tasks the NNPS project's own MLP proposer, trained
   the project's way on 20,000 labelled tasks in about a minute, solves 93-99 of 100 at the
   same budget, against 72-77 for this loop. It gets labels the loop never sees, and one of
   its calls costs 32 microseconds where one NeoX call costs about 1,900.
6. **Most of what the model solves it has seen before.** Test prompts that were already in the
   training pool: 81% solved (program tasks), 90% (mag-grav). New prompts: 34% and 28%.
7. **The other self-edits did nothing here.** 16 gene edits or growth steps were tried across
   the three runs (learning rate, steps, practice-task count and stretch, one more layer); none
   passed its development screen.

So the mechanics of self-rewriting work and are certified, but the pay-off is "recovers a sensible
design from a bad one", not "exceeds what a person would write". What limits it here is the model,
not the loop: a NeoX call is too expensive for tasks a 60 ms enumeration nearly exhausts. The two
changes most likely to matter are cheaper guidance (a rewind call in axiom-gtc so a search step
costs one token instead of the whole prompt, or letting the loop train the NNPS project's cheap
proposers as its model) and harder tasks (longer programs, where enumeration cannot keep up).

### Rescored by the stopwatch, and a transfer test

The numbers above were made with the engine of that time, for which ticks stayed within 20% of
real time. The engine has since become about ten times faster at expansions that need no fresh
model answer, at unchanged prices, so today it charges blind search 6 to 10 times more per
microsecond than model-guided search. [The systems of seeds 0 and 1 were therefore rescored at
equal real time on today's engine](docs/self_rewriting_loop.md#scoring-by-the-stopwatch),
on 400 fresh tasks (`python -m axiom_loop.equal_time`). Solved: hand-written rules **324**,
self-rewriting loop **304**, a plain enumerator without engine or model **291**, blind search
with its best rule **243**, the starting design **111** and with the cached prompt reused **193**.

- With hand-written rules the model earns its cost by the stopwatch: 163 against 146 and 161
  against 145 over the plain enumerator (p = 0.0015 and 0.0025). This comparison was not one
  of the two registered ones.
- The self-rewriting loop does not: 150 against 146 and 154 against 145 (p = 0.60 and 0.11).
- Results "against blind search" overstate the model, because the plain enumerator beats the
  engine's blind search by 48 tasks.
- Any comparison in ticks made with today's engine favours the model until the prices are
  fitted again.

[A second experiment](docs/self_rewriting_loop.md#practice-on-one-project-tested-on-the-other)
asked whether practice on one project lowers search cost on the other
(`python -m axiom_loop.transfer`). It does not: against a guide that knows nothing, practice on
the other project solved 0 against 3 and 35 against 35 fresh tasks, while practice on a
project's own tasks was certified in both projects (18 against 12, 27 against 3).

Other facts from the runs:
- Generations completed: self-rewriting 18, 18, 12; hand-written design 34, 33; starting design 22.
- Certificate attempts / certified: self-rewriting 10/3, 8/4, 6/3; hand-written 6/3, 7/3; starting 0/0.
- Judge audit during the runs (against hidden answers, never shown to the model): program
  tasks 77 wrong of 7,801 accepted answers (1.0%), mag-grav 2 of 9,967 (0.02%).
- Modelled compute tracked real time within about 20% for systems scored with cold caches
  (e.g. seed 0: 6.6 s modelled, 7.1 s real for the self-rewriting system).
- Two earlier launches were stopped (after 5 and 14 minutes, before any final scoring) to fix the
  certificate design; their ledgers are in `runs/exp1-aborted-*` and the reasons are in the plan file.
  A one-minute toy dry run of the scoring code shared the machine with the seed-1 pair.
- Reproduce: `python -m axiom_loop.experiment launch OUT --arms self,frozen-hand --seeds 0,1 --minutes 18`,
  then `final OUT`, `mlp OUT`, and `python scripts/report.py OUT`.

## APEDP-X judge audit

`python -m axiom_loop.audit apedp` judges planted-truth tasks twice, once with the true formula
structure among the proposals and once without, and compares every confirmed law with the truth
in units of the measurement noise. Two audits (48 tasks, 96 judgements): 66 laws confirmed, 63
right to within the noise (wrong-confirmation rate 4.5%, 95% interval 0.9% to 12.7%). The three
wrong ones were close fits (about one noise unit off inside the data range).

A second key now guards the first loop's training data: a confirmed law must also predict 800
fresh measurements to within the noise, with the noise estimated by measuring those rows twice
(no access to the truth). It rejects the 3 wrong laws and none of the 63 right ones. Its
settings were fixed after the first audit; the second audit had no wrong law to catch.

# The first loop (`axiom_loop.loop`)

## The loop

```
incumbent = the projects' own non-neural search (uniform proposals)
repeat:
    check pins (commit + file hashes), holdout seals, ledger chain
    fresh training tasks per project (any that equal a holdout task are dropped)
    incumbent searches them; only judge-accepted solutions become training data
    candidate = incumbent trained on all verified data (torch, CPU)
    candidate and incumbent run on the frozen holdouts (axiom-gtc NativeNeoX)
    promote iff pooled one-sided sign test p <= 0.05 and no project is
        significantly worse (same test, other direction)
    every step is appended to a hash-chained ledger
```

What the loop can change: model weights and its own training set. What it
cannot: the judges (pinned, re-hashed before every collection and evaluation),
the holdouts (sealed), the gate and the ledger (code outside the loop).

## Self-improvement options

**Archive (`--archive`, Darwin Gödel Machine style).** Every child model stays
in an archive as a possible parent. Each iteration draws a parent with weight
`sigmoid(10 * (score - median score)) / (1 + children)`, score being the mean
solved fraction on the holdouts, so strong models are favoured, much-used
parents are discounted and no model is ever ruled out (a weaker one that opened
a new direction can still be built on). The uniform baseline stays in the
archive as a restart point. Without `--archive` the parent is always the
incumbent. Either way the incumbent changes only through the gate.

**Human sign-off (`--approval human`).** A child that passes the gate is
written to the ledger as `pending`, with a review packet in
`runs/<run>/review/<tag>.md`: per-project wins, losses and p-values, and the
holdout tasks it won and lost with its answers and whether each answer is
wrong per the hidden truth. Nothing is promoted until a person runs

```
python -m axiom_loop.approve runs/<run> --list
python -m axiom_loop.approve runs/<run> cand-3 --by NAME [--reject] [--note TEXT]
```

An approval is refused if the weights on disk differ from the gated model, or
if another model was promoted after the candidate was gated (re-gate first).
The incumbent is read from the ledger, so a running loop picks up an approval
at its next iteration; ledger appends are file-locked for this.

**Operator card and harness pin.** The first ledger records state what the
run may change (weights, its verified training set) and what it may not
(project verifiers, holdouts, gate, ledger, adapters). The loop's own judging
code is hash-pinned at start and re-checked every iteration, alongside the
project verifiers.

## The model

A GPT-NeoX built from scratch (128 wide, 4 layers, 192-token vocabulary shared
by all three projects: ASCII prompt characters, each project's answer tokens,
and the tokens the self-rewriting loop writes its own rules in). Training is torch autograd on CPU. In the first loop, every learned proposal during search and
every served reply is computed by axiom-gtc's native NeoX engine
(`NativeNeoX`), at FP32 by default; `tests/test_model_serve.py` checks it
against torch.

Search is grammar-masked best-first: the model orders the candidates, the
grammar keeps every candidate legal, and 2% uniform smoothing keeps every
legal candidate reachable, so a bad model makes search slower, never
incomplete.

## Served arm

`python -m axiom_loop.serve runs/<run>/models/<tag>` serves the model on
127.0.0.1 as an OpenAI-compatible `/v1/chat/completions` endpoint. The user
message is `<domain>: <prompt>`; the reply is a JSON list of grammar-valid
answers, most likely first. `serve.Client` gives identical answers in-process
or over HTTP, so an agent can switch to a real instruct model behind the same
API without code changes. Plain http is refused for anything but this machine.
APEDP-X's own LLM client (https-only for API keys) is not touched.

## Running

```
export AXIOM_GTC_SRC=/path/to/axiom-gtc/src AXIOM_GTC_LIB=/path/to/libaxiom_gtc_native.so
export AXIOM_LOOP_NNPS=... AXIOM_LOOP_MAGGRAV=... AXIOM_LOOP_APEDP=...
python -m pytest                       # ~2 min
python -m axiom_loop.loop --workdir runs/r1 --iterations 4 [--archive] [--approval human]
```

APEDP-X needs `pint`, `sympy`, `scipy`, `pandas`. Each checkout must be clean
in the pinned files (the pin refuses uncommitted changes).

## Known limits

- The served model is the same small model; it answers in each project's task
  format, not free text. A real instruct model needs its weights and more RAM.
- APEDP-X counts a solution only when its contest confirms the model's
  formula and the confirmed law then predicts fresh measurements (see "APEDP-X
  judge audit"). A law the project's first pass settles on its own gives the
  model no credit and no training data.
- This first loop compares at an equal number of candidates and ignores what a
  model call costs. At equal compute its "ask the model at every step" search
  loses to blind search; the self-rewriting loop measures and fixes that.
- The search code of this first loop is fixed; it improves weights only.
- Prefix reuse: `NativeNeoX` has no public rewind, so each expansion re-runs
  its prompt (cached per prefix). A rewind call in axiom-gtc would cut that cost.

## First run (runs/r2, 3 iterations, ~18 min on 2 CPU cores)

Gate decisions (frozen holdouts: 60 NNPS, 50 mag-grav, 30 APEDP-X tasks;
solved = accepted by the project's judge):

| | NNPS solved | mag solved (mean candidates) | APEDP verified / correct |
|---|---|---|---|
| uniform search (start) | 25 | 32 (431) | 1 / 1 |
| iter 1 candidate, promoted (p < 1e-9) | 34 | 41 (181) | 3 / 1 |
| iter 2 candidate, promoted (p = 0.016) | 37 | 41 (162) | 2 / 1 |
| iter 3 candidate, rejected (p = 0.10) | 41 | 40 (174) | 2 / 1 |

Final model vs uniform on fresh tasks no gate saw (`scripts/final_test.py`):
NNPS 54 vs 32 of 60 (53 paired wins, 0 losses), mag 41 vs 34 of 50 with mean
candidates 162 vs 406 (41 wins, 0 losses), APEDP 0 vs 0 of 30. NNPS varies a
lot between 60-task samples: on three more sets the model solved 37, 43, 45
against uniform's 25, 26, 33.

APEDP-X: no real gain. An earlier version of this file said all 6 APEDP
training examples were wrong laws. That check was too strict: it required a
correlation above 0.9999 with the true curve and ignored the measurement noise.
The planted-truth audit below shows APEDP-X's confirmations are right about
95% of the time. One `discover()` call raised `LinAlgError` inside
`contrast_confirmation.fit_candidate` on a model proposal; the adapter records
that as a judge error with no credit.

The same frozen holdout decides every gate, so repeated gates carry some
selection effect; the fresh-task check above is the unbiased number.

## Archive run (runs/r3-archive, 3 iterations, ~18 min)

Same seeds as runs/r2. Iterations 1 and 2 drew the incumbent as parent
(weights 1.0, then 0.79), so they match r2 exactly: cand-1 and cand-2 promoted.
Iteration 3 drew cand-1 (weight 0.29) rather than the incumbent cand-2 (0.59);
its child solved 41 of 60 NNPS holdout tasks (incumbent 37) but was not
significantly better pooled (p = 0.13) and was rejected. It stays in the
archive as a possible parent. Three iterations are too few to show whether the
archive helps; that needs longer runs.

### AXIOM-QDC: experimental problem-first quantum discovery compiler
The five-repository compiler can synthesize and redesign bounded signed Boolean
oracles and projected bilinear field arithmetic, with explicit space / gate /
depth objectives, borrowed-bit synthesis, topology routing and independent
exact replay. See [R1 architecture and measurements](docs/AXIOM_QDC_R1.md)
and [runnable example](docs/examples/qdc-problem.json). This is an experimental
research path, not a universal quantum compiler or replacement competition entry.

R2 adds bounded non-monomial quantum synthesis, exact Clifford+T amplitudes,
Pauli eigenphase specification and discovery, small QFTs, native CX topology
routing, arbitrary source-circuit redesign within the gate/width bounds, and
versioned `compile_architecture` / `export_architecture` APIs. See
[R2 implementation and evidence](docs/AXIOM_QDC_R2.md) and
[QFT example](docs/examples/qdc-unitary-problem.json).

### AXIOM-QDC R3
[Scalable certified quantum architecture discovery](docs/AXIOM_QDC_R3.md): mathematical-specification compilation, exact scalable structured equivalence, optional whole-ZX portfolio, measurement instruments, error-bounded rotations, graph-code search, and abstract fault-tolerant resource co-design. Includes real Qiskit/TKET/PyZX comparisons, replayable evidence, and negative DQI/RSI results. Research only.

### AXIOM-QDC R4
[Algebraic workspace virtualization and multi-engine architecture discovery](docs/AXIOM_QDC_R4.md): source-free nonlinear specifications, exact bounded mixed trace verification, four-engine portfolio, certified high-precision Pauli products, charged adaptive search, exact Pauli decoding and CPU fault benchmarks. Actual DQI local workspace reductions do not yet lower whole-decoder width.

### AXIOM-Q-ADELIC R1
[Source-grounded finite arithmetic representations and quantum discovery](docs/AXIOM_Q_ADELIC_R1.md): actual arithmetic-geometry/Frobenius source reconstruction, finite Witt/lattice/height models, verified GF4096 Frobenius fusion, low-width cyclotomic CRT contraction, compact legal-syndrome support recovery, definition synthesis, QEC and charged adaptation. No complete absolute shtuka, new 889-qubit decoder, or physical quantum hardware result.

### Exact virtual portfolio R4 (basis probabilities)

See [AXIOM Virtual Portfolio R4](docs/AXIOM_VIRTUAL_PORTFOLIO_R4.md) for proof-bound terminal monomial query transport, structural backend routing, reusable compiled sessions, batching and measured positive/negative controls. The original R3 entry point and benchmarks remain intact.

### Reversible circuit designer R5

See [AXIOM Reversible Designer R5](docs/AXIOM_REVERSIBLE_DESIGNER_R5.md) for blind finite Boolean-semantic synthesis, invariant coordinate discovery, independent full coherent-unitary certificates and sealed held-out evidence.

### Consolidated R5 research checkpoint

The sanitized public R5 checkpoint, its SHA-256 and stage-integration provenance are in [docs/evidence/checkpoints](docs/evidence/checkpoints/README.md). Optional standalone [joint phase/permutation compiler](research/r5-integrated/README.md) and [ideal photonic occupation geometry](research/r5-photon/README.md) remain separately executable research prototypes. To run the joint compiler tests from `research/r5-integrated`, include the LOOP repository root, matched APEDP repository root, SCIENTIA-X/GTC `src/` directories and LOOP `research/r5-independent` on `PYTHONPATH`. Photon tests need Python and NumPy only. These modules preserve the archive's original implementation and evidence; neither replaces the default simulator.

### AXIOM-NEXUS R3

[Cross-project verified representation and search](docs/nexus_r3/README.md):
domain-preserving rational equivalence, exact GF4096 tensor symmetry quotient,
lower-depth certified arithmetic, structural routing with independent holdouts,
expanded synthetic law discovery, threshold evidence custody and a privately
verified 887-qubit single-point locator component. No complete decoder or
competition promotion.
