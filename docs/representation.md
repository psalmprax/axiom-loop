# Representation tools: the roadmap's twenty workstreams

## Current acceptance evidence

See [the checked-in report](../runs/representation/acceptance.json) for the measured
verdicts. The g10-c0 results below are historical. The fresh benchmark builds a new
checkpoint on disjoint data. It has no promoted rules ledger, so no certified-rule
speedup can be inferred. The regeneration job now uses a rewind-capable GTC commit.
It requires bit-identical prefix probes and agreement on the search results, and
uploads its own report for review. The previous report remains identifiable by its
source fingerprint and model digest.

The roadmap asks one question in twenty forms: when do two different
mathematical descriptions say the same thing, and which one is cheaper to work
with? `axiom_loop/representation` answers it with small tools that share one
rule. A change of description is proposed by one method and accepted only after
a different method has checked it, and every result says how strong that check
was.

The package is opt-in and stands apart from the loop. No file that a sealed run
or a published archive pins was changed, and nothing here can promote a model.
Workstreams that the roadmap assigns to MAG-GRAV, APEDP, SCIENTIA-X and
AXIOM-GTC are implemented here as self-contained tools on textbook-scale
problems. They are a starting point for those projects, not results in them.
One measurement below needs a call that AXIOM-GTC does not have yet: rolling
its engine back to an earlier position. It is on a local branch of that
repository, `feature/rewind-position`.

## How strong is a result?

Every check returns a `Verdict` with one of five levels.

| Level | Meaning |
|---|---|
| `proved` | symbolic identity or exact rational arithmetic |
| `bounded` | randomized test, with a bound on the chance that a false claim passed |
| `measured` | numerical residual, reported with the result |
| `examples` | agreement on a finite set of cases only |
| `refuted` | a counterexample or a residual above tolerance, kept as the witness |

"Proved" means a computer-algebra system reduced a difference to zero, or two
exact normal forms were identical. It is not a formal proof in a proof
assistant. Program text and rate laws are parsed against a short list of
allowed operations and are never run.

## What each workstream became

| ID | Workstream | Code | What it does | Check |
|---|---|---|---|---|
| W01 | Representation discovery | `select.py` | offers a problem to four transformations and keeps a cheaper description only if its check passed; `choose` minimizes the roadmap's weighted sum of compute, memory, error and checking cost within an error bound | per transformation |
| W02 | Exact transformation verification | `verdict.py`, `graphs.py`, `programs.py` | the five levels above; exact equality of polynomial computations; rational expressions compared together with where each is defined; list programs compared on inputs at the level `examples` | proved, bounded or examples |
| W03 | Invariant discovery | `invariants.py` | conserved quantities in the span of a function library, proposed from random points | proved |
| W04 | Symmetry discovery | `symmetry.py` | linear symmetry generators, with optional rescaling of time, and the conserved quantity that belongs to each | proved |
| W05 | Collective coordinates | `modes.py`, `transfer.py` | normal modes from the matrices or from sampled motion alone | measured |
| W06 | Conservation checks | `conservation.py` | momentum account of bodies and of the field, equal and opposite internal forces, energy drift, radiation thrust limit, energy balance of a wave | measured |
| W07 | Tensor representation search | `tensors.py`, `neural.py` | low rank, Kronecker, circulant and sparse forms, each with its error measured on fresh vectors; `plan` makes the final choice by stopwatch | measured |
| W08 | Computational graph equivalence | `graphs.py` | exact or randomized equality of arithmetic graphs; a cheaper way to write a polynomial, kept only if it is the same polynomial; cheapest order for a chain of matrix products | proved or bounded |
| W09 | Cross-domain transfer | `select.py` | experience is keyed on the mathematical shape of a problem, not on its field | constructed benchmark |
| W10 | Search landscape | `programs.py` | counts programs, distinct behaviours, solutions, connected regions of solutions and traps, before and after merging equal programs | counts |
| W11 | Change of variable | `variables.py` | finds `u = phi(x)` that makes `x' = f(x)` linear and returns the closed form | proved |
| W12 | Effective theories | `validity.py` | proves a limit, lists the correction terms, proposes the next term from data | proved, fitted |
| W13 | Tensor networks | `tensors.py` | tensor train by successive decompositions, with its measured error | measured |
| W14 | Topological magnetic states | `topology.py` | skyrmion number and winding number of a spin texture | whole number |
| W15 | Domain of validity | `validity.py` | where a simple law leaves a tolerance; which measurement separates two rival laws | computed |
| W16 | Proof generation and checking | `programs.py` | a normal-form certificate that a second implementation rechecks | proved |
| W17 | Adaptive selection | `select.py` | learns which transformation to try first | constructed benchmark |
| W18 | Gravitational consistency | `fields.py` | weight of field energy; energy conditions of a proposed source; `screen` puts a proposed mechanism through the momentum, energy-condition and weight checks | calculator |
| W19 | Vacuum modelling | `fields.py` | Casimir energy, pressure and work; the regularized sum behind them | calculator |
| W20 | Correspondences between theories | `correspondence.py` | exact test whether two linear systems are one system in other variables; Lagrangian to Hamiltonian; `relation` sorts two laws into the roadmap's five cases, from identical to competing | proved or measured |

Scope, where it matters:

- W03 searches the span of a library it is given, so an invariant outside that
  span is not found. W04 finds linear generators only. W11 searches a fixed
  family of ten changes of variable, and an empty answer means "none in this
  family".
- W20's five cases are: identical; equal after a change of variables from a
  list the caller supplies; equal in a limit; indistinguishable on the available
  measurements; competing. The last two need the measured inputs and the noise
  of one measurement.
- Not implemented: butterfly, block-circulant and shared-basis forms of a
  matrix; conserved operators of quantum systems, fluid invariants and order
  parameters; nonlinear symmetries; the higher-dimensional gravity hypotheses
  that the roadmap itself calls highly speculative.

## Results against the roadmap's targets

`runs/representation/acceptance.json` holds every number below with the digest
of the code that produced it. The column on the right says what kind of
evidence each line is. Several targets are met on benchmarks written here for
the purpose. That shows the tools work. It is not evidence about the research
programme.

| Target | Result | Met | Evidence |
|---|---|---|---|
| Exact transformations independently verified | 12 of 12 identities proved | yes | symbolic proof or exact arithmetic |
| Approximate transformations with measured error | rank-6 form of a noisy matrix at 0.09% error; tensor train at 15% under a 30% tolerance; modes found from motion to 1e-14 | yes | error measured on inputs the fit did not use |
| Invariant discovery, at least 90% | 23 of 23 known invariants of 13 textbook systems, all proved | yes | benchmark defined here; each system comes with a library that contains its invariants |
| Program search, at least 30% fewer candidates | 54.5% fewer at four operations (1,903,990 to 866,086), same program returned on 40 of 40 tasks; 27.3% at three operations | yes at four, no at three | synthetic list tasks, a plain enumerator written for the comparison |
| Tensor acceleration, at least 1.25x with 98% agreement and at most 0.005 added loss | 5.4x with identical results where the model is asked at every step; 1.05x under the rules the loop certified for itself; no tensor form reaches the target | yes by reusing cached work, **no** for every tensor form | the loop's own search on 200 newly drawn tasks, one trained checkpoint, one CPU thread |
| Physical conservation within numerical uncertainty | momentum residual 7e-15 against a round-off bound of 4e-12; energy drift and wave balance shrink at order 2.00 | yes | simulation |
| Scientific discovery on unseen measurements | a period law fitted on four planets predicts five more bodies within 1.3% and two systems of moons within 2%; measured electron speeds fit the relativistic law and reject the classical one | yes, for two laws that were already known | published measurements |
| Cross-domain transfer in three domains | practice on one project did not lower search cost on the other; both controls were certified | **no** | the loop's certificates on fresh tasks; the loop has two projects, not three |
| Self-improvement at matched budgets | the self-rewriting arm is not cheaper than hand-written rules (p = 0.95 and 0.98) and ties with a plain enumerator at equal real time | **no** | the loop's registered two-seed experiment and its rescoring by stopwatch |

The last two lines changed sides. They used to be counted as met on a
benchmark constructed for them. They are now judged by the self-rewriting
loop, and it does not show either.

### Program search

Two partial list programs that have produced the same lists on a task's inputs
can be extended in the same ways, so only the first needs to be kept. This is
the standard pruning by observational equivalence. The comparison uses the
project's own list language and task generator. The saving grows with depth
because deeper searches revisit more states.

The measurement is on a plain shortest-first enumerator, not on this
repository's search. The native frontier search already skips states it has
seen. The Python engine in the pinned harness searches token sequences and does
not merge them by behaviour. Whether it would gain was not measured: changing
it starts a new lineage.

Equal outputs on a task's inputs justify the merge for that task only. They do
not make two programs equal, and `programs.agree` reports them as `examples`.
The ten-million-task controls show why the difference matters: 31,875 answers
that passed five hidden inputs failed on two hundred.

The landscape summary adds one observation. On a task whose answer is "add one,
then reverse", 507 of the 601 programs with at most two operations have no
single edit that gets more examples right. With a small price on length that
number falls to one, the empty program. Nearly all of the apparent traps are
plateaus.

### The tensor target

The roadmap's worked example is right about operation counts. One product with
a 4096 by 4096 matrix of exact rank 256 ran 7.0 times faster in factored form,
against 8 times fewer multiplications.

**What reaches the target is not running the same tokens twice.** During a
search the loop asks the model about prompts that share long beginnings. The
engine keeps what it computed for the prompt it ran last. `reuse.ReusingScorer`
rolls the engine back to the longest shared beginning and runs only the rest.
Its outputs are bit-identical to starting over. That is tested when the scorer
is built, and it falls back to starting over if the test fails. Agreement is
therefore complete and the loss does not change.

Measured on 200 newly drawn tasks with the checkpoint `runs/exp1/self-s0/models/g10-c0`,
every search cold, and an error raised if the two scorers' results differ in
any field:

| Rules | Model calls | Tokens not run again | Plain | Reusing | Speed |
|---|---:|---:|---:|---:|---:|
| model at every step (the loop's starting design) | 3,639 | 90% | 13.9 s | 2.55 s | 5.4x |
| the rules this run certified for itself | 300 | 20% | 4.79 s | 4.56 s | 1.05x |
| model at every step, engine without the roll-back call | 3,639 | 13% | 14.4 s | 13.3 s | 1.09x |
| certified rules, engine without the roll-back call | 300 | 0% | 5.00 s | 5.17 s | 0.97x |

Three limits.

- It needs a call that rolls the engine back to an earlier position. That call
  is on a local branch of AXIOM-GTC (`feature/rewind-position`), not in the
  engine that CI pins. With the pinned engine only straight continuations are
  saved, and the gain is 1.09x.
- The rules the loop certified ask the model 1.5 times per task. There is
  almost nothing to save, and the gain is 1.05x.
- It is caching, not a tensor representation. No tensor form reached the
  target on this checkpoint:

| Form | Speed, median and range over turns | Agreement | Added loss |
|---|---|---:|---:|
| low rank within 5% of the weights (output layer only) | 1.00x (0.81 to 1.19) | 99.4% | 0.0009 |
| rank 48 in the 16 layers inside the blocks | 1.15x (0.98 to 1.22) | 96.5% | 0.0040 |
| rank 32 | 1.27x (1.05 to 1.60) | 95.0% | 0.0089 |
| rank 32, retrained for 200 steps | 1.24x (1.15 to 1.31) | 96.3% | 0.0169 |
| rank 16 | 1.31x (1.23 to 1.55) | 91.5% | 0.0314 |
| rank 16, retrained for 200 steps | 1.28x (1.18 to 1.53) | 95.6% | 0.0193 |
| 8-bit weights in PyTorch, 512 sequences per call | 1.24x (1.05 to 1.80) | 99.4% | 0.0012 |
| 8-bit weights in PyTorch, one sequence per call | 1.03x (0.97 to 1.14) | | |
| 16-bit weights in the native engine, one sequence per call | 1.12x (0.94 to 1.34) | 100% | 0.0000 |
| 8-bit weights in the native engine, one sequence per call | 0.93x (0.78 to 1.38) | 100% | -0.0001 |

The target asks for a sustained speed, so a form counts only if its slowest
turn reaches 1.25x. The 8-bit model in PyTorch comes closest. Its median was
1.18x, 1.25x, 1.29x and 1.24x in four runs of this file, always with turns
below the line, and only at hundreds of sequences per call. The search sends
one sequence per call, where the gain is 1.03x.

Timings move between runs on this shared two-core machine, which is why every
speed comes with its range. Over the four runs the gain from reusing the prompt
was 5.4x to 5.9x, and the native engine at 8 bits ranged from 0.93x to 1.22x.
The tables are the last run.

Low rank does not fail for the reason an earlier version of this page gave.
The sixteen layers inside the blocks do need rank 90 to 123 of 128 to stay
within 10% of their weights. But the collapse to 26% agreement in the first
sweep came from compressing the output layer, whose errors go straight into the
predictions. With that layer left alone, agreement stays between 91% and 96%,
which is still short of 98%. Two hundred steps of fitting the compressed model
to the original's outputs recovered agreement at ranks 32 and 16 and raised the
loss at ranks 48 and 32.

Not run: longer retraining, models trained with a low-rank constraint from the
start, and layers large enough for operation counts to outweigh overheads.

### Counts are not time

`tensors.search` orders verified forms by multiplications. `tensors.plan` times
them on the machine at hand. The two disagree for small or mildly structured
matrices, where the form with fewer multiplications is the slower one.

| Matrix | Fewest multiplications | Fastest | Speed of the counted choice against dense |
|---|---|---|---:|
| rank 4, 1009 by 1009 | low rank | low rank | 58x |
| circulant, 1024 by 1024 | circulant | circulant | 12x |
| 3% of entries, 300 by 300 | sparse | sparse | 2.3x |
| 40% of entries, 300 by 300 | sparse | dense | 0.37x |
| Kronecker product, 30 by 35 | Kronecker | dense | 0.41x |
| circulant, 64 by 64 | circulant | dense | 0.13x |
| no structure, 40 by 40 | dense | dense | 1.0x |

The selector can now make the same choice by stopwatch. Every transformation
hands back a runnable form of the problem before and after, and
`select.choose(problem, by="time")` runs both and keeps the fastest verified
description. `by="count"` minimizes the roadmap's weighted sum of nominal
compute, memory, error and checking cost instead. On a stream of 60 problems
the two agree on all 41 rate laws, phase sums and linear systems, where the
closed form ran 1.5 to 2,700 times faster than stepping. They agree on none of
the 19 small matrices, where the form with fewer multiplications ran at 0.11 to
0.73 of the dense speed.

### Laws on published measurements

`measured.py` runs the law tools on two sets of published numbers, stored with
their sources in `data/measurements.json`.

**Orbits.** Distances and periods of the Sun's nine bodies, Jupiter's four
large moons and eight moons of Saturn, from NASA's planetary fact sheets. A
power law fitted on Mercury, Venus, Earth and Mars alone has exponent 1.4993.
The scaling symmetry of the inverse-square law, which `symmetry.py` proves,
gives 3/2. With that exponent the fit predicts the periods of the five bodies
it never saw:

| Body | Error of the predicted period |
|---|---:|
| Jupiter | +0.12% |
| Saturn | +0.66% |
| Uranus | +0.19% |
| Neptune | +1.28% |
| Pluto | +0.06% |

The rival exponents 1 and 2 miss by 86% and 599%. The same law with the
constant taken from one moon predicts Jupiter's other three within 0.04% and
Saturn's other seven within 0.11%, except Hyperion at 1.9%. The fact sheet
warns that its distances are elements at one epoch and its periods long-term
means, which accounts for errors of about one percent.

**Fast electrons.** Bertozzi's 1964 measurement of the speed of electrons at
five kinetic energies from 0.5 to 15 MeV, with the 10% error quoted for it.
The classical law predicts speeds above that of light in all five runs and is
577 standard errors off at 15 MeV (chi-square 366,736). The relativistic law
is within 0.7 standard errors in every run (chi-square 0.54). `relation` files
the two laws as "equal in a limit" and reports that these measurements tell
them apart. The five values are the ones summarized in the Wikipedia article on
tests of relativistic energy and momentum, not read from the paper itself.

Both laws have been known for a long time, and the candidates were written
down by hand. This checks that the tools give the right answer on real numbers
with real errors. Nothing was discovered.

### Transfer and self-improvement

Both targets are now judged by the self-rewriting loop
([Scoring by the stopwatch](self_rewriting_loop.md#scoring-by-the-stopwatch),
[Practice on one project, tested on the other](self_rewriting_loop.md#practice-on-one-project-tested-on-the-other)).

**Transfer: not shown.** Models that practised on one project were tested on
fresh tasks of the other against a guide that knows nothing. Practice on
program tasks solved 0 mag-grav tasks of 80 where the guide solved 3. Practice
on mag-grav tasks solved 35 program tasks of 240 where the guide also solved
35. Both controls were certified: practice on a project's own tasks solved 18
against 12 and 27 against 3. The first version of this experiment compared
against an untrained model and appeared to show transfer. An untrained model
is worse than no model, 0 solved against 15, so that comparison was unfair.

**Self-improvement: not shown.** In the registered experiment the
self-rewriting arm's system was not cheaper per task than the system of the
same loop with hand-written rules (p = 0.95 and 0.98 in the two seeds).
Rescored at equal real time on 400 fresh tasks, the hand-written rules solve
324, the self-rewriting arm 304, a plain enumerator without a model 291 and the
engine's blind search with its best rule 243. The hand-written rules beat the
plain enumerator in both seeds (p = 0.0015 and 0.0025). The self-rewriting arm
ties with it (p = 0.60 and 0.11).

The constructed benchmark is still in the file as a check of the bookkeeping,
and it no longer counts toward either target. A selector that keys its
experience on the mathematical shape of a problem carries it from mechanics to
circuits and optics (20 of 20 in each), and one that keys on the field name
does not (4 to 6 of 20). It learns the order of four fixed transformations
(195 of 200 against 58 for a random order). The fields were built to share
shapes, so a hand-written dispatch on shape would score as well.

## The worked example

The roadmap's closing example runs end to end in `acceptance.worked_example`.
Two coupled oscillators are simulated at 400 random amplitudes, frequencies and
signed phase lags. Five candidate laws for the mean power are fitted on half of
the data and scored on the rest. Only `K A B w sin(phi)` fits (held-out error
2e-16; the others are at 1.0), so the direction of energy flow needs the sign
of the phase. The same quantity is `Im(z1 conj(z2))` in complex amplitudes,
proved symbolically, which removes the trigonometry.

Energy flowing between two parts of a system is not a force on the system. In
the accompanying simulation an internal drive raises the energy of a closed
pair 5.6-fold while its centre of mass moves by 6e-14.

## What is not claimed

- **No route to lift.** Positive field energy adds weight. The energy of a
  1,000 tesla field filling a cubic metre weighs as much as 4.4 milligrams and
  adds 4.3e-5 newtons to the device that holds it. A closed device that radiates
  power P gets at most P/c of thrust, 3.3 micronewtons per kilowatt. The
  topological charge of a magnetic texture classifies configurations and says
  nothing about forces. The Casimir effect is a real negative energy density.
  At one micrometre it amounts to a pressure of 1.3 millipascals, and the
  energy it releases is given once, not per cycle.
- **Fields carry momentum.** While a pulse of light crosses from one body to
  another, the bodies' momenta do not add up to zero. An account that leaves
  the field out sees a force without a reaction for as long as the pulse is in
  flight. With the field counted the total never changes. Moving a kilojoule
  one metre inside a closed two-kilogram box shifts the box by 6e-15 metres and
  leaves it at rest.
- **No discovery.** Every law recovered here was known. Two data sets are
  published measurements; every other one is simulated.
- **No self-improvement and no transfer between projects.** The loop's own
  tests show neither.
- **No change to the loop.** The package is not called by the loop and its
  results do not enter any certificate. The two experiments that judge the
  last two targets, `axiom_loop.equal_time` and `axiom_loop.transfer`, read
  the loop's engine and certificates and change neither.

`fields.screen` turns the first two points into a check. A sealed box claimed
to push with one newton comes back with one finding: momentum conservation,
short by one newton. An empty list of findings does not make a proposal true.
It only passed these checks.

## Run it

```bash
python -m pytest -q tests/test_representation_*.py tests/test_equal_time.py
python -m axiom_loop.representation.acceptance NEW.json \
    --run RUN --weights TAG            # RUN holds models/TAG and pool.json
python -m axiom_loop.equal_time runs/exp1 OUT --tests 100
python -m axiom_loop.transfer OUT --examples 3000 --steps 1500 --seed 1
```

Without `--run` the tensor target is reported as untested. `--quick` skips the
four-operation search, the two large matrices and the model. The published file
was made with the second command and an AXIOM-GTC engine that has the roll-back
call (`AXIOM_GTC_SRC` and `AXIOM_GTC_LIB` pointing at a build of
`feature/rewind-position`); with the pinned engine the line "with rewind" is
empty and the target is reported as not met. It takes about 14 minutes on one
core. A test fails if the package changes without the file being made again.

## One correction to the roadmap

Its table of relativistic against classical kinetic energy gives 3.1958 at
0.9c. The value is 3.1955. The other four entries are right.
