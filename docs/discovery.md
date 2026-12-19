# Ten-million-task trial and discovery experiments

The new package is opt-in. The promoted model, original cost certificates and
default solver stay unchanged. These experiments use extra training data,
adaptive search budgets and multiple CPU workers. No experiment below can
authorize a promotion.

## Results

| Synthetic workload | Hidden passes | Accuracy |
|---|---:|---:|
| Short list programs | 4,953,429 / 5,000,000 | 99.06858% |
| Small rational equations | 4,999,884 / 5,000,000 | 99.99768% |
| Combined | 9,953,313 / 10,000,000 | 99.53313% |

The result missed 99.9% by 36,687 answers. The audit counted ten million
distinct observation keys and found no intersection with 3,645,412 keys from
the retired 50-seed campaign, earlier million-task trials and recorded
training and practice sets. It checked the plans, digests and totals of all
1,000 shards and independently regenerated the first 10 cases of each shard.
A second audit after extracting the archives repeated the same sample.
[Audit results](../runs/discovery/audit.json)

The distribution is the [previous synthetic protocol](synthesis.md). One million
fresh teaching demonstrations produced 71,281 unique program sequences and
31,896 approximate behavioral classes. The revised ranking has 82,338 programs.
For MAG, exact cached grid evaluations eliminate repeated symbolic work. Identical
ratios across the full grid guarantee interval containment under an admissible
scale. Aliases receive explicit interval replay. Cross-multiplication of sparse
polynomial coefficients tests hidden equivalence up to scale. The audit sample
uses the original project arithmetic and symbolic check.

Distinct keys do not imply distinct functions. The five million equation tasks
used only 1,864 different correct predicted token sequences. Nearly a million of
these tasks shared the ten most frequent predictions. The list generator also
reuses short idioms. Interpret this as performance on the stated mixture.

### What the numbers measure

`python -m axiom_loop.discovery.controls` re-derives every program task from its
shard seed with the pinned interpreter, rechecks each archived answer on its five
visible and five hidden examples, and adds three controls. [Results](../runs/discovery/controls.json)

| Control | Result |
|---|---:|
| Equation table: expressions of up to nine nodes | 2,096 |
| Distinct correct answers in 5,000,000 equation tasks | 1,864 |
| Ranked list: programs, complete up to three operations | 82,338 |
| First 100,000 program tasks, ranked list and search | 99,098 |
| Same tasks, ranked list alone | 97,860 |
| Same tasks, native search alone with an empty list | 98,755 |
| All 5,000,000 program tasks, five hidden inputs | 4,953,429 |
| Same answers, also correct on a fixed panel of 200 inputs | 4,921,554 |

**The equation half is a lookup.** The generator draws laws of three to nine
nodes. The solver tabulates all 2,096 expressions of that size, 1,641 distinct
training signatures up to scale, and finds each task's exact midpoint ratios in
the table. The 116 misses are laws that share nine training ratios with another
law. Nothing is learned in this half.

**The program half is mostly search.** With an empty ranked list the native
search passes 98,755 of the first 100,000 tasks. The list adds 343 passes
(444 gained, 101 lost against search alone) and reduces counted work from
732,615,690 to 214,500,805 steps. The list is ranked from the generator's own
hidden programs: each of the one million teaching demonstrations is a task
together with the program that produced it. The loops on `stage` never see such
labels. They learn only from answers their own search found.

**Most test tasks ask for a function the list already holds.** "The same
function" means equal outputs on the panel: 200 fixed inputs drawn like the
generator's, six to nine values each.

| Hidden function | Tasks | Five hidden inputs | Panel as well |
|---|---:|---:|---:|
| In the list with the same tokens | 4,822,465 | 4,786,370 | 4,760,565 |
| In the list under another spelling | 108,146 | 104,653 | 102,305 |
| Not in the list | 69,389 | 62,406 | 58,684 |

The 1.4% of tasks outside the list are solved by the search, at 84.6% on the
panel.

**Five hidden inputs overstate agreement.** 31,875 answers pass their five
hidden inputs and differ from the hidden program somewhere on the panel. On
the panel the program half scores 98.43%, not 99.07%, and the combined trial
9,921,438 of 10,000,000. The equation half is scored by symbolic equivalence and
is not affected.

### Paired search and timing

On the first 100,000 list tasks the [previous ranking](synthesis.md) passed
99,049 and the revised one passed 99,098. There were 126 wins and 77 losses.
Counted work fell from 250,196,577 to 214,500,805 steps, a 14.27% reduction.
Both rankings ran on identical tasks. This is a more informative comparison
than subtracting scores across different draws.

| Same first 10,000 programs, six runs | Median seconds |
|---|---:|
| Previous ranking, serial | 2.892 |
| Revised ranking, serial | 2.566 |
| Revised ranking, six workers | 1.023 |

The ratio of medians is 2.83× against the previous serial solver and 2.51×
against the revised serial solver. The 5× goal remains open. Solver order
rotated. The timed interval includes serialization, process startup, search
and both visible checks. Compilation, loading models, task generation and
hidden scoring were excluded. All timed answers, ranks and work counts matched.
These CPU observations depend on machine load. [Measurements](../runs/discovery/paired.json)

## Does the campaign generalize?

| Round | New examples | Excluded source sequences |
|---|---:|---:|
| 0 | 1,125 / 3,000 | 1,228 / 3,000 |
| 10 | 1,866 / 3,000 | 1,776 / 3,000 |
| 20 | 2,044 / 3,000 | 1,978 / 3,000 |
| 30 | 2,121 / 3,000 | 1,942 / 3,000 |
| 50 | 2,229 / 3,000 | 2,075 / 3,000 |
| 90 | 2,353 / 3,000 | 2,163 / 3,000 |
| 100 | 2,369 / 3,000 | 2,163 / 3,000 |

The tree tries at most 64 proposals. It is separate from the large ranking
above. The campaign accepted 79 of 100 edits on fresh visible gates, including
ties with less work. This does not imply 79 hidden accuracy gains. It adapts
the practice length to recent failures and uses an upper confidence bound to
choose among four ranking strategies. Each round adds 128 teaching examples and
320 fresh gate tasks. Every tenth round also grows the macro library. A hash
partition withholds entire source token sequences from the teaching and gate
sets. Equivalent programs may cross the partition. Both 3,000-task monitors
are evaluated only after the search decisions are frozen.
[Round histories](../runs/discovery/learning.json)

The partition withholds token sequences, not functions. The controls split the
3,000 withheld-sequence tasks by whether any of the 5,194 teaching programs has
the same outputs on the 200-input panel.

| Withheld sequences, round 100 | Tasks | Solved | Five hidden inputs | Panel as well |
|---|---:|---:|---:|---:|
| Function taught under another spelling | 2,457 | 2,209 | 2,159 | 2,151 |
| Function never taught | 543 | 11 | 4 | 0 |

The tree returns only programs it was taught, so it cannot be right on a function
it was never taught. The four passes in the last row are five-input coincidences.
With shorter lists added to the panel the split is 2,430 and 570, with 17
five-input passes and again none on the panel. The 72.10% therefore measures
recognizing a taught function under a new spelling. Before any round, with 1,000
teaching examples and no tree, the same monitor already scored 1,228.

An optional two-layer NeoX model trained on the verified teaching stream
reranks the tree using AXIOM-GTC. It tied at 1,529/2,000 and increased
attempts from 41,051 to 42,737, excluding the cost of 515 native forwards.
It remains optional. [Neural comparison](../runs/discovery/neural.json)

## Where search still fails

| Probe | Paired previous solver | New result | Goal |
|---|---:|---:|---:|
| 25 list operations | 3/50 | 4/50 | 70% |
| 50 list operations | — | 0/12 | 40% |
| 100 list operations | — | 0/12 | 15% |
| 31 equation nodes | 45/50 | 47/50 | 98% |
| 63 equation nodes | — | 3/12 | 80% |
| APEDP transfer | 24/48 | 30/48 | 85% |

- The 25- and 31-size tests retain accepted answers from the earlier
  [paired solver](../runs/discovery/base.json) and search its misses. Larger
  probes start from scratch. The 50- and 100-operation sampler rejects
  destructive, no-op or degenerate prefixes to keep generation feasible.
  It differs from uniform 25-operation sampling. Planted length need not
  be the shortest equivalent solution.
- Of 50 long programs, 30 matched all five visible examples. Only four
  generalized. An optional teacher generated 1,920 additional probes and
  exposed 29 false fits, including three that passed the five hidden checks.
  The active method returned one correct answer after discarding contradicted
  guesses. Its extra information and lower coverage make it unsuitable as
  a default. [Answers and failures](../runs/discovery/hard.json)
- A separate adversarial experiment generated 100 pairs of competing programs
  with identical visible observations and a separating witness. When both
  candidate programs are supplied, a single fresh informative query identified
  the correct member in all 200 possible worlds. Without a query, selecting
  the same candidate in both worlds passes exactly 100/200. This is a
  disambiguation test with known candidates. [Probes](../runs/discovery/adversary.json)
- Equation search uses two reusable operators mined from retired solutions,
  bounded inverse search and a two-subtree join. The long-task fallback
  assumes the 89 stress-generator scales. Short-grid matching supports finer
  scales. E-graph rewrites removed four nodes in aggregate. The exact proof
  kernel checks each emitted identity. A valid composition or inverse does
  not establish mathematical novelty. [Equation records](../runs/discovery/equations.json)
- The transfer method searches 4,575 formulas, fits up to two constants
  on visible data and ranks on a separate validation split. Both arms have
  equal final proposal counts. The upstream APEDP specification still differs
  from its signed manifest. Results are exploratory. [Transfer evidence](../runs/discovery/transfer.json)

## Implementation map

| Tracks | Mechanism | Code |
|---|---|---|
| R1–R3 | Hierarchical macros, backward subgoals, affine joins, recursively composed intermediate states | [Native search](../axiom_loop/discovery/hierarchy.cpp), [traces](../axiom_loop/discovery/programs.py) |
| R4, R15, R18 | Optional counterexample teaching, ambiguous-world generator, failure classification | [Adversary](../axiom_loop/discovery/adversary.py), [long tests](../axiom_loop/discovery/hard.py) |
| R5–R7 | Congruence closure, bounded equality saturation, arithmetic constraints and induced invertible compositions | [E-graph](../axiom_loop/discovery/egraph.py), [equations](../axiom_loop/discovery/equations.py) |
| R8–R11, R16–R17 | Recursive leaf replacement, persistent dependency graph, adaptive curriculum and strategy selection, resumable ledger | [Campaign](../axiom_loop/discovery/campaign.py) |
| R12 | Transfer into nonlinear APEDP grammar and optional native NeoX reranking | [Transfer](../axiom_loop/discovery/transfer.py), [AXIOM-GTC](../axiom_loop/discovery/neural.py) |
| R13 | Independent exact polynomial identity checks and interpreter-based trace reconstruction | [Algebra](../axiom_loop/discovery/algebra.py), [replay](../axiom_loop/discovery/replay.py) |
| R14 | Worker-local prefix caches and dynamic work claims sized by measured transition counts | [Parallel solver](../axiom_loop/discovery/parallel.cpp) |
| R19–R20 | Independent replay, contamination audits, deterministic sharding and exact grid caching | [Audit](../axiom_loop/discovery/audit.py), [grid](../axiom_loop/discovery/grid.py) |
| Controls | Search without the list, 200-input scoring, taught and untaught functions | [Controls](../axiom_loop/discovery/controls.py) |

## Use the release

Use Linux with a C++17 compiler and Python 3.12. Follow the [CPU setup](synthesis.md#run-and-verify).
The archive names below refer to separately supplied files. Extract beside
the repository. The models archive suffices for inference. Run the following
from the repository root with the pinned NNPS and MAG paths exported.

```bash
echo '{"ins":[[3,1,3],[2,5,-1,0],[4,4,0,1],[9,4,2],[4,1,-1]],"outs":[[3,1,3],[0,-1,5,2],[1,0,4,4],[2,4,9],[-1,1,4]]}' |
  python -m axiom_loop.discovery.solve ../ten nnps
python -m axiom_loop.discovery.replay runs/discovery --campaign-folder ../ten/campaign
python -m axiom_loop.discovery.audit ../ten --expected runs/discovery/audit.json
python -m axiom_loop.discovery.controls ../ten new-study/controls.json
```

The example returns `rev`. NNPS supports five pairs with at most twelve
bounded integers per list. Modes are `standard`, `tree`, `gtc` and
`hierarchical`. The latter accepts `--limit` from 1 to 100. MAG supports
`standard` and `hierarchical` with the [existing grid format](memory.md).
Use `--limit 31` or `--limit 63` for hierarchical MAG. The solver only
checks supplied observations. No hidden oracle is available for user input.

The last two commands need both data archives. The controls take about 20
minutes on two cores. For the audit, use `--sample 10000` to regenerate
every task. Repeating the historical exclusion check also needs
`--million ../million --retired ../scale50` with both previous campaigns.
The comparison to published hashes covers the original bytes. Independent
regeneration can change gzip timestamps, ledger times and native timings.

| Archive | SHA-256 |
|---|---|
| axiom-loop-10m-models.zip | `3b560f40646fe58d55799d98b2cecd3624a46b513631a3fe83f9b8d5801730bf` |
| axiom-loop-10m-nnps.zip | `fe59169b624729718f6323d28a59128c658c6bede61c2166af0d4be67286b8f8` |
| axiom-loop-10m-mag.zip | `750f280d5261de98b7b52281ecd3fd76c2fe37e088e312def2dd1391a01a09f5` |

### Rebuild or continue

For the full suite, install the CPU dependencies and build the native
AXIOM-GTC engine using [the CI setup](../.github/workflows/tests.yml) and
[test script](../scripts/test_projects.sh). Export all five project paths
in the current shell. Use a fresh output directory for the full experiment.

```bash
export AXIOM_LOOP_APEDP="$PWD/.test-projects/science"
export AXIOM_GTC_SRC="$PWD/.test-projects/axiom-gtc/src"
export AXIOM_GTC_LIB="$PWD/.test-projects/build/libaxiom_gtc_native.so"
mkdir -p local-study
WORKERS=6 bash scripts/discovery.sh ../scale50 ../million local-study/rebuild
```

The same runner also works with
a fresh output directly under the checkout. To run just the learning experiment
and continue from a verified checkpoint, use the same folder and a larger count.

```bash
python -m axiom_loop.discovery.campaign local-study/learning --rounds 20
python -m axiom_loop.discovery.campaign local-study/learning --rounds 100
```

The graph records dependencies between branches, rankings, programs, composite
operators and primitives. Each round stores its verified teaching set, task IDs,
accepted tree, macros and gate statistics. Keep a single writer per campaign.
The CLI permits up to 1,000 rounds. Only the first 100 were evaluated here.
