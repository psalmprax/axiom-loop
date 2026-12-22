# Recursive synthesis and large synthetic trials

The experimental package learns how to order candidate programs, grows a conditional
search tree and constructs invertible equation operators. It runs separately from
the promoted loop. The original controller, project judges, cost limits and
promotion ledger are unchanged. Extra search, demonstration generation, fitting
and compilation are outside the earlier equal-compute comparison.

## What improved

| Hidden checks | First draw | Second draw, control | Second draw, revised |
|---|---:|---:|---:|
| Short list programs / 500,000 | 494,575 | 494,563 | 495,127 |
| Small rational equations / 500,000 | 499,985 | 499,987 | 499,987 |
| Combined / 1,000,000 | 994,560 | 994,550 | 995,114 |
| Accuracy | 99.4560% | 99.4550% | 99.5114% |

Only the last two columns are paired. Both reuse the same second-draw equation
results. On the exact same 500,000 lists the revised ranking fixed 1,091 errors,
introduced 527 and tied on 498,382. It used 1,218,890,398 counted steps versus
1,846,240,438, a 34.0% reduction. The counter combines primitive row evaluations
in the prefix cache and fallback transitions. Elapsed time and training cost
were outside this counter. [Audited totals and digests](../runs/synthesis/audit.json)

The 99.5% target was exceeded by 114 answers on this particular mixture. The
first draw missed it by 440. These results depend on the task generator.

- Lists use the pinned NNPS idiom generator. Five visible examples drive search.
  Hidden program execution on fresh inputs determines correctness. Of 499,950
  visible fits in the revised trial, 4,823 failed those hidden checks.
- MAG draws use 3, 5, 7 or 9 nodes and the project's fixed grid. Scale is sampled
  between 1.1 and 9.9 on a finer rational grid with denominator 10^11 because
  the original 89 scales provide too few distinct measurements. The solver
  indexes the complete small expression catalogue by ratios of training values.
  It freezes one answer before interval replay and checks symbolic equivalence
  up to scale. A rejection counts as a miss. Different laws may agree on training.
- Each draw contains a million distinct task keys. Familiar functions recur.
  The second draw's correct predictions used 1,856 distinct equation token
  sequences and 21,922 distinct list programs. This limits what the result
  says about novel laws. The earlier 100,000-task study used different sampling.
- At generation time the runner checks for overlap with the retired campaign
  and recorded practice keys. The archived audit also checks both million-task
  draws against one another, the learned models' new practice and monitor keys,
  and the matched control row by row. Overlap in behavior or features is possible.

## Does another generation help?

| Frozen checkpoint | Start | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|---:|
| Conditional tree, at most 128 proposals | 2,755 | 3,130 | 3,539 | 3,850 | 4,087 | 4,242 |
| Global ranking, at most 2,048 proposals | 3,504 | 4,079 | 4,165 | 4,225 | 4,215 | 4,215 |

Each row uses its own 5,000-task monitor. Every checkpoint is frozen before
scoring that monitor. Neither row uses fallback search. The conditional tree
improved at every measured depth and reduced work from 450,016 to 301,958 steps.
The global ranking peaked in round three. Another round can regress or stall.
[Learning histories, gates and operators](../runs/synthesis/learning.json)

1. Retire the earlier 50-seed evaluation. Recheck accepted list predictions
   with the project and an independent interpreter. Only visible inputs,
   features and verified predictions feed learning. Those earlier tasks are spent.
2. In the global experiment, add ten archived cohorts per round. Extract frequent
   operation pairs recursively, check their expansions, compose candidates and
   mutate ranking weights. Screen edits on 512 tasks and compare finalists on
   1,024 separate tasks each round. The resulting dictionary has 30 macros.
3. In the conditional experiment, start with one ranked list over all retired
   examples. Recursively split leaves on 15 visible features. Choose branches
   for coverage and candidate order. At each depth accept only a gain in visible
   solves or a tie with lower work on 2,000 fresh tasks. This discovers bounded
   search procedures inside a fixed decision-tree language.
4. Separately, train the revised **standard** ranker with 400,000 additional
   synthetic demonstrations from the same generator, including the teaching
   programs. Group 42,340 programs into 20,262 approximate behavioral classes
   on 32 probes. These classes affect ordering only. Merge with the learned
   ranking to obtain 56,420 candidates. Cache common prefixes, check all visible
   pairs and allow up to 500,000 fallback transitions on misses. The conditional
   branch experiment has a different budget and does not produce the headline score.

## Hard tasks and transfer

| Probe | Paired baseline | With experimental method | Goal |
|---|---:|---:|---:|
| 25 operations, development | 3/50 | 3/50 | 70% |
| 25 operations, fresh | 2/50 | 2/50 | 70% |
| 31 nodes, development | 42/50 | 46/50 | 95% |
| 31 nodes, fresh | 35/50 | 44/50 | 95% |
| APEDP, calibrated | 22/32 | 24/32 | 85% |
| APEDP, expanded pool on separate tasks | 15/32 | 15/32 | 85% |

The long-task controller uses seed 0 of the 50-seed archive. Keep every
accepted deep-search answer, including false fits, and retry misses only.
Population search mutates and crosses programs using learned macros and three
losses. On the fresh draw 20 list programs fit the visible rows and only two
generalized. The equation method infers candidate scales, undoes compositions
of addition, multiplication and division, then searches for matching subtrees.
The fresh version can also complete residuals with two operands. Each stage
uses a frozen prediction for its own holdout check. A shorter equivalent answer
can pass a large planted task.

The [development](../runs/synthesis/long.json) and [fresh](../runs/synthesis/long2.json)
records include the exact operators and answers. The independent recheck
regenerates all 200 tasks, parses each recovered context from the answer,
checks its inverse symbolically and repeats project, independent and hidden
checks. All 13 recovered equations passed. This establishes correctness of
these compositions within the domain. Mathematical novelty remains unproven.

APEDP fits signed constants on visible rows with separate validation, then
requires project search attribution, matching shape, replication and hidden
agreement. The [calibration](../runs/synthesis/transfer.json) and
[expanded](../runs/synthesis/diverse.json) studies use different draws.
The latter adds operand orders and deduplicates fitted expressions. The
upstream manifest and specification hashes differ. Promotion is disabled.

## Run and verify

Use Linux, Python 3.12, a C++17 compiler and the pinned dependencies and
project checkouts in [the test script](../scripts/test_projects.sh).
From the repository root, the following prepares the two exact judges and
verifies the long-task results without downloading models.

```bash
python -m pip install -r requirements-test.txt
bash scripts/test_projects.sh --memory
export AXIOM_LOOP_NNPS="$PWD/.test-projects/non-neural-program-search"
export AXIOM_LOOP_MAGGRAV="$PWD/.test-projects/mag-grav"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m axiom_loop.synthesis.recheck runs/synthesis/long{,2}.json
```

For inference extract the separately supplied `axiom-loop-million.zip` beside
the repository. It contains the trained models, second draw and control.
For the audit extract `axiom-loop-million-first.zip` into the same directory.
Both archives share the `million/` folder. SHA-256 values in that order are

```text
5a05a0ac6a4cfd391179eb409116504598af5e17d86ae85b0dd4cdb545d44219  axiom-loop-million.zip
502f1baf1bb601713495da5c0c71ed9a5b9241471e091960b93ee35d7a0763e1  axiom-loop-million-first.zip
```

```bash
echo '{"ins":[[3,1,3],[2,5,-1,0],[4,4,0,1],[9,4,2],[4,1,-1]],"outs":[[3,1,3],[0,-1,5,2],[1,0,4,4],[2,4,9],[-1,1,4]]}' |
  python -m axiom_loop.synthesis.solve ../million nnps
python -m axiom_loop.synthesis.audit ../million --expected runs/synthesis/audit.json --sample 10
```

The example returns `rev`. Lists require five pairs of at most 12 integers.
Use `--mode conditional` to select the learned tree or `--mode recursive` to
run the experimental population search alone. For `mag`, use the existing
[interval input format](memory.md) with standard or recursive mode. A verified
answer fits the supplied observations. Hidden correctness is a separate test.

The audit checks all 2.5 million recorded verdicts and file digests. It
regenerates the first 10 tasks per shard by default, 5,000 checks across
the five sets. Use `--sample 5000` for full regeneration. It does not rerun
native search or measure its timing. The expected digests identify the
published files. A regenerated run can have different gzip timestamps.

## Rebuild from the earlier campaign

Use the [50-seed archive](deep.md) extracted as `scale50/` and an empty output
folder. Set `AXIOM_LOOP_APEDP` to the science checkout pinned by the test script
for the last two commands. The first long-task draw predates the two-operand
completion and is preserved for replay. The commands below run the final version.

```bash
m=local-study/synthesis
mkdir -p "$m"
python -m axiom_loop.synthesis.evolve scale50 "$m/model.json"
python -m axiom_loop.synthesis.branch scale50 "$m/policy.json"
python -m axiom_loop.synthesis.distill "$m/model.json" "$m/weighted.json"
python -m axiom_loop.synthesis.scale scale50 "$m/nnps" nnps --model "$m/model.json"
python -m axiom_loop.synthesis.scale scale50 "$m/mag" mag
python -m axiom_loop.synthesis.scale scale50 "$m/control" nnps --seed 1167429 --model "$m/model.json"
python -m axiom_loop.synthesis.scale scale50 "$m/weighted" nnps --seed 1167429 --model "$m/weighted.json"
python -m axiom_loop.synthesis.scale scale50 "$m/laws2" mag --seed 1167429
python -m axiom_loop.synthesis.audit "$m"
python -m axiom_loop.synthesis.challenge scale50 "$m/model.json" "$m/long2.json" --seed 7720105
python -m axiom_loop.synthesis.transfer scale50 "$m/transfer.json"
python -m axiom_loop.synthesis.transfer scale50 "$m/diverse.json" --seed 5123906 --diverse
```
