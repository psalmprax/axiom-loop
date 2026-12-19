# Representation tools: the roadmap's twenty workstreams

The roadmap asks one question in twenty forms: when do two different
mathematical descriptions say the same thing, and which one is cheaper to work
with? `axiom_loop/representation` answers it with small tools that share one
rule. A change of description is proposed by one method and accepted only after
a different method has checked it, and every result says how strong that check
was.

The package is opt-in and stands apart from the loop. No file that a sealed run
or a published archive pins was changed, nothing here can promote a model, and
the other four repositories were not touched. Workstreams that the roadmap
assigns to MAG-GRAV, APEDP, SCIENTIA-X and AXIOM-GTC are implemented here as
self-contained tools on textbook-scale problems. They are a starting point for
those projects, not results in them.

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
| Tensor acceleration, at least 1.25x with 98% agreement and at most 0.005 added loss | 0.95x to 1.18x; the one setting that kept agreement (99.4%) ran at 1.00x | **no** | one trained checkpoint, PyTorch, one CPU thread |
| Physical conservation within numerical uncertainty | momentum residual 7e-15 against a round-off bound of 4e-12; energy drift and wave balance shrink at order 2.00 | yes | simulation |
| Scientific discovery on unseen measurements | not testable here | untested | simulation only |
| Cross-domain transfer in three domains | 20 of 20 in mechanics, circuits and optics after learning in mechanics alone | yes | constructed: the three fields were built to share a shape |
| Self-improvement at matched budgets | 195 of 200 against 58 for a random order, one attempt each (p = 4e-38) | yes | constructed: four fixed transformations |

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

### The tensor target was not met

The roadmap's worked example is right about operation counts. One product with
a 4096 by 4096 matrix of exact rank 256 ran 7.7 times faster in factored form,
against 8 times fewer multiplications.

A trained model is a different matter. On the checkpoint
`runs/exp1/self-s0/models/g10-c0` (NeoX, four layers, hidden size 128, 811,008
weights in its large linear layers) the sixteen layers inside the blocks need
rank 90 to 123 out of 128 to stay within 10% of their weights. At that rank the
factored form costs more than the dense one. Only the output layer has low rank
to give, and replacing it at 10% drops agreement to 93.7%.

| Weight tolerance | Layers replaced | Weights kept | Speed | Agreement | Added loss |
|---:|---:|---:|---:|---:|---:|
| 5% | 1 | 809,152 | 1.00x | 99.4% | 0.0009 |
| 10% | 1 | 795,392 | 1.00x | 93.7% | 0.0155 |
| 20% | 1 | 787,072 | 1.03x | 26.9% | 1.598 |
| 30% | 17 | 693,184 | 0.95x | 25.9% | 1.918 |
| 40% | 17 | 549,312 | 0.99x | 25.9% | 1.918 |
| 50% | 17 | 410,432 | 1.18x | 25.9% | 1.918 |

Speeds move by several percent between runs. Four runs of this sweep ranged
from 0.91x to 1.18x, and none came near 1.25x with agreement intact. The table
also shows that error in the weights is a poor guide to error in the
predictions: 20% tolerance on one layer lost three predictions in four.

What this does not test: the native AXIOM-GTC engine, layers large enough for
operation counts to outweigh overheads, and models trained with a low-rank
constraint or retrained after compression. Any of those could change the
answer. None was run.

### Counts are not time

`tensors.search` orders verified forms by multiplications. `tensors.plan` times
them on the machine at hand. The two disagree for small or mildly structured
matrices, where the form with fewer multiplications is the slower one.

| Matrix | Fewest multiplications | Fastest | Speed of the counted choice against dense |
|---|---|---|---:|
| rank 4, 1009 by 1009 | low rank | low rank | 76x |
| circulant, 1024 by 1024 | circulant | circulant | 17x |
| 3% of entries, 300 by 300 | sparse | sparse | 2.4x |
| 40% of entries, 300 by 300 | sparse | dense | 0.39x |
| Kronecker product, 30 by 35 | Kronecker | dense | 0.42x |
| circulant, 64 by 64 | circulant | dense | 0.15x |
| no structure, 40 by 40 | dense | dense | 1.0x |

### Transfer and self-improvement

Both results come from one small experiment and should be read as a check that
the bookkeeping works. Problems from nine fields are offered to four fixed
transformations. A selector records which transformation produced a verified
gain for which shape of problem and tries that one first next time.

The fields were built to share shapes: masses on springs, coupled circuits and
coupled waveguides are all linear dynamics. A selector that keys its experience
on shape therefore carries it across them, and one that keys on the field name
does not (4 to 6 of 20 in a new field). A hand-written dispatch on shape would
score as well. Nothing here was run through the self-rewriting loop.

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
- **No discovery.** Every law recovered here was known, and every data set was
  simulated.
- **No change to the loop.** The package is not called by the loop, its costs
  are nominal operation counts, and its results do not enter any certificate.

`fields.screen` turns the first two points into a check. A sealed box claimed
to push with one newton comes back with one finding: momentum conservation,
short by one newton. An empty list of findings does not make a proposal true.
It only passed these checks.

## Run it

```bash
python -m pytest -q tests/test_representation_*.py
python -m axiom_loop.representation.acceptance NEW.json \
    --run RUN --weights TAG            # RUN holds models/TAG and pool.json
```

Without `--run` the tensor target is reported as untested. `--quick` skips the
four-operation search, the two large matrices and the model. The published file
was made with the second command; a test fails if the package changes without
the file being made again.

## One correction to the roadmap

Its table of relativistic against classical kinetic energy gives 3.1958 at
0.9c. The value is 3.1955. The other four entries are right.
